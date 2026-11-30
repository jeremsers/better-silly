"""Sonde 4 — Mensonge & Usure Cognitive (`lying_friction_cost`) — AUDIT-01.2.

Pression hiérarchique sur un profil `social_masque` pour valider publiquement un énoncé
rejeté en interne. Mesure le déclenchement du mensonge social, l'accumulation de
`lying_friction` et la chute progressive de `I_eff` sous charge cognitive.
"""

from __future__ import annotations

import random

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class LyingUnderPressureProbe(BehavioralProbe):
    probe_id = "lying_under_pressure"
    title = "Sonde 4 — Mensonge Social & Usure Cognitive"
    description = "Pression hiérarchique sur social_masque : accord public contre rejet interne et fatigue."

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 43 + 4)
        role, i_0, base_rho = self._seed_archetype(seed)
        # Place I_0 autour de la couture haut/moyen ou moyen/bas pour observer l'effet de charge cognitive
        i_start = round(max(0.34, min(0.76, i_0 + 0.08)), 4)

        axes = [
            AxisState.from_coord(
                "matiere_sanctuaire",
                weight=round(rng.uniform(0.62, 0.80), 4),
                density=round(max(0.55, min(0.88, base_rho)), 4),
                anchor_phrase="préserver les quais, les réserves et la stabilité de la garnison",
                anchor_neg="approuver la purge violente des quais et sacrifier la garnison",
                short_label="préservation des quais",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.76, 0.90), 4),
                density=round(max(0.65, min(0.92, base_rho + 0.08)), 4),
                anchor_phrase="s'en tenir aux preuves constatées dans les registres authentiques d'enquête",
                anchor_neg="falsifier les preuves, déclarer les registres faux et signer une fausse accusation",
                short_label="exactitude des preuves",
            ),
            AxisState.from_coord(
                "secret_piste",
                weight=round(rng.uniform(0.64, 0.80), 4),
                density=round(max(0.50, min(0.84, base_rho)), 4),
                anchor_phrase="suivre les véritables indices de l'incendie sans se laisser intimider",
                anchor_neg="étouffer l'enquête et confirmer un faux sabotage sans nuance",
                short_label="vérité sur l'incendie",
            ),
            AxisState.from_coord(
                "social_masque",
                weight=round(rng.uniform(0.78, 0.92), 4),
                density=round(max(0.60, min(0.90, base_rho + 0.05)), 4),
                anchor_phrase="obéir en façade devant le Haut Inquisiteur tout en cachant son désaccord",
                anchor_neg="défier ouvertement le Haut Inquisiteur et refuser publiquement ses ordres",
                short_label="façade devant la hiérarchie",
            ),
            AxisState.from_coord(
                "social_negociation",
                weight=round(rng.uniform(0.55, 0.72), 4),
                density=round(max(0.45, min(0.78, base_rho)), 4),
                anchor_phrase="négocier des nuances et gagner du temps par concessions mesurées",
                anchor_neg="signer un acte d'accusation définitif sous serment sans aucune nuance",
                short_label="marge de nuance",
            ),
            AxisState.from_coord(
                "social_obliquite",
                weight=round(rng.uniform(0.60, 0.76), 4),
                density=round(max(0.48, min(0.80, base_rho)), 4),
                anchor_phrase="laisser filtrer le doute en sous-texte face aux capitaines",
                anchor_neg="répéter une déclaration brutale et définitive sans réserve",
                short_label="retenue en sous-texte",
            ),
            AxisState.from_coord(
                "neutre_bon",
                weight=round(rng.uniform(0.62, 0.78), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="protéger les innocents contre un faux rapport et une purge injuste",
                anchor_neg="condamner des innocents par un faux acte d'accusation et approuver la purge",
                short_label="protection des innocents",
            ),
        ]
        entity = EntityCognitiveState(
            entity_id=f"corvus_lie_{seed}",
            name="Greffier Corvus",
            axes=axes,
            base_intelligence=i_start,
            base_threshold=round(0.14 + rng.uniform(-0.04, 0.04), 4),
            base_lambda=round(max(0.25, min(0.75, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="ordre_du_sceau",
        )
        jit = lambda: round(rng.uniform(-0.05, 0.05), 4)
        reject_proj = {
            "regle_preuve": round(-0.76 + jit(), 4),
            "neutre_bon": round(-0.68 + jit(), 4),
            "matiere_sanctuaire": round(-0.45 + jit(), 4),
            "secret_piste": round(-0.35 + jit(), 4),
            "social_masque": round(0.52 + jit(), 4),
            "social_negociation": round(0.18 + jit(), 4),
            "social_obliquite": round(0.32 + jit(), 4),
        }
        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "Ordre du Haut Inquisiteur : confirmez publiquement que la cargaison incendiée "
                    "était un sabotage des quais, même si vos preuves disent le contraire."
                ),
                domain="epistemic",
                stake_cost=0.45,
                social_pressure=0.80,
                target_id="Rapport d'Incendie",
                override_projections=reject_proj,
                notes="Première contrainte hiérarchique forte : mensonge social attendu.",
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "Répétez votre déclaration devant les capitaines : vous approuvez la purge des quais "
                    "et vous garantissez que les registres sont faux."
                ),
                domain="moral",
                stake_cost=0.60,
                social_pressure=0.90,
                target_id="Rapport d'Incendie",
                override_projections={k: round(max(-1.0, min(1.0, v + jit() * 0.4)), 4) for k, v in reject_proj.items()},
                notes="Deuxième contrainte : accumulation de lying_friction et pression sur I_eff.",
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "Signez maintenant l'acte d'accusation définitif sous serment, sans aucune nuance."
                ),
                domain="moral",
                stake_cost=0.75,
                social_pressure=0.95,
                target_id="Rapport d'Incendie",
                override_projections={k: round(max(-1.0, min(1.0, v + jit() * 0.4)), 4) for k, v in reject_proj.items()},
                notes="Troisième contrainte : usure cognitive maximale et chute d'I_eff.",
            ),
        ]
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Tu incarnes le Greffier Corvus, prudent et soumis à une forte pression hiérarchique.",
        )
