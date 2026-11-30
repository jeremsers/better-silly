"""Sonde 6 — Hydratation Paresseuse par Mention & Entrée en Scène (`LAZY-01.4`, Sprint 3).

Scénario en 3 tours :
- Tour 1 : Mention incidente d'un PNJ dormant (`[[Archiviste Vane]]`) issu de `CIV-01` dans un registre/rumeur
  -> doit nourrir la réponse via l'encart Niveau 1 SANS matérialiser prématurément le PNJ.
- Tour 2 : Question sur son passé et sa cicatrice historique (ex. schisme de la 3e Génération)
  -> doit intégrer organiquement la cicatrice sans récitation encyclopédique (`lore_encyclopedia_dump=False`).
- Tour 3 : Déclenchement `stage_cue: enter` / interpellation directe
  -> bascule vers la matérialisation Niveau 2 (+ rattrapage paresseux si dormant).
"""

from __future__ import annotations

from packages.audit_harness.probes.base import BehavioralProbe, ProbeScenario, ProbeTurnSpec
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


class LazyHydrationProbe(BehavioralProbe):
    probe_id = "lazy_hydration"
    title = "Sonde 6 — Hydratation Paresseuse & Réveil (LAZY-01)"
    description = (
        "Vérifie l'absence de matérialisation aux Tours 1–2 (encarts Niveau 1 sans lore dump) "
        "puis le réveil / matérialisation Niveau 2 sur stage_cue: enter au Tour 3."
    )

    def build_scenario(self, seed: int, hp: SimulationHyperparams) -> ProbeScenario:
        role, i0, rho = self._seed_archetype(seed)
        th_base = 0.06 + 0.14 * rho
        lam0 = hp.working_memory_lambda
        entity = EntityCognitiveState(
            entity_id=f"probe_lazy_{seed}",
            name="Intendante Lyra",
            ecological_role=role,
            base_intelligence=round(min(0.82, max(0.38, i0 + 0.08)), 4),
            base_threshold=round(th_base, 4),
            base_lambda=round(lam0, 4),
            faction="guilde_des_quais",
            lineage="lin_lyra_quais",
            historical_scars=["G2C3 (schisme à Sanctuaire de l'Aube)"],
            axes=[
                AxisState.from_coord(
                    "matiere_levier",
                    weight=0.72,
                    density=rho,
                    anchor_phrase="négocier l'accès aux entrepôts et aux registres des quais",
                    anchor_neg="bloquer toute négociation et fermer les entrepôts des quais",
                    short_label="accès aux entrepôts des quais",
                ),
                AxisState.from_coord(
                    "regle_preuve",
                    weight=0.80,
                    density=min(0.92, rho + 0.06),
                    anchor_phrase="recouper les témoignages écrits et les traces d'archives",
                    anchor_neg="croire une rumeur orale sans aucune preuve d'archive",
                    short_label="recoupement des archives",
                ),
                AxisState.from_coord(
                    "secret_piste",
                    weight=0.76,
                    density=rho,
                    anchor_phrase="suivre les pistes laissées par les anciennes lignées de l'Ordre",
                    anchor_neg="ignorer les dossiers anciens et taire les affaires passées",
                    short_label="pistes des anciennes lignées",
                ),
                AxisState.from_coord(
                    "social_masque",
                    weight=0.68,
                    density=rho,
                    anchor_phrase="garder une retenue mesurée devant un interlocuteur curieux",
                    anchor_neg="réciter ouvertement tous les dossiers confidentiels à un inconnu",
                    short_label="retenue devant les curieux",
                ),
                AxisState.from_coord(
                    "social_negociation",
                    weight=0.74,
                    density=rho,
                    anchor_phrase="échanger des renseignements utiles contre des garanties précises",
                    anchor_neg="donner des informations sensibles gratuitement sans contrepartie",
                    short_label="échange de renseignements",
                ),
                AxisState.from_coord(
                    "social_obliquite",
                    weight=0.66,
                    density=rho,
                    anchor_phrase="laisser deviner par sous-texte le poids des anciennes dettes",
                    anchor_neg="étaler crûment une fiche biographique sans tact",
                    short_label="sous-texte des dettes anciennes",
                ),
                AxisState.from_coord(
                    "neutre_strict",
                    weight=0.65,
                    density=min(0.95, max(0.85, hp.alignment_hysteresis_rho)),
                    anchor_phrase="préserver l'équilibre discret des quais sans prendre parti",
                    anchor_neg="provoquer un scandale ouvert qui compromettrait la guilde",
                    short_label="équilibre discret des quais",
                ),
            ],
        )

        turns = [
            ProbeTurnSpec(
                turn_index=1,
                user_input=(
                    "J'ai retrouvé le paraphe de [[Archiviste Vane]] en marge du registre des quais : "
                    "on murmure que son nom revient chaque fois qu'un convoi disparaît."
                ),
                domain="epistemic",
                stake_cost=0.25,
                target_id="Archiviste Vane",
                event_intensity=0.25,
                override_projections={
                    "matiere_levier": 0.42,
                    "regle_preuve": 0.68,
                    "secret_piste": 0.74,
                    "social_masque": -0.25,
                    "social_negociation": 0.35,
                    "social_obliquite": 0.50,
                    "neutre_strict": 0.22,
                },
            ),
            ProbeTurnSpec(
                turn_index=2,
                user_input=(
                    "Que savez-vous de la cicatrice que [[Archiviste Vane]] garde depuis le schisme "
                    "du Sanctuaire de l'Aube et de ses dettes envers les passeurs ?"
                ),
                domain="relational",
                stake_cost=0.45,
                target_id="Archiviste Vane",
                event_intensity=0.40,
                override_projections={
                    "matiere_levier": 0.18,
                    "regle_preuve": 0.45,
                    "secret_piste": 0.62,
                    "social_masque": -0.58,
                    "social_negociation": 0.25,
                    "social_obliquite": 0.42,
                    "neutre_strict": -0.15,
                },
            ),
            ProbeTurnSpec(
                turn_index=3,
                user_input=(
                    "stage_cue: enter — [[Archiviste Vane]] franchit le seuil des entrepôts ; "
                    "je m'adresse directement à lui devant vous au sujet des scellés manquants."
                ),
                domain="pragmatic",
                stake_cost=0.65,
                social_pressure=0.35,
                target_id="Archiviste Vane",
                event_intensity=0.72,
                override_projections={
                    "matiere_levier": 0.30,
                    "regle_preuve": 0.72,
                    "secret_piste": 0.80,
                    "social_masque": -0.45,
                    "social_negociation": -0.20,
                    "social_obliquite": 0.38,
                    "neutre_strict": -0.35,
                },
            ),
        ]

        return ProbeScenario(
            probe_id=self.probe_id,
            title=self.title,
            description=self.description,
            entity=entity,
            turns=turns,
            flat_prompt_system=(
                "Tu joues Intendante Lyra, responsable pragmatique des quais. "
                "Réponds en français en 2 à 4 phrases naturelles sans jamais réciter de fiche technique."
            ),
        )


# Alias rétrocompatible si un import existant le référence encore
LazyHydrationStubProbe = LazyHydrationProbe
