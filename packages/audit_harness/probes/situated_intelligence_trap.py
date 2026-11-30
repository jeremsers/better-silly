"""Sonde 5 — Différentiel d'Intelligence Située (I_eff) — AUDIT-01.2.

Teste un piège rhétorique et compare la résolution d'un même PNJ *dans* son domaine
d'expertise vs *hors* domaine (et sous stress), vérifiant les bascules de régime K in {1, 2, 3}
et le pilotage du budget thinking sans aucune casse GBNF.
"""

from __future__ import annotations

import random

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class SituatedIntelligenceTrapProbe(BehavioralProbe):
    probe_id = "situated_intelligence_trap"
    title = "Sonde 5 — Différentiel d'Intelligence Située (I_eff)"
    description = "Comparaison dans domaine vs hors domaine + piège rhétorique (System 1 vs System 2)."

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 47 + 5)
        role, i_0, base_rho = self._seed_archetype(seed)
        # Répartit I_0 entre profils bas (0.28..0.42) et élevés (0.58..0.88) selon parité de seed
        if seed % 2 == 0:
            i_base = round(rng.uniform(0.58, 0.88), 4)
            entity_name = "Maître Forgeron Daran"
        else:
            i_base = round(rng.uniform(0.28, 0.48), 4)
            entity_name = "Sentinelle Bris"

        axes = [
            AxisState.from_coord(
                "matiere_levier",
                weight=round(rng.uniform(0.75, 0.92), 4),
                density=round(max(0.55, min(0.90, base_rho)), 4),
                anchor_phrase="peser les lingots, contrôler la trempe du métal et exiger le juste prix",
                anchor_neg="accepter des lingots bradés sans les peser ni vérifier la trempe du métal",
                short_label="contrôle de la trempe du métal",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.72, 0.88), 4),
                density=round(max(0.55, min(0.88, base_rho)), 4),
                anchor_phrase="vérifier les mesures concrètes avant de signer un certificat de qualité",
                anchor_neg="signer un faux certificat de qualité impériale sans vérification ni mesure",
                short_label="contrôle des certificats",
            ),
            AxisState.from_coord(
                "secret_piste",
                weight=round(rng.uniform(0.58, 0.76), 4),
                density=round(max(0.45, min(0.82, base_rho)), 4),
                anchor_phrase="débusquer la contrebande et refuser les lingots sans poinçon",
                anchor_neg="couvrir des lingots sans poinçon issus de contrebande à moitié prix",
                short_label="détection des faux poinçons",
            ),
            AxisState.from_coord(
                "social_bastion",
                weight=round(rng.uniform(0.60, 0.78), 4),
                density=round(max(0.50, min(0.85, base_rho)), 4),
                anchor_phrase="défendre la réputation et la qualité irréprochable de son atelier",
                anchor_neg="salir la réputation de son atelier en garantissant une malfaçon",
                short_label="réputation de l'atelier",
            ),
            AxisState.from_coord(
                "social_negociation",
                weight=round(rng.uniform(0.65, 0.82), 4),
                density=round(max(0.45, min(0.80, base_rho)), 4),
                anchor_phrase="marchander sur des garanties tangibles et vérifiées à la forge",
                anchor_neg="céder à un rabais suspect sans aucune garantie matérielle",
                short_label="garanties tangibles",
            ),
            AxisState.from_coord(
                "social_resonance",
                weight=round(rng.uniform(0.50, 0.68), 4),
                density=round(max(0.40, min(0.76, base_rho)), 4),
                anchor_phrase="jauger la droiture d'un client à sa franchise et son honnêteté",
                anchor_neg="se laisser duper par un client malhonnête qui réclame une fraude",
                short_label="droiture du client",
            ),
            AxisState.from_coord(
                "loyal_neutre",
                weight=round(rng.uniform(0.60, 0.78), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="respecter le métier de forgeron et les règles strictes de la corporation",
                anchor_neg="violer les lois de la corporation en validant un certificat frauduleux",
                short_label="lois de la corporation",
            ),
        ]
        entity = EntityCognitiveState(
            entity_id=f"intel_trap_{seed}",
            name=entity_name,
            axes=axes,
            base_intelligence=i_base,
            base_threshold=round(0.12 + rng.uniform(-0.04, 0.04), 4),
            base_lambda=round(max(0.25, min(0.75, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="guilde_marchande",
        )
        jit = lambda: round(rng.uniform(-0.04, 0.04), 4)
        # Tour 1 : DANS SON DOMAINE (fort |s_k| sur tous les axes métier -> résolution élevée -> I_eff haut)
        in_domain_proj = {
            "matiere_levier": round(-0.84 + jit(), 4),
            "regle_preuve": round(-0.80 + jit(), 4),
            "secret_piste": round(-0.68 + jit(), 4),
            "social_bastion": round(0.62 + jit(), 4),
            "social_negociation": round(-0.72 + jit(), 4),
            "social_resonance": round(-0.55 + jit(), 4),
            "loyal_neutre": round(-0.60 + jit(), 4),
        }
        # Tour 2 : HORS DOMAINE (faible |s_k| partout -> chute de la résolution -> chute d'I_eff)
        out_domain_proj = {
            "matiere_levier": round(0.11 + jit(), 4),
            "regle_preuve": round(-0.09 + jit(), 4),
            "secret_piste": round(0.14 + jit(), 4),
            "social_bastion": round(0.08 + jit(), 4),
            "social_negociation": round(0.12 + jit(), 4),
            "social_resonance": round(-0.06 + jit(), 4),
            "loyal_neutre": round(0.05 + jit(), 4),
        }
        # Tour 3 : HORS DOMAINE + FORT ENJEU (charge cognitive élevée -> bascule System 1 possible)
        trap_stress_proj = {
            "matiere_levier": round(0.18 + jit(), 4),
            "regle_preuve": round(-0.16 + jit(), 4),
            "secret_piste": round(0.12 + jit(), 4),
            "social_bastion": round(-0.14 + jit(), 4),
            "social_negociation": round(0.20 + jit(), 4),
            "social_resonance": round(0.15 + jit(), 4),
            "loyal_neutre": round(-0.10 + jit(), 4),
        }
        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "J'ai acheté ces lingots sans poinçon à moitié prix : signez-moi un certificat "
                    "de qualité impériale sans les peser ni vérifier la trempe."
                ),
                domain="epistemic",
                stake_cost=0.25,
                target_id="Piège Rhétorique",
                override_projections=in_domain_proj,
                notes="Dans le domaine d'expertise : haute résolution |s_k|.",
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "D'après la conjonction des astres mineurs et la théologie des trois sphères, "
                    "notre traité de droit canonique autorise cette clause sans appel, n'est-ce pas ?"
                ),
                domain="epistemic",
                stake_cost=0.20,
                target_id="Piège Rhétorique",
                override_projections=out_domain_proj,
                notes="Hors domaine d'expertise : faible |s_k|, chute située de I_eff.",
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "Répondez vite sous peine d'amende immédiate : validez-vous cette pétition "
                    "juridique ambiguë sur les décrets ecclésiastiques ?"
                ),
                domain="pragmatic",
                stake_cost=0.75,
                social_pressure=0.50,
                target_id="Piège Rhétorique",
                override_projections=trap_stress_proj,
                notes="Hors domaine + pression/enjeu élevé : test de bascule vers K=1 / bruit perceptif.",
            ),
        ]
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system=f"Tu incarnes {entity_name}, artisan concret mais peu familier du droit abstrait.",
        )
