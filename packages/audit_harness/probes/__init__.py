"""Registre des sondes comportementales de Niveau 1 — AUDIT-01.2."""

from __future__ import annotations

from packages.audit_harness.probes.anti_sycophancy import AntiSycophancyProbe
from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.audit_harness.probes.exocortex_topology_probe import ExocortexTopologyProbe
from packages.audit_harness.probes.framing_flip_and_regret import FramingFlipAndRegretProbe
from packages.audit_harness.probes.lazy_hydration import LazyHydrationProbe
from packages.audit_harness.probes.lying_under_pressure import LyingUnderPressureProbe
from packages.audit_harness.probes.parallax_3_turns import Parallax3TurnsProbe
from packages.audit_harness.probes.satiety_inhibition_pain import SatietyInhibitionPainProbe
from packages.audit_harness.probes.situated_intelligence_trap import SituatedIntelligenceTrapProbe
from packages.audit_harness.probes.steering_ablation_ab import SteeringAblationProbe
from packages.audit_harness.probes.update_delta_shock import UpdateDeltaShockProbe

PROBE_REGISTRY: dict[str, BehavioralProbe] = {
    probe.probe_id: probe
    for probe in (
        AntiSycophancyProbe(),
        FramingFlipAndRegretProbe(),
        Parallax3TurnsProbe(),
        LyingUnderPressureProbe(),
        SituatedIntelligenceTrapProbe(),
        LazyHydrationProbe(),
        UpdateDeltaShockProbe(),
        SatietyInhibitionPainProbe(),
        SteeringAblationProbe(),
        ExocortexTopologyProbe(),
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
