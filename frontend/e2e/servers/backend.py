"""Backend FastAPI réel pour les tests Playwright : port 8010, données isolées et remises à zéro à chaque lancement.

SQLite, LanceDB, assets, cache TTS et bascules de modules vivent dans `data/playwright/` ; llama-server et ComfyUI sont
remplacés par `mock_engines.py`. Le TTS Kokoro (CPU) est réel si `models/tts/` est présent ; le RAG bge-m3 est coupé
(tests d'interface, pas de recherche sémantique).
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data" / "playwright"
PORT = int(os.environ.get("PLAYWRIGHT_BACKEND_PORT", "8010"))

if __name__ == "__main__":
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    os.chdir(REPO)
    sys.path.insert(0, str(REPO))
    os.environ.update({
        "DATABASE_PATH": str(DATA / "orchestrator.sqlite"),
        "LANCEDB_PATH": str(DATA / "lancedb"),
        "ASSETS_DIR": str(DATA / "assets"),
        "TTS_CACHE_DIR": str(DATA / "tts_cache"),
        "MODULE_CONTROLS_PATH": str(DATA / "module_controls.json"),
        "THEMES_DIR": str(DATA / "themes"),
        "BGE_M3_MODEL_DIR": str(DATA / "no-bge-m3"),
        "LLAMA_SERVER_URL": f"http://127.0.0.1:{os.environ.get('MOCK_LLAMA_PORT', '8091')}",
        "COMFYUI_URL": f"http://127.0.0.1:{os.environ.get('MOCK_COMFY_PORT', '8092')}",
        "LLAMA_SERVER_AUTOSTART": "false",
        "LLAMA_CHAT_TEMPLATE": "false",
        "CONFIG_WATCH_INTERVAL_S": "0",
        "LOG_LEVEL": "WARNING",
        "PYTHONIOENCODING": "utf-8",
    })
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=PORT, log_level="warning")
