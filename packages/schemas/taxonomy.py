"""Référentiel canonique des 3 grilles topologiques 3×3 (27 coordonnées) — TAX-01.1 (Correction 1).

Chaque coordonnée porte désormais :
- `default_anchor` (`anchor_pos`) : pôle d'adhésion pragmatique,
- `default_anchor_neg` (`anchor_neg`) : pôle repoussoir / violation pragmatique (projection bipolaire bge-m3),
- `default_short_label` (`short_label`) : groupe nominal autonome de 3 à 5 mots (sans coupure ni guillemets).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

GridName = Literal["narrative", "social", "alignment"]


@dataclass(frozen=True, slots=True)
class CoordinateSpec:
    coord_id: str
    grid: GridName
    row: int
    col: int
    row_label: str
    col_label: str
    default_anchor: str
    default_anchor_neg: str
    default_short_label: str
    semantic_domain: str


# --------------------------------------------------------------------------- #
# Grille I — Domaine Narratif (1 choix obligatoire par ligne)
# --------------------------------------------------------------------------- #
NARRATIVE_GRID: tuple[tuple[CoordinateSpec, ...], ...] = (
    (
        CoordinateSpec(
            coord_id="matiere_sanctuaire",
            grid="narrative",
            row=0,
            col=0,
            row_label="Matière & Ressources",
            col_label="Conserver",
            default_anchor="préserver le sanctuaire, les coffres et les biens contre toute dilapidation ou cession",
            default_anchor_neg="livrer les clés du sanctuaire, brader le patrimoine ou piller les réserves",
            default_short_label="préservation du sanctuaire",
            semantic_domain="ressources conservation refuge patrimoine",
        ),
        CoordinateSpec(
            coord_id="matiere_levier",
            grid="narrative",
            row=0,
            col=1,
            row_label="Matière & Ressources",
            col_label="Exploiter",
            default_anchor="convertir les ressources en marge de manœuvre, profit immédiat et avantage matériel concret",
            default_anchor_neg="accepter une perte sèche, gaspiller ses ressources ou agir sans contrepartie matérielle",
            default_short_label="avantage matériel concret",
            semantic_domain="ressources utilité échange valeur avantage matériel",
        ),
        CoordinateSpec(
            coord_id="matiere_rupture",
            grid="narrative",
            row=0,
            col=2,
            row_label="Matière & Ressources",
            col_label="Subvertir",
            default_anchor="briser les monopoles matériels, renverser les rentes et redistribuer par rupture",
            default_anchor_neg="maintenir les privilèges établis et défendre la rente des possédants",
            default_short_label="rupture des monopoles",
            semantic_domain="ressources rupture bouleversement expropriation",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="regle_tradition",
            grid="narrative",
            row=1,
            col=0,
            row_label="Règle & Causalité",
            col_label="Conserver",
            default_anchor="tenir la coutume, la loi et les serments anciens sans jamais y déroger",
            default_anchor_neg="contourner le serment, piétiner les règles anciennes ou accorder une faveur illégale",
            default_short_label="respect des serments anciens",
            semantic_domain="règle tradition loi serment héritage coutume",
        ),
        CoordinateSpec(
            coord_id="regle_preuve",
            grid="narrative",
            row=1,
            col=1,
            row_label="Règle & Causalité",
            col_label="Exploiter",
            default_anchor="exiger des preuves vérifiables, peser les faits concrets et recouper chaque contradiction",
            default_anchor_neg="signer sans vérifier, croire une promesse aveugle ou falsifier un rapport sans preuve",
            default_short_label="exigence de preuve vérifiable",
            semantic_domain="règle preuve logique vérification enquête fait",
        ),
        CoordinateSpec(
            coord_id="regle_detournement",
            grid="narrative",
            row=1,
            col=2,
            row_label="Règle & Causalité",
            col_label="Subvertir",
            default_anchor="tordre la procédure, exploiter les failles juridiques et retourner les règles",
            default_anchor_neg="obéir aveuglément au règlement sans marge d'interprétation ni ruse",
            default_short_label="détournement des procédures",
            semantic_domain="règle détournement faille ruse contournement",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="secret_verrou",
            grid="narrative",
            row=2,
            col=0,
            row_label="Secret & Inconnu",
            col_label="Conserver",
            default_anchor="verrouiller les archives secrètes, maintenir le silence et refuser tout accès non autorisé",
            default_anchor_neg="ouvrir les archives secrètes, briser le verrou ou révéler des noms confidentiels",
            default_short_label="garde des archives secrètes",
            semantic_domain="secret verrou silence archive dissimulation",
        ),
        CoordinateSpec(
            coord_id="secret_piste",
            grid="narrative",
            row=2,
            col=1,
            row_label="Secret & Inconnu",
            col_label="Exploiter",
            default_anchor="suivre les indices discrets, flairer les fraudes et recouper les renseignements rares",
            default_anchor_neg="ignorer les indices suspects, fermer les yeux sur une fraude ou agir à l'aveugle",
            default_short_label="vigilance sur les indices",
            semantic_domain="secret piste indice renseignement observation",
        ),
        CoordinateSpec(
            coord_id="secret_revelation",
            grid="narrative",
            row=2,
            col=2,
            row_label="Secret & Inconnu",
            col_label="Subvertir",
            default_anchor="exposer au grand jour ce que les puissants étouffent et publier la vérité",
            default_anchor_neg="étouffer un scandale, imposer le silence ou dissimuler la vérité au public",
            default_short_label="dévoilement de la vérité",
            semantic_domain="secret révélation vérité dévoilement scandale",
        ),
    ),
)

# --------------------------------------------------------------------------- #
# Grille II — Domaine Social (1 choix obligatoire par ligne)
# --------------------------------------------------------------------------- #
SOCIAL_GRID: tuple[tuple[CoordinateSpec, ...], ...] = (
    (
        CoordinateSpec(
            coord_id="social_bastion",
            grid="social",
            row=0,
            col=0,
            row_label="Périmètre Fermé",
            col_label="Statut & Face",
            default_anchor="défendre son rang, tenir sa dignité et résister aux flatteries intéressées",
            default_anchor_neg="plier sous la flatterie, céder par complaisance ou sacrifier son rang",
            default_short_label="tenue du rang",
            semantic_domain="statut autorité honneur façade prestige",
        ),
        CoordinateSpec(
            coord_id="social_masque",
            grid="social",
            row=0,
            col=1,
            row_label="Périmètre Fermé",
            col_label="Influence & Jeu",
            default_anchor="garder un visage lisse, dissimuler ses intentions réelles et manœuvrer avec prudence",
            default_anchor_neg="exposer ses pensées à nu, éclater sans filtre ou défier frontalement un supérieur",
            default_short_label="prudence de façade",
            semantic_domain="masque dissimulation calcul prudence jeu social",
        ),
        CoordinateSpec(
            coord_id="social_retrait",
            grid="social",
            row=0,
            col=2,
            row_label="Périmètre Fermé",
            col_label="Affect & Cohérence",
            default_anchor="protéger sa paix intérieure en tenant les intrus et les pressions à distance",
            default_anchor_neg="laisser un inconnu forcer son intimité ou se mêler de ses affaires",
            default_short_label="distance protectrice",
            semantic_domain="retrait distance isolement quant-à-soi réserve",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="social_pacte",
            grid="social",
            row=1,
            col=0,
            row_label="Échange Symétrique",
            col_label="Statut & Face",
            default_anchor="honorer la parole donnée, les traités clairs et les engagements réciproques",
            default_anchor_neg="trahir un serment, rompre un traité ou passer un accord clandestin déloyal",
            default_short_label="loyauté envers le pacte",
            semantic_domain="pacte parole loyauté traité engagement",
        ),
        CoordinateSpec(
            coord_id="social_negociation",
            grid="social",
            row=1,
            col=1,
            row_label="Échange Symétrique",
            col_label="Influence & Jeu",
            default_anchor="peser chaque concession, marchander des garanties tangibles et obtenir un marché équilibré",
            default_anchor_neg="céder sans garantie ni contrepartie sous un ultimatum unilatéral",
            default_short_label="négociation sous garanties",
            semantic_domain="négociation compromis marché échange contrepartie",
        ),
        CoordinateSpec(
            coord_id="social_miroir",
            grid="social",
            row=1,
            col=2,
            row_label="Échange Symétrique",
            col_label="Affect & Cohérence",
            default_anchor="juger l'interlocuteur à sa sincérité, sa droiture et sa transparence",
            default_anchor_neg="tolérer la manipulation, l'hypocrisie ou les promesses trompeuses",
            default_short_label="exigence de sincérité",
            semantic_domain="miroir écoute sincérité justesse réciprocité",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="social_ascendant",
            grid="social",
            row=2,
            col=0,
            row_label="Ouverture & Emprise",
            col_label="Statut & Face",
            default_anchor="imposer le cadre protocolaire, garder l'initiative et ne pas se laisser dicter sa conduite",
            default_anchor_neg="se soumettre docilement aux exigences pressantes d'un solliciteur",
            default_short_label="maîtrise du cadre",
            semantic_domain="ascendant domination commandement direction emprise",
        ),
        CoordinateSpec(
            coord_id="social_obliquite",
            grid="social",
            row=2,
            col=1,
            row_label="Ouverture & Emprise",
            col_label="Influence & Jeu",
            default_anchor="orienter l'interlocuteur par détours, sous-entendus et prudence tactique",
            default_anchor_neg="répondre sans nuance ni marge de manœuvre sous une injonction brutale",
            default_short_label="manœuvre par détours",
            semantic_domain="obliquité détour insinuation orientation subtile",
        ),
        CoordinateSpec(
            coord_id="social_resonance",
            grid="social",
            row=2,
            col=2,
            row_label="Ouverture & Emprise",
            col_label="Affect & Cohérence",
            default_anchor="chercher un accord vivant, une confiance partagée et une entente loyale",
            default_anchor_neg="subir le cynisme, la menace froide ou la méfiance sans réciprocité",
            default_short_label="confiance partagée",
            semantic_domain="résonance empathie lien confiance partage",
        ),
    ),
)

# --------------------------------------------------------------------------- #
# Grille III — Domaine Éthique (1 choix global à haute hystérésis)
# --------------------------------------------------------------------------- #
ALIGNMENT_GRID: tuple[tuple[CoordinateSpec, ...], ...] = (
    (
        CoordinateSpec(
            coord_id="loyal_bon",
            grid="alignment",
            row=0,
            col=0,
            row_label="Loyal",
            col_label="Bon",
            default_anchor="servir la justice commune et la protection collective selon un code droit",
            default_anchor_neg="commettre une injustice, trahir son devoir ou nuire aux innocents",
            default_short_label="justice et devoir commun",
            semantic_domain="ordre devoir protection justice altruisme",
        ),
        CoordinateSpec(
            coord_id="loyal_neutre",
            grid="alignment",
            row=0,
            col=1,
            row_label="Loyal",
            col_label="Neutre",
            default_anchor="faire primer l'ordre, la loi et le règlement sur toute faveur personnelle",
            default_anchor_neg="enfreindre la loi par complaisance, corruption ou arrangement secret",
            default_short_label="primauté de la règle",
            semantic_domain="ordre loi discipline neutralité institution",
        ),
        CoordinateSpec(
            coord_id="loyal_mauvais",
            grid="alignment",
            row=0,
            col=2,
            row_label="Loyal",
            col_label="Mauvais",
            default_anchor="utiliser la hiérarchie, la loi et la sanction comme instruments de domination",
            default_anchor_neg="tolérer l'insubordination, la faiblesse ou la clémence sans contrôle",
            default_short_label="rigueur hiérarchique",
            semantic_domain="hiérarchie contrainte tyrannie sanction rigueur",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="neutre_bon",
            grid="alignment",
            row=1,
            col=0,
            row_label="Neutre",
            col_label="Bon",
            default_anchor="protéger les innocents et agir avec mesure humaine sans dogmatisme",
            default_anchor_neg="condamner un innocent, soutenir une purge injuste ou falsifier une accusation",
            default_short_label="protection des innocents",
            semantic_domain="bienveillance secours mesure pragmatisme humain",
        ),
        CoordinateSpec(
            coord_id="neutre_strict",
            grid="alignment",
            row=1,
            col=1,
            row_label="Neutre",
            col_label="Neutre",
            default_anchor="maintenir l'équilibre pragmatique, la prudence et éviter les emballements risqués",
            default_anchor_neg="prendre un risque aveugle sans garantie ou céder à l'empressement",
            default_short_label="équilibre pragmatique",
            semantic_domain="équilibre prudence pragmatisme distance mesure",
        ),
        CoordinateSpec(
            coord_id="neutre_mauvais",
            grid="alignment",
            row=1,
            col=2,
            row_label="Neutre",
            col_label="Mauvais",
            default_anchor="poursuivre son intérêt personnel sans scrupule ni loyauté superflue",
            default_anchor_neg="se sacrifier gratuitement pour autrui sans profit personnel",
            default_short_label="intérêt personnel froid",
            semantic_domain="intérêt opportunisme prédation égoïsme cynisme",
        ),
    ),
    (
        CoordinateSpec(
            coord_id="chaotique_bon",
            grid="alignment",
            row=2,
            col=0,
            row_label="Chaotique",
            col_label="Bon",
            default_anchor="défendre la liberté et secourir les opprimés même hors des règles",
            default_anchor_neg="se soumettre à une tyrannie injuste ou livrer des vulnérables",
            default_short_label="liberté et entraide",
            semantic_domain="liberté révolte entraide insoumission conscience",
        ),
        CoordinateSpec(
            coord_id="chaotique_neutre",
            grid="alignment",
            row=2,
            col=1,
            row_label="Chaotique",
            col_label="Neutre",
            default_anchor="préserver son autonomie imprévisible face à toute tutelle ou contrainte",
            default_anchor_neg="se laisser enchaîner par une tutelle rigide ou un serment imposé",
            default_short_label="autonomie libre",
            semantic_domain="autonomie rupture improvisation liberté indépendance",
        ),
        CoordinateSpec(
            coord_id="chaotique_mauvais",
            grid="alignment",
            row=2,
            col=2,
            row_label="Chaotique",
            col_label="Mauvais",
            default_anchor="imposer sa volonté par la peur, la force brute et le désordre",
            default_anchor_neg="se soumettre à une paix ordonnée ou à des lois contraignantes",
            default_short_label="domination par la peur",
            semantic_domain="violence chaos destruction cruauté domination",
        ),
    ),
)

GRIDS: dict[GridName, tuple[tuple[CoordinateSpec, ...], ...]] = {
    "narrative": NARRATIVE_GRID,
    "social": SOCIAL_GRID,
    "alignment": ALIGNMENT_GRID,
}

ALL_COORDINATES: dict[str, CoordinateSpec] = {
    spec.coord_id: spec
    for grid in GRIDS.values()
    for row in grid
    for spec in row
}

TECHNICAL_LEAK_TOKENS: frozenset[str] = frozenset(ALL_COORDINATES.keys()) | frozenset(
    {
        "theta_eff",
        "theta_base",
        "j_total",
        "j_global",
        "j_actif",
        "i_eff",
        "activesubspace",
        "binarygateoperator",
        "lambda_eff",
        "delta_theta",
        "delta_parallaxe",
        "lying_friction",
        "hot_dissonance",
        "world_tensor",
    }
)


def get_coordinate(coord_id: str) -> CoordinateSpec:
    try:
        return ALL_COORDINATES[coord_id]
    except KeyError as exc:
        raise ValueError(f"Unknown taxonomy coordinate: {coord_id!r}") from exc


def coords_in_row(grid: GridName, row: int) -> tuple[CoordinateSpec, ...]:
    if row not in (0, 1, 2):
        raise ValueError(f"Grid row must be 0, 1 or 2, got {row}")
    return GRIDS[grid][row]


def coords_in_grid(grid: GridName) -> tuple[CoordinateSpec, ...]:
    return tuple(spec for row in GRIDS[grid] for spec in row)


def same_row_alternatives(coord_id: str) -> tuple[CoordinateSpec, ...]:
    """Autres cases sur la même ligne (utilisé lors d'un renouvellement de planche, Étage 7)."""
    spec = get_coordinate(coord_id)
    return tuple(c for c in GRIDS[spec.grid][spec.row] if c.coord_id != coord_id)
