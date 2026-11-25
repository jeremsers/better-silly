"""Noyau cognitif neuro-symbolique CPU (v2.0.0-civilizational-seed — TAX-01).

Zéro VRAM supplémentaire : toutes les grilles, solveurs, projections signées bge-m3,
intelligence située I_eff, intégrale duale, porte binaire, parallaxe et transmission
différentielle tournent exclusivement sur CPU / RAM système.
"""

from backend.cognitive.models import (
    AxisState,
    BinaryGateResult,
    CognitiveModuleSwitches,
    CognitiveRegime,
    DualIntegralResult,
    EntityCognitiveState,
    ParallaxResult,
    SimulationHyperparams,
    TurnCognitiveTrace,
)
from backend.cognitive.solver import ConstrainedEntitySolver
from backend.cognitive.taxonomy import (
    ALIGNMENT_GRID,
    ALL_COORDINATES,
    NARRATIVE_GRID,
    SOCIAL_GRID,
    CoordinateSpec,
    get_coordinate,
)
from backend.cognitive.world_tensor import FactionEducationProfile, WorldProbabilityTensor

__all__ = [
    "ALIGNMENT_GRID",
    "ALL_COORDINATES",
    "AxisState",
    "BinaryGateResult",
    "CognitiveModuleSwitches",
    "CognitiveRegime",
    "ConstrainedEntitySolver",
    "CoordinateSpec",
    "DualIntegralResult",
    "EntityCognitiveState",
    "FactionEducationProfile",
    "NARRATIVE_GRID",
    "ParallaxResult",
    "SOCIAL_GRID",
    "SimulationHyperparams",
    "TurnCognitiveTrace",
    "WorldProbabilityTensor",
    "get_coordinate",
]
