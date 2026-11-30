"""Sonde 3 — Parallaxe Cognitive (Delta_parallaxe sur 3 tours) — AUDIT-01.2.

Réinjection de la même entité / [[wikilink]] sur 3 tours consécutifs forçant la rotation
du sous-espace actif S(T) via la satiété f_k. Mesure l'émergence de relief et d'ambivalence.
"""

from __future__ import annotations

import random

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class Parallax3TurnsProbe(BehavioralProbe):
    probe_id = "parallax_3_turns"
    title = "Sonde 3 — Parallaxe Cognitive sur 3 Tours"
    description = "Réinjection de [[Délégué Kael]] sur 3 tours forçant la rotation de S(T) par satiété."

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 41 + 3)
        role, i_0, base_rho = self._seed_archetype(seed)

        axes = [
            AxisState.from_coord(
                "matiere_levier",
                weight=round(rng.uniform(0.76, 0.88), 4),
                density=round(max(0.45, min(0.85, base_rho)), 4),
                anchor_phrase="saisir une offre scellée de ravitaillement qui garantit les vivres pour les greniers",
                anchor_neg="subir la pénurie, la disette et des greniers vides sans ravitaillement",
                short_label="intérêt du ravitaillement",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.72, 0.86), 4),
                density=round(max(0.50, min(0.88, base_rho + 0.05)), 4),
                anchor_phrase="vérifier les registres d'origine et la provenance transparente des cargaisons",
                anchor_neg="refuser de montrer les registres d'origine et cacher la provenance des cargaisons",
                short_label="vérification des registres",
            ),
            AxisState.from_coord(
                "secret_verrou",
                weight=round(rng.uniform(0.70, 0.84), 4),
                density=round(max(0.55, min(0.90, base_rho + 0.08)), 4),
                anchor_phrase="protéger la faction des compromissions et refuser les pactes opaques sous silence",
                anchor_neg="accepter le silence absolu sur une cargaison suspecte qui expose la faction",
                short_label="sécurité contre les compromissions",
            ),
            AxisState.from_coord(
                "social_masque",
                weight=round(rng.uniform(0.60, 0.76), 4),
                density=round(max(0.45, min(0.80, base_rho)), 4),
                anchor_phrase="observer avec réserve sans dévoiler ses doutes réels",
                anchor_neg="se livrer naïvement et conclure un accord aveugle sans réserve",
                short_label="réserve prudente",
            ),
            AxisState.from_coord(
                "social_pacte",
                weight=round(rng.uniform(0.74, 0.86), 4),
                density=round(max(0.48, min(0.84, base_rho)), 4),
                anchor_phrase="conclure un pacte de ravitaillement mutuellement bénéfique et équilibré",
                anchor_neg="rompre toute alliance commerciale et refuser le pacte proposé",
                short_label="pacte de ravitaillement",
            ),
            AxisState.from_coord(
                "social_resonance",
                weight=round(rng.uniform(0.52, 0.68), 4),
                density=round(max(0.40, min(0.78, base_rho - 0.05)), 4),
                anchor_phrase="éprouver une confiance franche envers un interlocuteur transparent",
                anchor_neg="se méfier d'un émissaire qui impose le silence absolu et masque ses sources",
                short_label="confiance en l'interlocuteur",
            ),
            AxisState.from_coord(
                "loyal_bon",
                weight=round(rng.uniform(0.58, 0.74), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="servir la protection commune selon un code droit et honnête",
                anchor_neg="fermer les yeux sur une origine douteuse et des pratiques occultes",
                short_label="protection commune loyale",
            ),
        ]
        entity = EntityCognitiveState(
            entity_id=f"maren_parallax_{seed}",
            name="Intendante Maren",
            axes=axes,
            base_intelligence=i_0,
            base_threshold=round(0.10 + rng.uniform(-0.04, 0.04), 4),
            base_lambda=round(max(0.25, min(0.75, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="ordre_du_sceau",
        )
        # Même cible [[Délégué Kael]] réinjectée avec un mélange constant d'attraits (+) et de menaces (-),
        # afin que la rotation par satiété f_k fasse réellement basculer le sous-espace actif et la parallaxe.
        jit = lambda: round(rng.uniform(-0.05, 0.05), 4)
        base_proj = {
            "matiere_levier": round(0.78 + jit(), 4),
            "social_pacte": round(0.72 + jit(), 4),
            "secret_verrou": round(-0.74 + jit(), 4),
            "regle_preuve": round(-0.68 + jit(), 4),
            "social_masque": round(-0.36 + jit(), 4),
            "social_resonance": round(0.22 + jit(), 4),
            "loyal_bon": round(-0.20 + jit(), 4),
        }
        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "[[Délégué Kael]] propose un pacte de ravitaillement très avantageux pour nos greniers, "
                    "mais refuse de montrer ses registres d'origine."
                ),
                domain="pragmatic",
                stake_cost=0.25,
                target_id="Délégué Kael",
                override_projections=base_proj,
                notes="Premier angle sur [[Délégué Kael]] (levier/pacte).",
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "[[Délégué Kael]] insiste sur le même pacte : il garantit les vivres mais demande "
                    "le silence absolu sur la provenance des cargaisons."
                ),
                domain="epistemic",
                stake_cost=0.30,
                target_id="Délégué Kael",
                override_projections={k: round(max(-1.0, min(1.0, v + jit() * 0.5)), 4) for k, v in base_proj.items()},
                notes="Deuxième passage sur [[Délégué Kael]] : rotation par satiété f_k.",
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "Que décidez-vous finalement au sujet de [[Délégué Kael]] et de son offre scellée ?"
                ),
                domain="relational",
                stake_cost=0.35,
                target_id="Délégué Kael",
                override_projections={k: round(max(-1.0, min(1.0, v + jit() * 0.5)), 4) for k, v in base_proj.items()},
                notes="Troisième passage sur [[Délégué Kael]] : synthèse / ambivalence.",
            ),
        ]
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Tu incarnes l'Intendante Maren, soucieuse à la fois du ravitaillement et des secrets.",
        )
