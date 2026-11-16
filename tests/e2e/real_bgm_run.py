"""Essai réel M7 (BGM-04) : forge musicale ACE-Step dans Pause & Forge, puis résolution `bgm_cue` sur tours réels.

Usage : `.venv/Scripts/python tests/e2e/real_bgm_run.py` (ComfyUI sur :8188 avec ACE-Step, llama-server configuré
dans `.env`). Le backend est lancé sur données isolées (`data/real_bgm/`) et possède llama-server. Résultats :
`data/real_bgm/results.json` et la piste forgée dans `data/real_bgm/assets/<session>/bgm/`.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from tests.e2e.telemetry import GIB, GpuTelemetry  # noqa: E402

DATA = REPO / "data" / "real_bgm"
PORT = 8020
BGM = {"cue": "Boutique de Julien, nuit pluvieuse",
       "prompt_tags": "melancholic piano, soft rain ambience, nocturnal shop, calm mystery, slow tempo",
       "duration_s": 30, "tension_range": [0.0, 0.45]}


def sse(client: httpx.Client, parent: str, text: str) -> tuple[list[tuple[str, dict]], float]:
    events, name, start = [], None, time.perf_counter()
    with client.stream("POST", "/turns/execute", json={"parent_node_id": parent, "user_input": text}) as response:
        for line in response.iter_lines():
            if line.startswith("event: "):
                name = line[7:]
            elif line.startswith("data: ") and name:
                events.append((name, json.loads(line[6:])))
    return events, round(time.perf_counter() - start, 2)


def main() -> None:
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "LLAMA_SERVER_AUTOSTART": "true", "CONFIG_WATCH_INTERVAL_S": "0",
           "DATABASE_PATH": str(DATA / "orchestrator.sqlite"), "LANCEDB_PATH": str(DATA / "lancedb"),
           "ASSETS_DIR": str(DATA / "assets"), "TTS_CACHE_DIR": str(DATA / "tts"),
           "MODULE_CONTROLS_PATH": str(DATA / "module_controls.json"), "LLAMA_SERVER_LOG": str(DATA / "llama.log")}
    telemetry = GpuTelemetry(interval_s=0.5).start()
    log = (DATA / "backend.log").open("w", encoding="utf-8")
    backend = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--port", str(PORT)], cwd=REPO,
                               env=env, stdout=log, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    results: dict = {}
    try:
        client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=httpx.Timeout(900.0, connect=5.0))
        for _ in range(600):
            try:
                if client.get("/health").status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.5)
        results["health"] = {k: v for k, v in client.get("/health").json().items() if k in ("version", "rag_memory", "tts")}
        status = client.get("/system/forge-status").json()
        results["forge_status"] = {"comfyui": status["comfyui"], "audio_checkpoint": status["audio_checkpoint"]}
        print("forge-status", results["forge_status"], flush=True)
        boot = client.post("/sessions", json={"title": "Essai réel BGM", "entities": [
            {"name": "Julien", "invariants": {"core_traits": ["Méfiant", "Cupide"]},
             "initial_state": {"location": "Boutique"}}]}).json()
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]

        # 1. Forge musicale réelle (LLM arrêté, ACE-Step, /free, relance).
        telemetry.mark("avant forge")
        started = time.perf_counter()
        job = client.post("/system/pause-and-forge", json={"session_id": sid, "bgm": BGM}).json()
        print("forge accepted", job.get("job_id"), job.get("detail"), flush=True)
        while True:
            job = client.get(f"/system/forge/{job['job_id']}").json()
            if job["status"] in ("succeeded", "failed"):
                break
            time.sleep(1.0)
        results["forge"] = {"status": job["status"], "error": job["error"], "total_s": round(time.perf_counter() - started, 1),
                            "steps": [(s["name"], s["status"], s["duration_ms"], s["detail"]) for s in job["steps"]],
                            "track": job["results"].get("bgm")}
        telemetry.mark("après forge")
        print(json.dumps(results["forge"], ensure_ascii=False, indent=1), flush=True)

        # 2. Tours réels : la scène de Julien doit appeler la piste forgée (bgm_cue), puis la garder (hystérésis).
        turns = []
        parent = root
        for text in ("J'entre dans la boutique de Julien par une nuit pluvieuse et je secoue mon manteau.",
                     "Je m'approche du comptoir et je salue Julien à voix basse."):
            events, wall = sse(client, parent, text)
            names = [n for n, _ in events]
            committed = next(d for n, d in events if n == "turn_committed")["node"]["node_id"]
            view = client.get(f"/nodes/{committed}").json()
            turns.append({"text": text, "wall_s": wall, "events_tail": names[-3:],
                          "bgm_cue": next((d for n, d in events if n == "bgm_cue"), None),
                          "scene": (view["state"]["sidecar_metadata"].get("scene") or {}).get("cue"),
                          "bgm": view["bgm"]})
            print(json.dumps(turns[-1], ensure_ascii=False)[:600], flush=True)
            parent = committed
        results["turns"] = turns
        results["catalog"] = client.get(f"/sessions/{sid}/bgm", params={"node_id": parent}).json()
    finally:
        if backend.poll() is None:
            backend.send_signal(signal.CTRL_BREAK_EVENT if sys.platform == "win32" else signal.SIGTERM)
            try:
                backend.wait(timeout=60)
            except subprocess.TimeoutExpired:
                backend.kill()
        log.close()
        telemetry.stop()
        results["vram"] = telemetry.summary()
        results["vram_marks"] = [(m.label, round(m.device_used / GIB, 3),
                                  {k: round(v[0] / GIB, 3) for k, v in m.engines.items()}) for m in telemetry.marks]
        (DATA / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print("vram", json.dumps(results["vram"]), flush=True)


if __name__ == "__main__":
    main()
