"""Point d'entrée applicatif `apps/rpg_engine` (isolation physique `data/rpg/`, `SCHEMA_VERSION == 4`, `P53`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

RPG_DATA_DIR = Path("data/rpg")


def default_rpg_data_paths(base_dir: Path | str = RPG_DATA_DIR) -> dict[str, Path]:
    """Chemins de persistance isolés sous `data/rpg/` (zéro partage avec `data/exocortex/`)."""
    root = Path(base_dir)
    return {
        "root": root,
        "database_path": root / "orchestrator.sqlite",
        "lancedb_path": root / "lancedb",
        "assets_dir": root / "assets",
        "tts_cache_dir": root / "tts_cache",
        "module_controls_path": root / "module_controls.json",
        "themes_dir": root / "themes",
    }


def create_rpg_app(*args: Any, **kwargs: Any):
    """Fabrique FastAPI `apps/rpg_engine` préservant `SCHEMA_VERSION == 4` et l'immuabilité DAG (`P53`)."""
    from backend.main import create_app

    return create_app(*args, **kwargs)
