"""Solveur déterministe à contraintes fermées (`ConstrainedEntitySolver`) — TAX-01.2.

Implémente strictement les 4 règles fermées dans l'ordre sur CPU (0 Mo VRAM) :
1. Pénalité de répétition séquentielle (anti-clonage par division par `repetition_penalty_alpha`).
2. Matrice d'incompatibilités et d'implications croisées.
3. Compensation écologique de niche (> 60 % en colonne Conserver -> boost Exploiter/Subvertir).
4. Échantillonnage des états continus : rôle écologique, w_k(0), rho_k(0), theta_base, lambda_0, I_0.
"""

from __future__ import annotations

import random
from collections.abc import Sequence

from packages.schemas.cognitive import (
    AxisState,
    EcologicalRole,
    EntityCognitiveState,
    SimulationHyperparams,
)
from packages.schemas.taxonomy import ALIGNMENT_GRID, NARRATIVE_GRID, SOCIAL_GRID, get_coordinate
from packages.cognitive_core.world_tensor import WorldProbabilityTensor

# Rôles écologiques et plages de densités / poids / focalisation
_ROLE_CONFIG: dict[EcologicalRole, dict[str, tuple[float, float]]] = {
    "pilier": {
        "weight": (0.68, 0.92),
        "density": (0.80, 0.95),
        "lambda": (0.25, 0.42),
        "threshold_bias": (0.08, 0.16),
    },
    "opportuniste": {
        "weight": (0.45, 0.78),
        "density": (0.45, 0.70),
        "lambda": (0.45, 0.65),
        "threshold_bias": (-0.04, 0.06),
    },
    "dissident": {
        "weight": (0.50, 0.85),
        "density": (0.30, 0.50),
        "lambda": (0.50, 0.72),
        "threshold_bias": (-0.08, 0.04),
    },
    "observateur": {
        "weight": (0.42, 0.75),
        "density": (0.55, 0.78),
        "lambda": (0.32, 0.50),
        "threshold_bias": (0.02, 0.12),
    },
}

_ROLES: tuple[EcologicalRole, ...] = ("pilier", "opportuniste", "dissident", "observateur")
_ROLE_WEIGHTS: tuple[float, ...] = (0.28, 0.32, 0.20, 0.20)


def _weighted_choice(rng: random.Random, weights: dict[str, float]) -> str:
    keys = list(weights.keys())
    vals = [max(0.0, float(weights[k])) for k in keys]
    total = sum(vals)
    if total <= 0.0:
        return keys[int(rng.random() * len(keys)) % len(keys)]
    threshold = rng.random() * total
    acc = 0.0
    for key, val in zip(keys, vals, strict=True):
        acc += val
        if threshold <= acc:
            return key
    return keys[-1]


def _apply_repetition_penalty(
    dist: dict[str, float], previous_coords: set[str], alpha: float
) -> dict[str, float]:
    out = dict(dist)
    for cid in previous_coords:
        if cid in out:
            out[cid] = out[cid] / alpha
    return out


def _apply_niche_compensation(
    dist: dict[str, float], conserve_share: float, boost: float
) -> dict[str, float]:
    if conserve_share <= 0.60:
        return dist
    out = dict(dist)
    for cid in list(out):
        spec = get_coordinate(cid)
        if spec.grid == "narrative" and spec.col in (1, 2):
            out[cid] *= boost
    return out


def check_incompatibilities(coord_ids: Sequence[str]) -> list[str]:
    """Vérifie qu'un ensemble de 7 coordonnées respecte la Règle 2 (0 violation attendue)."""
    chosen = set(coord_ids)
    violations: list[str] = []
    if "regle_tradition" in chosen and "social_bastion" in chosen:
        if any(cid.startswith("chaotique_") for cid in chosen):
            violations.append("regle_tradition+social_bastion forbids chaotique_*")
    if "secret_revelation" in chosen and "social_resonance" in chosen:
        if "loyal_mauvais" in chosen or "neutre_mauvais" in chosen:
            violations.append("secret_revelation+social_resonance forbids loyal_mauvais/neutre_mauvais")
    if "matiere_rupture" in chosen and "social_ascendant" in chosen:
        if "loyal_bon" in chosen:
            violations.append("matiere_rupture+social_ascendant forbids loyal_bon")
    return violations


class ConstrainedEntitySolver:
    """Générateur déterministe d'entités écologiquement cohérentes à 7 coordonnées."""

    def __init__(
        self,
        tensor: WorldProbabilityTensor,
        hyperparams: SimulationHyperparams | None = None,
    ):
        self.tensor = tensor
        self.hp = hyperparams or SimulationHyperparams()

    def sample_cohort(
        self,
        count: int,
        *,
        seed: int,
        zone: str | None = None,
        faction: str = "neutre",
        name_prefix: str = "PNJ",
        forced_roles: Sequence[EcologicalRole] | None = None,
    ) -> list[EntityCognitiveState]:
        """Génère une cohorte ordonnée de `count` PNJ de façon strictement déterministe."""
        rng = random.Random(seed)
        cohort: list[EntityCognitiveState] = []
        previous_coords: set[str] = set()
        conserve_axis_count = 0
        total_narrative_axes = 0

        for idx in range(count):
            conserve_share = (conserve_axis_count / total_narrative_axes) if total_narrative_axes > 0 else 0.0
            role = forced_roles[idx] if (forced_roles and idx < len(forced_roles)) else None
            entity = self._sample_single(
                rng=rng,
                entity_id=f"{name_prefix.lower()}_{idx + 1:03d}",
                name=f"{name_prefix} {idx + 1}",
                zone=zone,
                faction=faction,
                previous_coords=previous_coords,
                conserve_share=conserve_share,
                forced_role=role,
            )
            cohort.append(entity)
            previous_coords = set(entity.coord_ids())
            for axis in entity.axes:
                if axis.grid == "narrative":
                    total_narrative_axes += 1
                    if axis.col == 0:
                        conserve_axis_count += 1
        return cohort

    def sample_one(
        self,
        *,
        seed: int,
        entity_id: str = "npc_001",
        name: str = "PNJ 1",
        zone: str | None = None,
        faction: str = "neutre",
        previous_coords: set[str] | None = None,
        conserve_share: float = 0.0,
        forced_role: EcologicalRole | None = None,
    ) -> EntityCognitiveState:
        rng = random.Random(seed)
        return self._sample_single(
            rng=rng,
            entity_id=entity_id,
            name=name,
            zone=zone,
            faction=faction,
            previous_coords=previous_coords or set(),
            conserve_share=conserve_share,
            forced_role=forced_role,
        )

    def _sample_single(
        self,
        *,
        rng: random.Random,
        entity_id: str,
        name: str,
        zone: str | None,
        faction: str,
        previous_coords: set[str],
        conserve_share: float,
        forced_role: EcologicalRole | None,
    ) -> EntityCognitiveState:
        # 1. Tirage des 3 coordonnées Narratives (Règle 1 + Règle 3)
        narrative_ids: list[str] = []
        for row_idx in range(len(NARRATIVE_GRID)):
            dist = self.tensor.row_distribution("narrative", row_idx, zone=zone)
            dist = _apply_repetition_penalty(dist, previous_coords, self.hp.repetition_penalty_alpha)
            dist = _apply_niche_compensation(dist, conserve_share, self.hp.niche_compensation_boost)
            narrative_ids.append(_weighted_choice(rng, dist))

        # 2. Tirage des 3 coordonnées Sociales (Règle 1 + Règle 2 partielle)
        social_ids: list[str] = []
        for row_idx in range(len(SOCIAL_GRID)):
            dist = self.tensor.row_distribution("social", row_idx, zone=zone)
            dist = _apply_repetition_penalty(dist, previous_coords, self.hp.repetition_penalty_alpha)
            # Règle 2.4 : social_retrait + secret_verrou -> réduction de 80 % sur social_ascendant
            if row_idx == 2 and "social_retrait" in social_ids and "secret_verrou" in narrative_ids:
                if "social_ascendant" in dist:
                    dist["social_ascendant"] *= 0.20
            social_ids.append(_weighted_choice(rng, dist))

        # 3. Tirage de la 7e coordonnée (Alignement) avec matrice d'incompatibilités (Règle 2)
        align_dist = self.tensor.row_distribution("alignment", 0, zone=zone)
        align_dist = _apply_repetition_penalty(align_dist, previous_coords, self.hp.repetition_penalty_alpha)

        chosen_so_far = set(narrative_ids) | set(social_ids)
        if "regle_tradition" in chosen_so_far and "social_bastion" in chosen_so_far:
            for spec in ALIGNMENT_GRID[2]:  # chaotique_*
                align_dist[spec.coord_id] = 0.0
        if "secret_revelation" in chosen_so_far and "social_resonance" in chosen_so_far:
            align_dist["loyal_mauvais"] = 0.0
            align_dist["neutre_mauvais"] = 0.0
        if "matiere_rupture" in chosen_so_far and "social_ascendant" in chosen_so_far:
            align_dist["loyal_bon"] = 0.0

        alignment_id = _weighted_choice(rng, align_dist)

        # 4. Règle 4 : rôle écologique et états continus
        role: EcologicalRole = forced_role or rng.choices(_ROLES, weights=_ROLE_WEIGHTS, k=1)[0]
        rc = _ROLE_CONFIG[role]
        density_floor = 0.75 if ("social_retrait" in chosen_so_far and "secret_verrou" in chosen_so_far) else 0.0

        axes: list[AxisState] = []
        for cid in (*narrative_ids, *social_ids):
            w = round(rng.uniform(*rc["weight"]), 4)
            d_low = max(rc["density"][0], density_floor)
            d_high = max(rc["density"][1], density_floor)
            d = round(rng.uniform(d_low, d_high), 4)
            axes.append(AxisState.from_coord(cid, weight=w, density=d, baseline_weight=w))

        # 7e axe : alignement à haute hystérésis rho_7 dans [0.85, 0.95]
        align_w = round(rng.uniform(0.55, 0.85), 4)
        rho_center = max(0.85, min(0.95, self.hp.alignment_hysteresis_rho))
        rho_align = round(max(0.85, min(0.95, rng.uniform(rho_center - 0.03, rho_center + 0.03))), 4)
        axes.append(AxisState.from_coord(alignment_id, weight=align_w, density=rho_align, baseline_weight=align_w))

        mean_rho = sum(a.density for a in axes) / len(axes)
        # Seuil de base theta_base(grille, mean_rho) calibré par theta_base_scale
        grid_skepticism = 0.0
        if "regle_preuve" in chosen_so_far:
            grid_skepticism += 0.06
        if "social_bastion" in chosen_so_far:
            grid_skepticism += 0.05
        if "secret_verrou" in chosen_so_far:
            grid_skepticism += 0.04
        if "social_resonance" in chosen_so_far:
            grid_skepticism -= 0.04
        role_bias = rng.uniform(*rc["threshold_bias"])
        theta_base = round(
            max(-0.50, min(0.75, self.hp.theta_base_scale * mean_rho + grid_skepticism + role_bias)),
            4,
        )

        # Focalisation naturelle lambda_0 centrée autour de working_memory_lambda et du rôle
        role_lambda = rng.uniform(*rc["lambda"])
        base_lambda = round(
            max(0.05, min(0.85, 0.5 * self.hp.working_memory_lambda + 0.5 * role_lambda)),
            4,
        )

        # Capacité cognitive structurelle I_0 : STRICTEMENT indépendante des cases de la grille,
        # modulée uniquement par le profil d'éducation/formation de la faction.
        edu = self.tensor.faction_education(faction)
        i_0 = round(
            max(edu.min_val, min(edu.max_val, rng.gauss(edu.mean, edu.std))),
            4,
        )

        return EntityCognitiveState(
            entity_id=entity_id,
            name=name,
            axes=axes,
            base_intelligence=i_0,
            base_threshold=theta_base,
            base_lambda=base_lambda,
            ecological_role=role,
            faction=faction,
        )
