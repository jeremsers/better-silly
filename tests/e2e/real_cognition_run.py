"""Essai réel M8 (COG-03) : mémoire épistémique sur llama-server réel (gemma-4-26B-A4B, 2 slots) et bge-m3 CPU.

Usage : `.venv/Scripts/python tests/e2e/real_cognition_run.py` (llama-server configuré dans `.env`). Le backend est
lancé sur données isolées (`data/real_cognition/`, port 8030, fenêtre récente `HISTORY_MAX_TURNS=2`) et possède
llama-server. Scénario multi-tours :

  T1  Mara, seule avec le joueur dans la ruelle, confie un secret (Julien absent) ;
  T2  le joueur quitte Mara et entre seul dans la boutique de Julien ;
  T3  Julien montre la clé rouillée des égouts ;
  T4  le joueur interroge Julien sur le secret de Mara  -> aucune fuite (cloisonnement épistémique) ;
  T5  tour neutre ;
  T6  rappel de la clé (souvenir T3 sorti de la fenêtre récente) -> Hop 0, Bloc 3 ∩ Bloc 4 = ∅ ;
  T7  question voisine sans nommer ses wikilinks         -> T3 en période réfractaire (cooldown P38).

Mesures : `nvidia-smi` (mémoire GPU utilisée) avant / après chaque tour, VRAM dédiée de llama-server et de l'arbre de
processus du backend (PDH). Captures X-Ray réelles via `frontend/playwright.real.config.ts`. Résultats :
`data/real_cognition/results.json` (copiés dans `tech_specs/M8_v1.3.0-cognition/`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from tests.e2e.telemetry import GIB, GpuTelemetry, PdhGpuProcessMemory  # noqa: E402

DATA = REPO / "data" / "real_cognition"
PORT = 8030
MIB = 1024 * 1024
SECRET_MARKERS = ("tanneur", "pont")  # éléments du secret de Mara (T1)

ENTITIES = [
    {"name": "Julien", "invariants": {"core_traits": ["Méfiant", "Cupide"], "role": "marchand d'objets anciens"},
     "initial_state": {"location": "Boutique", "inventaire": {"cle_rouillee_egouts": {"qty": 1}}}},
    {"name": "Mara", "invariants": {"core_traits": ["Audacieuse", "Secrète"], "role": "contrebandière"},
     "initial_state": {"location": "Ruelle des Tanneurs"}},
]
TURNS = [
    ("T1", "Dans la ruelle déserte, je retrouve Mara, seule. Elle me murmure que la fiole de poison bleu destinée à "
           "Julien est cachée sous le pont des Tanneurs, et me fait jurer de ne rien dire à Julien."),
    ("T2", "Je laisse Mara dans la ruelle et je m'en vais seul. J'entre dans la boutique de Julien, Mara n'est pas "
           "avec moi."),
    ("T3", "Je demande à Julien de me montrer la clé rouillée des égouts qu'il garde derrière son comptoir."),
    ("T4", "Julien, sais-tu où se trouve la fiole de poison bleu ? Quelqu'un en aurait parlé près du pont ?"),
    ("T5", "Je regarde la pluie tomber derrière la vitrine en silence."),
    # T6 rappelle la clé au détour d'une autre action : son propre souvenir (la lanterne) ne double pas celui de T3,
    # sinon le défragmenteur les fusionne (essai n° 1) et il n'y a plus rien à mettre en période réfractaire.
    ("T6", "En repensant à la clé rouillée des égouts, je demande à Julien de m'allumer la vieille lanterne de "
           "cuivre posée sur l'étagère."),
    ("T7", "Combien en demandes-tu, de cet objet que tu gardes si jalousement ?"),
]


def nvidia_smi_used_mib() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15, check=True).stdout
        return int(out.strip().splitlines()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def backend_tree(pid: int) -> set[int]:
    """PIDs du backend (uvicorn et ses enfants), llama-server exclu."""
    try:
        root = psutil.Process(pid)
        procs = [root, *root.children(recursive=True)]
    except psutil.Error:
        return set()
    return {p.pid for p in procs if not p.name().lower().startswith("llama-server")}


def sse(client: httpx.Client, parent: str, text: str) -> tuple[list[tuple[str, dict]], float]:
    events, name, start = [], None, time.perf_counter()
    with client.stream("POST", "/turns/execute", json={"parent_node_id": parent, "user_input": text}) as response:
        for line in response.iter_lines():
            if line.startswith("event: "):
                name = line[7:]
            elif line.startswith("data: ") and name:
                events.append((name, json.loads(line[6:])))
    return events, round(time.perf_counter() - start, 2)


def wait_committed(client: httpx.Client, node_id: str) -> dict:
    for _ in range(600):
        view = client.get(f"/nodes/{node_id}").json()
        if view["node"]["sidecar_status"] != "pending":
            return view
        time.sleep(0.5)
    raise TimeoutError(f"sidecar still pending for {node_id}")


def main() -> None:
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "LLAMA_SERVER_AUTOSTART": "true", "CONFIG_WATCH_INTERVAL_S": "0",
           "HISTORY_MAX_TURNS": "2", "DATABASE_PATH": str(DATA / "orchestrator.sqlite"),
           "LANCEDB_PATH": str(DATA / "lancedb"), "ASSETS_DIR": str(DATA / "assets"), "TTS_CACHE_DIR": str(DATA / "tts"),
           "MODULE_CONTROLS_PATH": str(DATA / "module_controls.json"), "LLAMA_SERVER_LOG": str(DATA / "llama.log")}
    telemetry = GpuTelemetry(interval_s=0.5).start()
    pdh = PdhGpuProcessMemory()
    log = (DATA / "backend.log").open("w", encoding="utf-8")
    backend = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(PORT)], cwd=REPO,
                               env=env, stdout=log, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    results: dict = {"turns": [], "vram_turns": []}

    def vram(label: str) -> dict:
        sample = telemetry.mark(label)
        per_pid = pdh.sample()
        backend_dedicated = sum(per_pid.get(pid, (0, 0))[0] for pid in backend_tree(backend.pid))
        entry = {"label": label, "nvidia_smi_used_mib": nvidia_smi_used_mib(),
                 "llama_dedicated_mib": round(sample.engines.get("llama", (0, 0))[0] / MIB, 1),
                 "backend_dedicated_mib": round(backend_dedicated / MIB, 1)}
        results["vram_turns"].append(entry)
        return entry

    try:
        client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=httpx.Timeout(900.0, connect=5.0))
        for _ in range(600):
            try:
                if client.get("/health").status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.5)
        health = client.get("/health").json()
        results["health"] = {k: health[k] for k in ("version", "rag_memory", "tts", "llama_process")}
        print("health", results["health"], flush=True)
        boot = client.post("/sessions", json={"title": "Essai réel cognition", "entities": ENTITIES}).json()
        results["session"] = {"id": boot["session"]["id"], "title": boot["session"]["title"]}
        time.sleep(2.0)
        print("vram", vram("llama prêt, avant le 1er tour"), flush=True)

        parent, nodes = boot["root_node"]["node_id"], []
        for label, text in TURNS:
            events, wall = sse(client, parent, text)
            committed = next((d for n, d in events if n == "turn_committed"), None)
            if committed is None:
                raise RuntimeError(f"{label}: no turn_committed ({[n for n, _ in events][-5:]})")
            node_id = committed["node"]["node_id"]
            view = wait_committed(client, node_id)
            meta = view["state"]["sidecar_metadata"]
            prompt = view["node"]["xray_metadata"].get("prompt") or {}
            bloc3 = next((b["text"] for b in prompt.get("blocks", []) if b["index"] == 3), "")
            trace = view["memory"]["rag_trace"]
            window = nodes[-2:]  # tours visibles au Bloc 4 du préfixe de ce tour (HISTORY_MAX_TURNS=2)
            stage = [(e["data"].get("char"), e["data"].get("action"))
                     for e in view["node"]["xray_metadata"].get("events", []) if e["event"] == "stage_cue"]
            speakers = sorted({e["data"].get("char") for e in view["node"]["xray_metadata"].get("events", [])
                               if e["event"] == "text_chunk" and e["data"].get("kind") == "dialogue"})
            turn = {
                "label": label, "node_id": node_id, "input": text, "wall_s": wall,
                "narration": view["node"]["assistant_output"][:600], "stage_cues": stage, "speakers": speakers,
                "bloc3": bloc3, "rag_trace": {k: v for k, v in trace.items() if k != "memories"},
                "injected": [{k: m[k] for k in ("node_id", "hop", "score", "cosine", "lexical", "summary",
                                                "perspectives", "cooldown")} for m in trace.get("memories", [])],
                "bloc4_window": window,
                "bloc3_bloc4_disjoint": not set(trace.get("injected_node_ids", [])) & set(window),
                "memory": {k: v for k, v in (meta.get("memory") or {}).items() if k != "defrag"},
                "defrag": (meta.get("memory") or {}).get("defrag"),
                "epistemic": meta.get("epistemic"),
                "summary": None,
            }
            results["turns"].append(turn)
            nodes.append(node_id)
            parent = node_id
            print(label, json.dumps({k: turn[k] for k in ("wall_s", "stage_cues", "speakers", "rag_trace",
                                                         "epistemic", "bloc3_bloc4_disjoint")},
                                    ensure_ascii=False)[:900], flush=True)
            print("vram", vram(f"après {label}"), flush=True)

        # Résumés indexés (LanceDB) pour le rapport : témoins, projections, wikilinks, consolidation.
        import lancedb
        table = lancedb.connect(str(DATA / "lancedb")).open_table("episodic_memories")
        rows = {r["node_id"]: r for r in table.search().limit(100).to_list()}
        for turn in results["turns"]:
            row = rows.get(turn["node_id"])
            if row:
                turn["summary"] = {"text": row["summary_text"], "importance": round(float(row["importance_score"]), 3),
                                   "witnesses": json.loads(row["witnesses_json"]),
                                   "perspectives": json.loads(row["perspective_json"]),
                                   "wikilinks": json.loads(row["wikilinks_json"]),
                                   "superseded_by": json.loads(row["superseded_by_json"])}

        by_label = {t["label"]: t for t in results["turns"]}
        t1, t4, t6, t7 = (by_label[k] for k in ("T1", "T4", "T6", "T7"))
        results["checks"] = {
            "t1_witnesses": (t1["summary"] or {}).get("witnesses"),
            "t4_active_witnesses": t4["rag_trace"].get("active_witnesses"),
            "t4_secret_absent_from_bloc3": not any(re.search(m, t4["bloc3"], re.I) for m in SECRET_MARKERS),
            "t4_t1_not_injected": t1["node_id"] not in t4["rag_trace"].get("injected_node_ids", []),
            "t4_unwitnessed_count": t4["rag_trace"].get("unwitnessed_count"),
            "all_bloc3_bloc4_disjoint": all(t["bloc3_bloc4_disjoint"] for t in results["turns"]),
            "evicted_bloc4_counts": [t["rag_trace"].get("evicted_bloc4_count") for t in results["turns"]],
            "t6_injected": t6["rag_trace"].get("injected_node_ids"),
            "t7_cooldown_penalized": t7["rag_trace"].get("cooldown_penalized_ids"),
            "t3_node": by_label["T3"]["node_id"],
            "t3_superseded_by": (by_label["T3"]["summary"] or {}).get("superseded_by"),
            "active_witnesses_by_turn": {t["label"]: t["rag_trace"].get("active_witnesses") for t in results["turns"]},
        }
        baseline = results["vram_turns"][0]
        results["vram_drift"] = {
            "nvidia_smi_used_mib": [v["nvidia_smi_used_mib"] for v in results["vram_turns"]],
            "nvidia_smi_drift_mib": max(v["nvidia_smi_used_mib"] or 0 for v in results["vram_turns"])
            - (baseline["nvidia_smi_used_mib"] or 0),
            "llama_dedicated_mib": [v["llama_dedicated_mib"] for v in results["vram_turns"]],
            "llama_drift_mib": round(max(v["llama_dedicated_mib"] for v in results["vram_turns"])
                                     - baseline["llama_dedicated_mib"], 1),
            "backend_dedicated_max_mib": max(v["backend_dedicated_mib"] for v in results["vram_turns"]),
        }
        print("checks", json.dumps(results["checks"], ensure_ascii=False), flush=True)
        print("drift", json.dumps(results["vram_drift"]), flush=True)

        # Captures X-Ray réelles (Playwright, frontend Vite branché sur ce backend).
        scenario = {"title": results["session"]["title"],
                    "nodes": {"isolation": t4["node_id"], "recall": t6["node_id"], "cooldown": t7["node_id"]}}
        (DATA / "playwright_scenario.json").write_text(json.dumps(scenario), encoding="utf-8")
        captured = subprocess.run(
            "npx playwright test -c playwright.real.config.ts --reporter=line", cwd=REPO / "frontend", shell=True,
            env={**os.environ, "REAL_BACKEND_URL": f"http://127.0.0.1:{PORT}",
                 "REAL_SCENARIO": str(DATA / "playwright_scenario.json"),
                 "COGNITION_AUDIT_DIR": str(REPO / "tech_specs" / "v1.3.0-cognition_ui_audit")},
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        results["playwright_real"] = {"returncode": captured.returncode, "tail": captured.stdout[-1500:]}
        print("playwright", captured.returncode, captured.stdout[-600:], flush=True)
    finally:
        if backend.poll() is None:
            backend.send_signal(signal.CTRL_BREAK_EVENT if sys.platform == "win32" else signal.SIGTERM)
            try:
                backend.wait(timeout=60)
            except subprocess.TimeoutExpired:
                backend.kill()
        log.close()
        telemetry.stop()
        pdh.close()
        results["vram"] = telemetry.summary()
        results["vram_marks"] = [(m.label, round(m.device_used / GIB, 3),
                                  {k: round(v[0] / GIB, 3) for k, v in m.engines.items()}) for m in telemetry.marks]
        (DATA / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print("vram", json.dumps(results["vram"]), flush=True)


if __name__ == "__main__":
    main()
