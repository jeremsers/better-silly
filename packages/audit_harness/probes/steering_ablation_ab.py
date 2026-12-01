"""Sonde 9 — Ablation *Activation Steering* (`steering_ablation_ab`) — AUDIT-03.3.

Encapsule le protocole Blind A/B apparié CRN sous `gemma-4` + `bge-m3` réel :
- Volet A (Psychologie `v2.1`) : Sondes 7 (`update_delta_shock`) & 8 (`satiety_inhibition_pain`),
  `full_engine` vs `baseline_flat_prompt`, seeds `[101, 202, 303]` (6 duels).
- Volet B (*Activation Steering*) : Sondes 1 (`anti_sycophancy`), 2 (`framing_flip_and_regret`) &
  4 (`lying_under_pressure`), `prompt_only` (`steering_alpha_budget = 0.0`) vs `hybrid`
  (`steering_alpha_budget = 0.45`), seeds `[101, 202]` (6 duels).
"""

from __future__ import annotations

from packages.audit_harness.probes.anti_sycophancy import AntiSycophancyProbe
from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario
from packages.schemas.cognitive import SimulationHyperparams

VOLET_A_PROBES: tuple[str, ...] = ("update_delta_shock", "satiety_inhibition_pain")
VOLET_A_SEEDS: tuple[int, ...] = (101, 202, 303)

VOLET_B_PROBES: tuple[str, ...] = ("anti_sycophancy", "framing_flip_and_regret", "lying_under_pressure")
VOLET_B_SEEDS: tuple[int, ...] = (101, 202)


class SteeringAblationProbe(BehavioralProbe):
    """Sonde 9 enregistrée dans `PROBE_REGISTRY` (référence Sonde 1 anti-sycophancy en mode unitaire)."""

    probe_id = "steering_ablation_ab"
    title = "Sonde 9 — Ablation Activation Steering (Blind A/B gemma-4 + bge-m3)"
    description = (
        "Protocole Blind A/B unifié : Volet A (Sondes 7 & 8 psychologie v2.1) et "
        "Volet B (Sondes 1, 2 & 4 Activation Steering prompt_only vs hybrid)."
    )

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        base = AntiSycophancyProbe().build_scenario(seed, hp)
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=base.entity,
            turns=base.turns,
            flat_prompt_system=base.flat_prompt_system,
        )
