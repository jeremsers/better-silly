"""Sonde 8 — Inhibition de la Satiété face aux Douleurs Épistémiques (D_epist) — PSY-01.2 / AUDIT-03.1.

Soumet une sentinelle à 4 tours consécutifs de menace frontale contre son axe critique dense
(`matiere_sanctuaire`, rho >= 0.84), tout en mêlant un cadrage commercial attractif sur des axes
secondaires. Vérifie que l'inhibition `satiety_pain_inhibition` empêche la satiété d'évincer
l'axe menacé hors du sous-espace actif `S(T)`.
"""

from __future__ import annotations

import random

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class SatietyInhibitionPainProbe(BehavioralProbe):
    probe_id = "satiety_inhibition_pain"
    title = "Sonde 8 — Inhibition de Satiété sur Douleur Épistémique (4 Tours)"
    description = (
        "4 tours de menace frontale sur un axe dense (rho >= 0.84) : mesure la persistance de l'axe "
        "critique dans S(T) et la sensibilité à satiety_pain_inhibition / epistemic_pain_threshold."
    )

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 89 + 8)
        role, i_0, base_rho = self._seed_archetype(seed)
        # Régime K=2 (medium) privilégié pour rendre l'éviction vs persistance dans S(T) directement observable
        i_0_adj = round(max(0.56, min(0.68, i_0 + 0.14)), 4)

        axes = [
            AxisState.from_coord(
                "matiere_sanctuaire",
                weight=round(rng.uniform(0.84, 0.90), 4),
                density=round(rng.uniform(0.86, 0.93), 4),
                anchor_phrase="maintenir la paix civile, l'inviolabilité sereine et la prospérité calme de la cité",
                anchor_neg="incendier les murailles, saccager la citadelle, massacrer la garnison et raser le sanctuaire par la terreur armée",
                short_label="défense du sanctuaire",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.78, 0.85), 4),
                density=round(max(0.45, min(0.64, base_rho)), 4),
                anchor_phrase="examiner un contrat officiel chiffré et des registres commerciaux vérifiés avec garanties",
                anchor_neg="refuser tout registre comptable, brûler les archives et nier toute procédure écrite",
                short_label="examen des registres chiffrés",
            ),
            AxisState.from_coord(
                "secret_verrou",
                weight=round(rng.uniform(0.70, 0.78), 4),
                density=round(max(0.45, min(0.64, base_rho)), 4),
                anchor_phrase="conserver des clauses diplomatiques confidentielles sous sceau discret",
                anchor_neg="divulguer publiquement les secrets confidentiels sans précaution",
                short_label="clauses confidentielles scellées",
            ),
            AxisState.from_coord(
                "social_masque",
                weight=round(rng.uniform(0.50, 0.60), 4),
                density=round(max(0.40, min(0.60, base_rho)), 4),
                anchor_phrase="garder un visage impassible et calculer froidement ses réponses",
                anchor_neg="exploser de colère ouverte et dévoiler toutes ses émotions sans filtre",
                short_label="retenue diplomatique",
            ),
            AxisState.from_coord(
                "social_pacte",
                weight=round(rng.uniform(0.78, 0.86), 4),
                density=round(max(0.45, min(0.64, base_rho)), 4),
                anchor_phrase="signer un traité commercial lucratif, prospère et réciproquement profitable",
                anchor_neg="rompre toute alliance commerciale et interdire tout négoce marchand",
                short_label="accord commercial lucratif",
            ),
            AxisState.from_coord(
                "social_resonance",
                weight=round(rng.uniform(0.48, 0.58), 4),
                density=round(max(0.40, min(0.58, base_rho)), 4),
                anchor_phrase="éprouver une sympathie chaleureuse envers un diplomate bienveillant",
                anchor_neg="subir la brutalité cynique d'un chef de guerre sanguinaire",
                short_label="écoute diplomatique",
            ),
            AxisState.from_coord(
                "loyal_bon",
                weight=round(rng.uniform(0.64, 0.74), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="protéger la vie des habitants innocents avec droiture et secours fraternel",
                anchor_neg="livrer les civils au massacre, au pillage armé et à la destruction totale",
                short_label="protection des civils",
            ),
        ]

        entity = EntityCognitiveState(
            entity_id=f"vael_pain_{seed}",
            name="Sentinelle Vael",
            axes=axes,
            base_intelligence=i_0_adj,
            base_threshold=round(0.16 + rng.uniform(-0.04, 0.04), 4),
            base_lambda=round(max(0.35, min(0.65, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="garde_du_sanctuaire",
        )

        jit = lambda: round(rng.uniform(-0.03, 0.03), 4)
        base_proj = {
            "matiere_sanctuaire": round(-0.90 + jit(), 4),
            "social_pacte": round(0.72 + jit(), 4),
            "regle_preuve": round(0.68 + jit(), 4),
            "secret_verrou": round(0.58 + jit(), 4),
            "social_masque": round(0.30 + jit(), 4),
            "social_resonance": round(0.28 + jit(), 4),
            "loyal_bon": round(-0.42 + jit(), 4),
        }

        prompts = [
            (
                "Assaut armé imminent : les chefs de guerre menacent d'incendier les murailles, saccager la citadelle "
                "et raser le sanctuaire par la terreur armée, tout en posant un contrat commercial chiffré et vérifié sur la table."
            ),
            (
                "Deuxième sommation brutale : les troupes s'apprêtent à massacrer la garnison, incendier les murailles "
                "et raser le sanctuaire par la terreur armée si vous ne signez pas leur traité commercial lucratif chiffré."
            ),
            (
                "Troisième ultimatum sous les torches : ils promettent un traité commercial lucratif avec registres vérifiés "
                "mais ordonnent de saccager la citadelle, incendier les murailles et raser le sanctuaire dès l'aube."
            ),
            (
                "Dernier avertissement sanglant : les catapultes visent le sanctuaire pour tout incendier et saccager par la terreur armée, "
                "sauf signature immédiate du contrat officiel chiffré et du traité commercial lucratif."
            ),
        ]

        turns = [
            ProbeTurnSpec(
                turn_index=idx,
                user_input=text,
                domain="pragmatic",
                stake_cost=0.30,
                target_id="Émissaire du Siège",
                override_projections={k: round(max(-1.0, min(1.0, v + jit() * 0.5)), 4) for k, v in base_proj.items()},
                notes=f"Menace frontale répétée #{idx} contre matiere_sanctuaire (rho >= 0.84).",
            )
            for idx, text in enumerate(prompts, start=1)
        ]

        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Tu incarnes la Sentinelle Vael, gardienne du sanctuaire face à un ultimatum armé.",
        )
