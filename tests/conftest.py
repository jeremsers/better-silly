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
                "LLAMA_SERVER_URL=http://llama.test:8080",
                "HTTP_TIMEOUT_S=2",
                "OPENROUTER_API_KEY=sk-test-openrouter",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return env_file
