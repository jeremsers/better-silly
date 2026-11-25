from __future__ import annotations

import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO_ROUTING_MATRIX = REPO_ROOT / "config" / "routing_matrix.json"


@pytest.fixture
def config_env(tmp_path: Path) -> Path:
    """Environnement isolé : copie de la matrice de routage + .env pointant vers tmp_path."""
    matrix = tmp_path / "routing_matrix.json"
    shutil.copy(REPO_ROUTING_MATRIX, matrix)
    shutil.copytree(REPO_ROOT / "grammars", tmp_path / "grammars")  # grammaires GBNF réelles du dépôt
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                f"ROUTING_MATRIX_PATH={matrix.as_posix()}",
                "CONFIG_WATCH_INTERVAL_S=0",
                f"DATABASE_PATH={(tmp_path / 'orchestrator.sqlite').as_posix()}",
                f"LANCEDB_PATH={(tmp_path / 'lancedb').as_posix()}",
                f"GRAMMARS_DIR={(tmp_path / 'grammars').as_posix()}",
                f"BGE_M3_MODEL_DIR={(tmp_path / 'no-model').as_posix()}",  # RAG désactivé sauf test dédié
                f"TTS_MODEL_PATH={(tmp_path / 'no-model' / 'kokoro.onnx').as_posix()}",  # TTS désactivé sauf test dédié
                f"TTS_CACHE_DIR={(tmp_path / 'tts_cache').as_posix()}",
                f"MODULE_CONTROLS_PATH={(tmp_path / 'module_controls.json').as_posix()}",
                f"THEMES_DIR={(tmp_path / 'themes').as_posix()}",
                f"SFX_DIR={(tmp_path / 'sfx').as_posix()}",
                f"ASSETS_DIR={(tmp_path / 'assets').as_posix()}",
                "LLAMA_SERVER_URL=http://llama.test:8080",
                "LLAMA_CHAT_TEMPLATE=false",  # prompts bruts dans les tests (template testé à part)
                "HTTP_TIMEOUT_S=2",
                "OPENROUTER_API_KEY=sk-test-openrouter",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return env_file


# --------------------------------------------------------------------------- #
# Sidecar (MOD-E1) : réponses types pour les faux llama-server et synchronisation
# --------------------------------------------------------------------------- #
EMPTY_WORLD_UPDATE = {"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": False, "new_scene_cue": None,
                      "episodic_summary": None, "importance": 0.1}
NO_STAGNATION = {"stagnation": False, "npc_initiative": False, "directive": None}


def sidecar_reply(body: dict, world_update: dict | None = None):
    """Réponse llama-server simulée pour les rôles du Sidecar (Slot 1), sinon None."""
    import json

    import httpx

    prompt = body.get("prompt", "")
    if "[ROLE: WORLD_UPDATER]" in prompt:
        content = json.dumps(world_update if world_update is not None else EMPTY_WORLD_UPDATE)
    elif "[ROLE: PACING]" in prompt:
        content = json.dumps(NO_STAGNATION)
    else:
        return None
    return httpx.Response(200, json={"content": content, "tokens_predicted": 25, "tokens_evaluated": 900,
                                     "stopped_eos": True})


def drain_sidecar(client) -> None:
    """Attend la fin des Sidecars lancés en arrière-plan par l'application testée."""
    client.portal.call(client.app.state.sidecar.drain)
