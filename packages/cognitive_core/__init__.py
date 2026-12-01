"""packages/cognitive_core — Pipeline cognitif CPU 7 étages, solveur, taxonomie et transmission (0 Mo VRAM)."""

from packages.cognitive_core.bipolar_projection import (
    clamp_precomputed_projection,
    project_axis_bipolar,
    project_axis_unidirectional,
    project_axis_value,
)
from packages.cognitive_core.embedding_interface import (
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)
from packages.cognitive_core.isomorphism import (
    HALFORD_MAX_K,
    build_topological_signature,
    compute_isomorphism_similarity,
    enforce_halford_k,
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
    "HALFORD_MAX_K",
    "LatentTransmissionProjector",
    "MockEmbeddingProvider",
    "WorldProbabilityTensor",
    "build_topological_signature",
    "clamp_precomputed_projection",
    "compute_isomorphism_similarity",
    "contains_technical_leak",
    "enforce_halford_k",
    "generate_weighted_choices",
    "project_axis_bipolar",
    "project_axis_unidirectional",
    "project_axis_value",
    "refine_player_input_once",
]
