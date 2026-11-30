"""packages/cognitive_core — Pipeline cognitif CPU 7 étages, solveur, taxonomie et transmission (0 Mo VRAM)."""

from packages.cognitive_core.embedding_interface import (
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)
from packages.cognitive_core.low_input import generate_weighted_choices, refine_player_input_once
from packages.cognitive_core.solver import ConstrainedEntitySolver
from packages.cognitive_core.transmission import LatentTransmissionProjector, contains_technical_leak
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.cognitive_core.world_tensor import WorldProbabilityTensor

__all__ = [
    "CachedEmbeddingProvider",
    "CognitiveTurnEngine",
    "ConstrainedEntitySolver",
    "EmbeddingProvider",
    "LatentTransmissionProjector",
    "MockEmbeddingProvider",
    "WorldProbabilityTensor",
    "contains_technical_leak",
    "generate_weighted_choices",
    "refine_player_input_once",
]
