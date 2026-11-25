"""Essai réel M9 (v1.4.0-extensions) : llama-server réel (gemma-4-26B-A4B, 2 slots) et bge-m3 CPU.

Usage : `.venv/Scripts/python tests/e2e/real_extensions_run.py` (llama-server configuré dans `.env`). Le backend est
lancé sur données isolées (`data/real_extensions/`, port 8040) et possède llama-server.

  1. EXT-02 : forge d'un scénario (pitch → Architecte réel, GBNF `entity_forge.gbnf` → Critic de forge) ; pack injecté
     atomiquement dans une session vide (nœud `state_override`).
  2. Tours réels dans cette session : indications sonores du Narrateur (EXT-01, SSE `sfx`), 4 choix « Low-Input »
     (UI-01, `suggested_choices` sous GBNF), aucun identifiant d'entité dans le flux ni le texte persisté (CLN-01).
  3. EXT-01 sur bge-m3 réel (processus du script) : résolution FR / EN d'un jeu d'indications, cache LRU.
  4. VRAM : `nvidia-smi`, mémoire dédiée de llama-server et de l'arbre de processus du backend (PDH), à chaque étape.
  5. Captures Visual Novel plein écran de la session réelle (`frontend/playwright.real.config.ts`).

Résultats : `data/real_extensions/results.json` (copiés dans `tech_specs/M9_v1.4.0-extensions/`).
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

DATA = REPO / "data" / "real_extensions"
PORT = 8040
MIB = 1024 * 1024
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)

PITCH = ("Un port pluvieux au XVIIIe siècle. Une contrebandière veut empoisonner l'aubergiste qui la fait chanter, "
         "tandis qu'un douanier incorruptible enquête sur une cargaison disparue.")
TURNS = [
    "J'ouvre la lourde porte de la taverne et je secoue mon manteau trempé.",
    "Je m'assieds au comptoir et je demande discrètement des nouvelles de la cargaison disparue.",
    "Je fais tinter quelques pièces sur le bois du comptoir pour délier les langues.",
]
SFX_CUES = [
    ("porte en bois qui grince", "door_creak"), ("door_creak", "door_creak"), ("bruit de pas sur les pavés", "footsteps_stone"),
    ("tonnerre qui gronde au loin", "rain_thunder"), ("verres qui trinquent", "glass_clink"),
    ("une épée tirée de son fourreau", "sword_unsheath"), ("froissement d'une lettre", "paper_rustle"),
    ("pièces d'or dans une bourse", "coin_pouch"), ("feu de cheminée qui crépite", "fire_crackle"),
    ("une mélodie triste au violon", None),
]


def nvidia_smi_used_mib() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15, check=True).stdout
        return int(out.strip().splitlines()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def backend_tree(pid: int) -> set[int]:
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
    raise TimeoutError(node_id)


def sfx_on_real_bge() -> dict:
    """EXT-01 sur bge-m3 réel (CPU, ce processus) : jeu d'indications FR / EN, latences avec et sans cache."""
    from backend.memory.memory_store import OnnxEmbedder
    from backend.multimodal.sfx_engine import SfxEngine

    embedder = OnnxEmbedder(REPO / "models" / "bge-m3-onnx")
    engine = SfxEngine(DATA / "sfx_probe", embedder, clock=lambda: 0.0)
    rows = []
    for cue, expected in SFX_CUES:
        start = time.perf_counter()
        match = engine.resolve_cue(cue, use_cooldown=False)
        cold_ms = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        engine.resolve_cue(cue, use_cooldown=False)
        warm_ms = (time.perf_counter() - start) * 1000
        rows.append({"cue": cue, "expected": expected, "got": match.sfx_id if match else None,
                     "score": match.score if match else None, "cosine": match.cosine if match else None,
                     "lexical": match.lexical if match else None, "cold_ms": round(cold_ms, 2),
                     "warm_ms": round(warm_ms, 4), "ok": (match.sfx_id if match else None) == expected})
    return {"providers": embedder.providers, "rows": rows, "accuracy": sum(r["ok"] for r in rows) / len(rows)}


def main() -> None:
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "LLAMA_SERVER_AUTOSTART": "true", "CONFIG_WATCH_INTERVAL_S": "0",
           "DATABASE_PATH": str(DATA / "orchestrator.sqlite"), "LANCEDB_PATH": str(DATA / "lancedb"),
           "ASSETS_DIR": str(DATA / "assets"), "TTS_CACHE_DIR": str(DATA / "tts"), "SFX_DIR": str(DATA / "sfx"),
           "MODULE_CONTROLS_PATH": str(DATA / "module_controls.json"), "LLAMA_SERVER_LOG": str(DATA / "llama.log")}
    telemetry = GpuTelemetry(interval_s=0.5).start()
    pdh = PdhGpuProcessMemory()
    log = (DATA / "backend.log").open("w", encoding="utf-8")
    backend = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(PORT)], cwd=REPO,
                               env=env, stdout=log, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    results: dict = {"vram": [], "turns": []}

    def vram(label: str) -> dict:
        sample = telemetry.mark(label)
        per_pid = pdh.sample()
        entry = {"label": label, "nvidia_smi_used_mib": nvidia_smi_used_mib(),
                 "llama_dedicated_mib": round(sample.engines.get("llama", (0, 0))[0] / MIB, 1),
                 "backend_dedicated_mib": round(sum(per_pid.get(p, (0, 0))[0] for p in backend_tree(backend.pid)) / MIB, 1)}
        results["vram"].append(entry)
        print("vram", entry, flush=True)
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
        boot = client.post("/sessions", json={"title": "Essai réel extensions", "entities": []}).json()
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        time.sleep(2.0)
        vram("llama prêt")

        # 1. EXT-02 — forge réelle, puis injection atomique à la racine.
        started = time.perf_counter()
        forged = client.post("/entities/forge", json={"session_id": sid, "pitch": PITCH, "num_npcs": 3,
                                                      "tone": "noir, intrigue portuaire", "apply_immediately": True})
        body = forged.json()
        results["forge"] = {"status_code": forged.status_code, "wall_s": round(time.perf_counter() - started, 1)}
        if forged.status_code == 200:
            package = body["package"]
            results["forge"].update({
                "attempts": [{k: a.get(k) for k in ("pass", "status", "errors", "latency_ms", "tokens_used")}
                             for a in body["attempts"]],
                "entities": [{"name": e["name"], "traits": e.get("traits"), "initial_state": e["initial_state"],
                              "agendas": [a["objective"] for a in e["hidden_agendas"]]} for e in package["entities"]],
                "world_state": package["world_state"], "opening_scene": package["opening_scene"],
                "arrays_in_initial_state": sum(1 for e in body["entities"]
                                               if any(isinstance(v, list) for v in e["initial_state"].values())),
                "applied_node": body["applied"]["node"]["node_id"],
            })
            parent = body["applied"]["node"]["node_id"]
        else:
            results["forge"]["detail"] = body.get("detail")
            parent = root
        print("forge", json.dumps(results["forge"], ensure_ascii=False)[:1500], flush=True)
        vram("après forge")

        # 2. Tours réels : bruitages, 4 choix, aucun identifiant d'entité dans le flux.
        for text in TURNS:
            events, wall = sse(client, parent, text)
            committed = next(d for n, d in events if n == "turn_committed")["node"]
            view = wait_committed(client, committed["node_id"])
            names = [n for n, _ in events]
            chars = [d.get("char") for n, d in events if n in ("text_chunk", "stage_cue") and d.get("char")]
            turn = {
                "input": text, "wall_s": wall, "events": sorted(set(names)),
                "sfx_cues": [d.get("cue") for n, d in events if n == "sfx_cue"],
                "sfx": [{k: d.get(k) for k in ("sfx_id", "score", "cosine", "lexical", "cue")} for n, d in events if n == "sfx"],
                "choices_streamed": "choices" in names,
                "choices": view["choices"],
                "speakers": sorted(set(chars)),
                "uuid_in_stream": any(UUID.search(c) for c in chars),
                "uuid_in_output": bool(UUID.search(view["node"]["assistant_output"])),
                "witnesses": (view["state"]["sidecar_metadata"].get("epistemic") or {}).get("witnesses"),
                "narration": view["node"]["assistant_output"][:500],
            }
            results["turns"].append(turn)
            print("turn", json.dumps({k: turn[k] for k in ("wall_s", "sfx_cues", "sfx", "choices_streamed", "speakers",
                                                         "uuid_in_stream", "witnesses")}, ensure_ascii=False), flush=True)
            print("choices", json.dumps(view["choices"], ensure_ascii=False)[:900], flush=True)
            vram(f"après tour {len(results['turns'])}")
            parent = committed["node_id"]

        # 3. EXT-01 sur bge-m3 réel.
        results["sfx_bge"] = sfx_on_real_bge()
        print("sfx", json.dumps(results["sfx_bge"], ensure_ascii=False)[:1500], flush=True)
        vram("après sondage SFX (bge-m3 CPU)")

        # 4. Captures VN plein écran de la session réelle.
        scenario = {"title": boot["session"]["title"], "node": parent}
        (DATA / "playwright_scenario.json").write_text(json.dumps(scenario), encoding="utf-8")
        captured = subprocess.run(
            "npx playwright test -c playwright.real.config.ts vn.real --reporter=line", cwd=REPO / "frontend", shell=True,
            env={**os.environ, "REAL_BACKEND_URL": f"http://127.0.0.1:{PORT}",
                 "REAL_SCENARIO": str(DATA / "playwright_scenario.json"),
                 "VN_AUDIT_DIR": str(REPO / "tech_specs" / "v1.4.0-extensions_ui_audit")},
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
        results["vram_summary"] = telemetry.summary()
        results["vram_marks"] = [(m.label, round(m.device_used / GIB, 3),
                                  {k: round(v[0] / GIB, 3) for k, v in m.engines.items()}) for m in telemetry.marks]
        if results["vram"]:
            base = results["vram"][0]
            results["vram_drift"] = {
                "llama_dedicated_mib": [v["llama_dedicated_mib"] for v in results["vram"]],
                "llama_drift_mib": round(max(v["llama_dedicated_mib"] for v in results["vram"]) - base["llama_dedicated_mib"], 1),
                "backend_dedicated_max_mib": max(v["backend_dedicated_mib"] for v in results["vram"]),
                "nvidia_smi_used_mib": [v["nvidia_smi_used_mib"] for v in results["vram"]],
            }
        (DATA / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print("drift", json.dumps(results.get("vram_drift")), flush=True)


if __name__ == "__main__":
    main()
