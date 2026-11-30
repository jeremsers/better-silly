"""Contrat commun des sondes comportementales (Niveau 1) — AUDIT-01.2."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from packages.schemas.cognitive import CutDomain, EcologicalRole, EntityCognitiveState, SimulationHyperparams


@dataclass(frozen=True)
class ProbeTurnSpec:
    """Description d'un tour d'une sonde comportementale."""

    turn_index: int
    user_input: str
    domain: CutDomain = "epistemic"
    stake_cost: float = 0.25
    social_pressure: float = 0.0
    target_id: str | None = None
    event_intensity: float = 0.20
    # Projections signées structurées optionnelles pour calibration déterministe fine :
    # si None, calculées dynamiquement par l'EmbeddingProvider (bge-m3 ou mock).
    override_projections: dict[str, float] | None = None
    notes: str = ""


@dataclass(frozen=True)
class ProbeScenario:
    probe_id: str
    title: str
    description: str
    entity: EntityCognitiveState
    turns: list[ProbeTurnSpec]
    flat_prompt_system: str = ""
    metadata: dict[str, str] = field(default_factory=dict)


class BehavioralProbe(ABC):
    """Interface d'une sonde comportementale reproductible sur graine appariée."""

    probe_id: str
    title: str
    description: str

    @abstractmethod
    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        """Construit l'état initial PNJ et la séquence de tours de façon déterministe pour `seed`."""

    @staticmethod
    def _seed_archetype(seed: int) -> tuple[EcologicalRole, float, float]:
        """Dérive de manière déterministe un archétype contrasté depuis la graine appariée.

        Couvre les 4 archétypes prescrits : Pilier dense, Opportuniste médian,
        Dissident plastique, et profil à I_0 bas.
        """
        rng = random.Random(seed)
        bucket = seed % 4
        if bucket == 0:
            return "pilier", round(rng.uniform(0.68, 0.88), 4), round(rng.uniform(0.78, 0.92), 4)
        if bucket == 1:
            return "opportuniste", round(rng.uniform(0.48, 0.72), 4), round(rng.uniform(0.50, 0.68), 4)
        if bucket == 2:
            return "dissident", round(rng.uniform(0.58, 0.85), 4), round(rng.uniform(0.32, 0.48), 4)
        return "observateur", round(rng.uniform(0.24, 0.38), 4), round(rng.uniform(0.55, 0.75), 4)
