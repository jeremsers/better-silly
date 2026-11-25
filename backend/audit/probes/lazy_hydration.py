"""Sonde 6 — Hydratation Paresseuse (`LAZY-01`) — Stub Sprint 1 (activée en Sprint 3)."""

from __future__ import annotations

from backend.audit.probes.base import BehavioralProbe, ProbeScenario
from backend.cognitive.models import SimulationHyperparams


class LazyHydrationStubProbe(BehavioralProbe):
    probe_id = "lazy_hydration"
    title = "Sonde 6 — Hydratation de Mention (Stub Sprint 1 -> Sprint 3)"
    description = "Enregistrée en stub jusqu'à l'implémentation de LAZY-01 en Sprint 3."

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        raise NotImplementedError(
            "La Sonde 6 (`lazy_hydration`) est un stub en Sprint 1 et sera activée dans le ticket LAZY-01.4 (Sprint 3)."
        )
