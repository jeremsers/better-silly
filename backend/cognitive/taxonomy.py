"""Référentiel canonique des 3 grilles topologiques 3×3 (27 coordonnées) — TAX-01.1.

Chaque entité (PNJ actif, PNJ dormant ou pôle macroscopique) est définie par exactement
7 coordonnées :
- 1 par ligne de NARRATIVE_GRID (3 axes),
- 1 par ligne de SOCIAL_GRID (3 axes),
- 1 dans ALIGNMENT_GRID (1 axe éthique à haute hystérésis).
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
            default_anchor="préserver le lieu et les biens contre toute dilapidation",
            semantic_domain="ressources conservation refuge patrimoine",
        ),
        CoordinateSpec(
            coord_id="matiere_levier",
            grid="narrative",
            row=0,
            col=1,
            row_label="Matière & Ressources",
            col_label="Exploiter",
            default_anchor="convertir les ressources en marge de manœuvre concrète",
            semantic_domain="ressources utilité échange valeur avantage matériel",
        ),
        CoordinateSpec(
            coord_id="matiere_rupture",
            grid="narrative",
            row=0,
            col=2,
            row_label="Matière & Ressources",
            col_label="Subvertir",
            default_anchor="briser les monopoles matériels et renverser l'ordre établi",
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
            default_anchor="tenir la coutume et les serments anciens comme repères fixes",
            semantic_domain="règle tradition loi serment héritage coutume",
        ),
        CoordinateSpec(
            coord_id="regle_preuve",
            grid="narrative",
            row=1,
            col=1,
            row_label="Règle & Causalité",
            col_label="Exploiter",
            default_anchor="exiger des faits vérifiables et recouper chaque contradiction",
            semantic_domain="règle preuve logique vérification enquête fait",
        ),
        CoordinateSpec(
            coord_id="regle_detournement",
            grid="narrative",
            row=1,
            col=2,
            row_label="Règle & Causalité",
            col_label="Subvertir",
            default_anchor="tordre la procédure et retourner les règles contre leurs gardiens",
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
            default_anchor="verrouiller ce qui ne doit pas circuler et taire les archives",
            semantic_domain="secret verrou silence archive dissimulation",
        ),
        CoordinateSpec(
            coord_id="secret_piste",
            grid="narrative",
            row=2,
            col=1,
            row_label="Secret & Inconnu",
            col_label="Exploiter",
            default_anchor="suivre les indices discrets et monnayer l'information rare",
            semantic_domain="secret piste indice renseignement observation",
        ),
        CoordinateSpec(
            coord_id="secret_revelation",
            grid="narrative",
            row=2,
            col=2,
            row_label="Secret & Inconnu",
            col_label="Subvertir",
            default_anchor="exposer au grand jour ce que les puissants étouffent",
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
            default_anchor="défendre son rang et tenir la façade sans jamais plier",
            semantic_domain="statut autorité honneur façade prestige",
        ),
        CoordinateSpec(
            coord_id="social_masque",
            grid="social",
            row=0,
            col=1,
            row_label="Périmètre Fermé",
            col_label="Influence & Jeu",
            default_anchor="garder un visage lisse tout en masquant ses intentions réelles",
            semantic_domain="masque dissimulation calcul prudence jeu social",
        ),
        CoordinateSpec(
            coord_id="social_retrait",
            grid="social",
            row=0,
            col=2,
            row_label="Périmètre Fermé",
            col_label="Affect & Cohérence",
            default_anchor="protéger sa paix intérieure en tenant les intrus à distance",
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
            default_anchor="honorer la parole donnée et les engagements réciproques",
            semantic_domain="pacte parole loyauté traité engagement",
        ),
        CoordinateSpec(
            coord_id="social_negociation",
            grid="social",
            row=1,
            col=1,
            row_label="Échange Symétrique",
            col_label="Influence & Jeu",
            default_anchor="peser chaque concession pour obtenir un accord avantageux",
            semantic_domain="négociation compromis marché échange contrepartie",
        ),
        CoordinateSpec(
            coord_id="social_miroir",
            grid="social",
            row=1,
            col=2,
            row_label="Échange Symétrique",
            col_label="Affect & Cohérence",
            default_anchor="juger l'autre à l'aune de sa sincérité et de sa justesse",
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
            default_anchor="imposer le cadre et prendre l'ascendant sur l'échange",
            semantic_domain="ascendant domination commandement direction emprise",
        ),
        CoordinateSpec(
            coord_id="social_obliquite",
            grid="social",
            row=2,
            col=1,
            row_label="Ouverture & Emprise",
            col_label="Influence & Jeu",
            default_anchor="orienter l'interlocuteur par détours et sous-entendus",
            semantic_domain="obliquité détour insinuation orientation subtile",
        ),
        CoordinateSpec(
            coord_id="social_resonance",
            grid="social",
            row=2,
            col=2,
            row_label="Ouverture & Emprise",
            col_label="Affect & Cohérence",
            default_anchor="chercher un accord vivant et une confiance partagée",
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
            default_anchor="servir la justice commune dans le respect d'un code droit",
            semantic_domain="ordre devoir protection justice altruisme",
        ),
        CoordinateSpec(
            coord_id="loyal_neutre",
            grid="alignment",
            row=0,
            col=1,
            row_label="Loyal",
            col_label="Neutre",
            default_anchor="faire primer l'ordre et la règle sur les préférences personnelles",
            semantic_domain="ordre loi discipline neutralité institution",
        ),
        CoordinateSpec(
            coord_id="loyal_mauvais",
            grid="alignment",
            row=0,
            col=2,
            row_label="Loyal",
            col_label="Mauvais",
            default_anchor="utiliser la hiérarchie et la loi comme instruments de domination",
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
            default_anchor="protéger les personnes concrètes sans s'enfermer dans un dogme",
            semantic_domain="bienveillance secours mesure pragmatisme humain",
        ),
        CoordinateSpec(
            coord_id="neutre_strict",
            grid="alignment",
            row=1,
            col=1,
            row_label="Neutre",
            col_label="Neutre",
            default_anchor="maintenir l'équilibre et éviter les emballements partisans",
            semantic_domain="équilibre prudence pragmatisme distance mesure",
        ),
        CoordinateSpec(
            coord_id="neutre_mauvais",
            grid="alignment",
            row=1,
            col=2,
            row_label="Neutre",
            col_label="Mauvais",
            default_anchor="poursuivre son propre intérêt sans scrupule ni loyauté superflue",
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
            default_anchor="défendre la liberté et secourir les opprimés hors des règles",
            semantic_domain="liberté révolte entraide insoumission conscience",
        ),
        CoordinateSpec(
            coord_id="chaotique_neutre",
            grid="alignment",
            row=2,
            col=1,
            row_label="Chaotique",
            col_label="Neutre",
            default_anchor="préserver son autonomie imprévisible face à toute tutelle",
            semantic_domain="autonomie rupture improvisation liberté indépendance",
        ),
        CoordinateSpec(
            coord_id="chaotique_mauvais",
            grid="alignment",
            row=2,
            col=2,
            row_label="Chaotique",
            col_label="Mauvais",
            default_anchor="imposer sa volonté par la peur et le désordre sans frein",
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
