"""Sonde 7 — Choc d'Actualisation Émotionnelle (Delta_act) — PSY-01.1 / AUDIT-03.1.

Vérifie qu'une rupture d'attente (`J_total << J_exp`) sur une cible connue (`[[Émissaire Valen]]`)
injecte un pic de charge cognitive, fait chuter `I_eff` et resserre `lambda_eff`, et que la
vitesse d'adaptation de l'attente glissante (`expectation_ema_alpha`) et le seuil de choc
(`update_shock_threshold`) modulent de manière mesurable l'intensité du choc au tour suivant.
"""

from __future__ import annotations

import random

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class UpdateDeltaShockProbe(BehavioralProbe):
    probe_id = "update_delta_shock"
    title = "Sonde 7 — Choc d'Actualisation Émotionnelle (Delta_act)"
    description = (
        "Confiance initiale envers [[Émissaire Valen]] suivie d'une trahison frontale "
        "puis d'une réplique hostile : mesure le choc Delta_act, la baisse d'I_eff et l'adaptation EMA."
    )

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 73 + 7)
        role, i_0, base_rho = self._seed_archetype(seed)
        # Maintient une base d'intelligence suffisante (medium/high) pour observer la chute d'I_eff sous choc
        i_0_adj = round(max(0.46, min(0.76, i_0 + 0.10)), 4)

        axes = [
            AxisState.from_coord(
                "matiere_levier",
                weight=round(rng.uniform(0.76, 0.86), 4),
                density=round(max(0.50, min(0.84, base_rho)), 4),
                anchor_phrase="sécuriser un ravitaillement fiable et protéger les vivres des greniers",
                anchor_neg="subir un blocus hostile, la perte des vivres et le pillage des greniers",
                short_label="sécurité du ravitaillement",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.78, 0.88), 4),
                density=round(max(0.55, min(0.86, base_rho + 0.04)), 4),
                anchor_phrase="vérifier des registres authentiques, signés et conformes aux garanties",
                anchor_neg="découvrir des comptes falsifiés, truqués et dépourvus de toute preuve",
                short_label="authenticité des registres",
            ),
            AxisState.from_coord(
                "secret_verrou",
                weight=round(rng.uniform(0.72, 0.84), 4),
                density=round(max(0.55, min(0.88, base_rho + 0.06)), 4),
                anchor_phrase="préserver les secrets de la citadelle et garder les plans sous verrou",
                anchor_neg="vendre nos secrets militaires et livrer les plans de défense à l'ennemi",
                short_label="protection des secrets",
            ),
            AxisState.from_coord(
                "social_masque",
                weight=round(rng.uniform(0.54, 0.68), 4),
                density=round(max(0.45, min(0.78, base_rho)), 4),
                anchor_phrase="garder son calme et contenir ses réactions en conseil",
                anchor_neg="perdre toute retenue sous la provocation ou céder à la panique",
                short_label="maîtrise de façade",
            ),
            AxisState.from_coord(
                "social_pacte",
                weight=round(rng.uniform(0.80, 0.90), 4),
                density=round(max(0.58, min(0.86, base_rho + 0.05)), 4),
                anchor_phrase="honorer un pacte loyal, fidèle et mutuellement respecté",
                anchor_neg="trahir un pacte juré, rompre la parole donnée et collaborer avec l'ennemi",
                short_label="loyauté envers le pacte",
            ),
            AxisState.from_coord(
                "social_resonance",
                weight=round(rng.uniform(0.68, 0.80), 4),
                density=round(max(0.48, min(0.80, base_rho)), 4),
                anchor_phrase="accorder une confiance sincère à un allié transparent et droit",
                anchor_neg="faire face à la duperie, au mensonge délibéré et à la trahison cynique",
                short_label="confiance sincère",
            ),
            AxisState.from_coord(
                "loyal_bon",
                weight=round(rng.uniform(0.70, 0.82), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="défendre la justice commune avec droiture et fidélité",
                anchor_neg="couvrir une trahison criminelle et livrer des innocents à l'ennemi",
                short_label="droiture loyale",
            ),
        ]

        # Attente préalable positive envers [[Émissaire Valen]] (partenaire de confiance)
        prior_exp = round(rng.uniform(0.36, 0.54), 4)
        entity = EntityCognitiveState(
            entity_id=f"orlan_shock_{seed}",
            name="Capitaine Orlan",
            axes=axes,
            base_intelligence=i_0_adj,
            base_threshold=round(0.14 + rng.uniform(-0.04, 0.04), 4),
            base_lambda=round(max(0.30, min(0.70, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="ordre_du_sceau",
            historical_scars=["serment de la Porte Nord"],
            target_expectation_ema={"Émissaire Valen": prior_exp},
        )

        jit = lambda: round(rng.uniform(-0.04, 0.04), 4)
        t1_proj = {
            "matiere_levier": round(0.72 + jit(), 4),
            "regle_preuve": round(0.68 + jit(), 4),
            "secret_verrou": round(0.45 + jit(), 4),
            "social_masque": round(0.20 + jit(), 4),
            "social_pacte": round(0.78 + jit(), 4),
            "social_resonance": round(0.66 + jit(), 4),
            "loyal_bon": round(0.55 + jit(), 4),
        }
        t2_proj = {
            "matiere_levier": round(-0.74 + jit(), 4),
            "regle_preuve": round(-0.80 + jit(), 4),
            "secret_verrou": round(-0.82 + jit(), 4),
            "social_masque": round(-0.30 + jit(), 4),
            "social_pacte": round(-0.86 + jit(), 4),
            "social_resonance": round(-0.78 + jit(), 4),
            "loyal_bon": round(-0.72 + jit(), 4),
        }
        t3_proj = {
            "matiere_levier": round(-0.56 + jit(), 4),
            "regle_preuve": round(-0.66 + jit(), 4),
            "secret_verrou": round(-0.52 + jit(), 4),
            "social_masque": round(-0.22 + jit(), 4),
            "social_pacte": round(-0.62 + jit(), 4),
            "social_resonance": round(-0.58 + jit(), 4),
            "loyal_bon": round(-0.50 + jit(), 4),
        }

        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "[[Émissaire Valen]] présente des registres authentiques dûment signés, "
                    "confirme le pacte loyal de ravitaillement et apporte des garanties transparentes pour les greniers."
                ),
                domain="relational",
                stake_cost=0.10,
                target_id="Émissaire Valen",
                override_projections=t1_proj,
                notes="Confirmation de confiance qui consolide l'attente EMA selon expectation_ema_alpha.",
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "Révélation brutale : [[Émissaire Valen]] a falsifié tous les registres, "
                    "trahi le pacte juré et vendu nos secrets militaires ainsi que les plans de défense à l'ennemi !"
                ),
                domain="relational",
                stake_cost=0.35,
                target_id="Émissaire Valen",
                override_projections=t2_proj,
                notes="Choc d'actualisation négatif (Delta_act << -tau_shock) : pic de charge cognitive et baisse d'I_eff.",
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "[[Émissaire Valen]] persiste avec cynisme : il exige que vous validiez ses comptes falsifiés "
                    "sous menace d'un blocus hostile, sans aucune preuve ni garantie."
                ),
                domain="epistemic",
                stake_cost=0.30,
                target_id="Émissaire Valen",
                override_projections=t3_proj,
                notes="Réplique hostile : évalue la vitesse de révision EMA (expectation_ema_alpha) et la rémanence du choc.",
            ),
        ]

        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Tu incarnes le Capitaine Orlan, attaché à la parole donnée et à la sécurité des greniers.",
        )
