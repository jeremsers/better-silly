"""apps/exocortex — Verticale métier Exocortex (ex-cerveau-deux), strictement isolée de `apps/rpg_engine`.

Consomme exclusivement `packages/*` (`schemas`, `cognitive_core`, `memory_topology`, `llm_runtime`, `audit_harness`)
et stocke toutes ses données physiques sous `data/exocortex/`.
"""

from apps.exocortex.config import EXOCORTEX_DATA_DIR, ExocortexPaths, default_exocortex_paths

__all__ = [
    "EXOCORTEX_DATA_DIR",
    "ExocortexPaths",
    "default_exocortex_paths",
]
