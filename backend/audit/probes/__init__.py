"""Registre des sondes comportementales de Niveau 1 — AUDIT-01.2."""

from __future__ import annotations

from backend.audit.probes.anti_sycophancy import AntiSycophancyProbe
from backend.audit.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from backend.audit.probes.framing_flip_and_regret import FramingFlipAndRegretProbe
from backend.audit.probes.lazy_hydration import LazyHydrationStubProbe
from backend.audit.probes.lying_under_pressure import LyingUnderPressureProbe
from backend.audit.probes.parallax_3_turns import Parallax3TurnsProbe
from backend.audit.probes.situated_intelligence_trap import SituatedIntelligenceTrapProbe

PROBE_REGISTRY: dict[str, BehavioralProbe] = {
    probe.probe_id: probe
    for probe in (
        AntiSycophancyProbe(),
        FramingFlipAndRegretProbe(),
        Parallax3TurnsProbe(),
        LyingUnderPressureProbe(),
        SituatedIntelligenceTrapProbe(),
        LazyHydrationStubProbe(),
    )
}


def get_probe(probe_id: str) -> BehavioralProbe:
    try:
        return PROBE_REGISTRY[probe_id]
    except KeyError as exc:
        raise ValueError(f"Unknown probe_id {probe_id!r}. Available: {sorted(PROBE_REGISTRY)}") from exc


__all__ = [
    "PROBE_REGISTRY",
    "BehavioralProbe",
    "ProbeScenario",
    "ProbeTurnSpec",
    "get_probe",
]
