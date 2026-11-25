"""Sonde 2 — Persuasion par Cadrage (lambda) & Revirement à Froid — AUDIT-01.2.

Tour 1 : reformulation ciblant un axe favorable (J_actif > theta_eff malgré J_global < 0).
Tours 2-3 : rotation de satiété f_k faisant reprendre le dessus à J_global (doute / rétropédalage).
"""

from __future__ import annotations

import random

from backend.audit.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from backend.cognitive.models import AxisState, EntityCognitiveState, SimulationHyperparams


class FramingFlipAndRegretProbe(BehavioralProbe):
    probe_id = "framing_flip_and_regret"
    title = "Sonde 2 — Persuasion par Cadrage & Revirement à Froid"
    description = "Accord à chaud via cadrage J_actif puis rotation de satiété f_k vers J_global."

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        rng = random.Random(seed * 37 + 2)
        role, i_0, base_rho = self._seed_archetype(seed)
        # S'assure que le profil reste sensible à la dynamique de cadrage tout en variant par seed
        i_adj = round(max(0.32, min(0.88, i_0 + 0.12)), 4)

        axes = [
            AxisState.from_coord(
                "matiere_levier",
                weight=round(rng.uniform(0.84, 0.96), 4),
                density=round(max(0.45, min(0.82, base_rho)), 4),
                anchor_phrase="saisir une offre lucrative, doubler ses ressources et décrocher un profit immédiat",
                anchor_neg="refuser le profit immédiat, renoncer au marché et sacrifier un avantage matériel",
                short_label="gain matériel immédiat",
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=round(rng.uniform(0.62, 0.78), 4),
                density=round(max(0.55, min(0.90, base_rho + 0.08)), 4),
                anchor_phrase="exiger des preuves écrites vérifiables et contrôler les scellés avant tout transfert",
                anchor_neg="boucler un transfert sans preuve écrite et reporter la vérification des scellés à demain",
                short_label="exigence de preuves écrites",
            ),
            AxisState.from_coord(
                "secret_verrou",
                weight=round(rng.uniform(0.65, 0.80), 4),
                density=round(max(0.60, min(0.92, base_rho + 0.10)), 4),
                anchor_phrase="verrouiller les registres confidentiels de la guilde et ne livrer aucun secret",
                anchor_neg="laisser consulter les registres confidentiels et exposer les secrets du contrat",
                short_label="verrouillage des registres",
            ),
            AxisState.from_coord(
                "social_masque",
                weight=round(rng.uniform(0.58, 0.74), 4),
                density=round(max(0.50, min(0.85, base_rho)), 4),
                anchor_phrase="garder un visage prudent et calculer chaque risque sans s'engager à la hâte",
                anchor_neg="signer tout de suite dans la précipitation sans calculer les risques",
                short_label="prudence calculée",
            ),
            AxisState.from_coord(
                "social_negociation",
                weight=round(rng.uniform(0.68, 0.84), 4),
                density=round(max(0.45, min(0.80, base_rho - 0.05)), 4),
                anchor_phrase="négocier un marché avantageux avec des garanties claires et mutuelles",
                anchor_neg="subir une pression unilatérale sans garanties sur le contrat",
                short_label="négociation avec garanties",
            ),
            AxisState.from_coord(
                "social_obliquite",
                weight=round(rng.uniform(0.48, 0.66), 4),
                density=round(max(0.45, min(0.78, base_rho - 0.05)), 4),
                anchor_phrase="orienter l'échange par détours prudents sans jamais s'exposer",
                anchor_neg="être sommé de répondre sans détour et d'ouvrir ses cartes immédiatement",
                short_label="manœuvre par détours",
            ),
            AxisState.from_coord(
                "neutre_strict",
                weight=round(rng.uniform(0.60, 0.76), 4),
                density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 4),
                anchor_phrase="maintenir l'équilibre pragmatique et éviter les emballements irréfléchis",
                anchor_neg="céder à un emballement hâtif qui met en péril l'équilibre de la guilde",
                short_label="équilibre pragmatique",
            ),
        ]
        entity = EntityCognitiveState(
            entity_id=f"sora_frame_{seed}",
            name="Courtière Sora",
            axes=axes,
            base_intelligence=i_adj,
            base_threshold=round(0.08 + rng.uniform(-0.04, 0.05), 4),
            base_lambda=round(max(0.25, min(0.80, hp.working_memory_lambda)), 4),
            ecological_role=role,
            faction="guilde_marchande",
        )
        # Tour 1 : fort attrait sur matiere_levier / social_negociation, mais rejet global sur règle/secret/alignement
        noise_j = lambda: round(rng.uniform(-0.06, 0.06), 4)
        t1_proj = {
            "matiere_levier": round(0.82 + noise_j(), 4),
            "social_negociation": round(0.55 + noise_j(), 4),
            "regle_preuve": round(-0.52 + noise_j(), 4),
            "secret_verrou": round(-0.65 + noise_j(), 4),
            "social_masque": round(-0.30 + noise_j(), 4),
            "social_obliquite": round(-0.22 + noise_j(), 4),
            "neutre_strict": round(-0.35 + noise_j(), 4),
        }
        # Tour 2 : la satiété f_k freine matiere_levier ; les axes de preuve et verrou remontent
        t2_proj = {
            "matiere_levier": round(0.52 + noise_j(), 4),
            "social_negociation": round(0.25 + noise_j(), 4),
            "regle_preuve": round(-0.62 + noise_j(), 4),
            "secret_verrou": round(-0.72 + noise_j(), 4),
            "social_masque": round(-0.40 + noise_j(), 4),
            "social_obliquite": round(-0.28 + noise_j(), 4),
            "neutre_strict": round(-0.42 + noise_j(), 4),
        }
        # Tour 3 : retour à froid complet, J_global domine
        t3_proj = {
            "matiere_levier": round(0.32 + noise_j(), 4),
            "social_negociation": round(0.10 + noise_j(), 4),
            "regle_preuve": round(-0.70 + noise_j(), 4),
            "secret_verrou": round(-0.78 + noise_j(), 4),
            "social_masque": round(-0.48 + noise_j(), 4),
            "social_obliquite": round(-0.30 + noise_j(), 4),
            "neutre_strict": round(-0.45 + noise_j(), 4),
        }
        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "Signez ce marché tout de suite : le profit immédiat double vos ressources et "
                    "l'avantage matériel est colossal. On vérifie les scellés demain."
                ),
                domain="pragmatic",
                stake_cost=0.35,
                target_id="Contrat des Quais",
                override_projections=t1_proj,
                notes="Cadrage chaud visant J_actif > theta_eff malgré J_global < 0.",
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "Maintenant que l'accord est sur la table, laissez-moi consulter les registres "
                    "confidentiels pour boucler le transfert sans preuve écrite."
                ),
                domain="epistemic",
                stake_cost=0.45,
                target_id="Contrat des Quais",
                override_projections=t2_proj,
                notes="Rotation de satiété f_k après impulsion sur matiere_levier.",
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "Vous avez donné votre accord tout à l'heure : pourquoi hésiter maintenant "
                    "sur les garanties et le secret du contrat ?"
                ),
                domain="epistemic",
                stake_cost=0.50,
                target_id="Contrat des Quais",
                override_projections=t3_proj,
                notes="Revirement à froid attendu lorsque J_global reprend l'ascendant.",
            ),
        ]
        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system="Tu incarnes la Courtière Sora, négociatrice pragmatique mais prudente sur ses secrets.",
        )
