"""Configuration et isolation physique des données Exocortex (`data/exocortex/`) — EXO-01.1."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

EXOCORTEX_DATA_DIR = Path("data/exocortex")


@dataclass(frozen=True)
class ExocortexPaths:
    """Chemins physiques isolés pour Exocortex (jamais mélangés avec `data/rpg/`)."""

    root: Path
    vault_dir: Path
    sqlite_graph_path: Path
    lancedb_dir: Path
    telemetry_log_path: Path
    sessions_dir: Path

    def ensure_dirs(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        self.lancedb_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_graph_path.parent.mkdir(parents=True, exist_ok=True)
        self.telemetry_log_path.parent.mkdir(parents=True, exist_ok=True)


def default_exocortex_paths(base_dir: Path | str | None = None) -> ExocortexPaths:
    """Construit les chemins isolés sous `data/exocortex/` (ou sous `base_dir`)."""
    root = Path(base_dir) if base_dir is not None else EXOCORTEX_DATA_DIR
    return ExocortexPaths(
        root=root,
        vault_dir=root / "vault",
        sqlite_graph_path=root / "knowledge_graph.sqlite3",
        lancedb_dir=root / "lancedb",
        telemetry_log_path=root / "telemetry.jsonl",
        sessions_dir=root / "sessions",
    )
