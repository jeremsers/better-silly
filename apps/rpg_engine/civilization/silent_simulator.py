"""CIV-01.2 — Passe 2 : Peuplement (24–32 PNJ) & Simulation Silencieuse Multi-Générationnelle CPU.

Contraintes architecturales :
- 100 % CPU, 0 Mo VRAM supplémentaire, 0 appel LLM, cible < 50 ms pour 32 PNJ × 4 générations × 5 cycles.
- Déterminisme strict bit-à-bit (SHA-256) via instances isolées `random.Random(seed)`.
- Immuabilité DAG (`P53`) : chaque cycle/génération crée de nouveaux objets sans muter les instantanés passés.
- Réutilise `ConstrainedEntitySolver` et les opérateurs mathématiques CPU de `TAX-01` (bruit perceptif,
  intelligence située I_eff, sous-espace actif K, intégrale duale J_global/J_actif/J_total,
  porte binaire universelle, plasticité pondérée `weight_lr` et hystérésis éthique `alignment_lr`).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import time
from collections import Counter
from typing import Any

import numpy as np

from apps.rpg_engine.civilization.models import (
    EpistemicBifurcation,
    EventKind,
    GenerationSnapshot,
    LineageRecord,
    MacroGenesisResult,
    PoleId,
    SilentSimulationResult,
    TerritoryCell,
)
from packages.schemas.cognitive import (
    AxisState,
    CutDomain,
    EntityCognitiveState,
    SimulationHyperparams,
)
from packages.cognitive_core.pipeline_stages_1_3 import (
    compute_situated_intelligence,
    extract_active_subspace,
    inject_perceptual_noise,
)
from packages.cognitive_core.pipeline_stages_4_7 import (
    apply_post_turn_update,
    compute_dual_integral,
    evaluate_binary_gate,
)
from packages.cognitive_core.solver import ConstrainedEntitySolver
from packages.schemas.taxonomy import ALIGNMENT_GRID, NARRATIVE_GRID, SOCIAL_GRID, get_coordinate
from packages.cognitive_core.world_tensor import WorldProbabilityTensor

_FIRST_NAMES = (
    "Vane", "Sora", "Maren", "Corvus", "Daran", "Bris", "Kael", "Lyra",
    "Orin", "Talia", "Bram", "Isolde", "Torin", "Nera", "Sable", "Elowen",
    "Garrick", "Vesper", "Cyrus", "Aurelia", "Ronan", "Seraph", "Milo", "Ysolde",
    "Alden", "Fiora", "Kestrel", "Theron", "Vela", "Cassian", "Rowan", "Maela",
)
_SURNAMES = (
    "Valmont", "Korr", "Brumeval", "Sceaufer", "Dorn", "Lestrange",
    "Virel", "Cendrel", "Morvaine", "Tarn", "Solvane", "Grisroc",
)

_EVENT_KINDS: tuple[tuple[EventKind, CutDomain, float], ...] = (
    ("trade", "pragmatic", 0.25),
    ("dispute", "epistemic", 0.45),
    ("purge", "moral", 0.82),
    ("alliance", "relational", 0.35),
    ("schism", "moral", 0.86),
)

# Libellés français canoniques pour chroniques, cicatrices et récits de pôles (zéro mot-clé anglais brut)
EVENT_KIND_LABELS_FR: dict[EventKind, tuple[str, str, str]] = {
    "trade": ("accord commercial", "un accord commercial", "d'accord commercial"),
    "dispute": ("querelle", "une querelle", "de querelle"),
    "purge": ("purge", "une purge", "de purge"),
    "alliance": ("alliance", "une alliance", "d'alliance"),
    "schism": ("schisme", "un schisme", "de schisme"),
}

# Signatures de projection par (event_kind, grille, colonne) pour simuler l'impact sur les 7 axes en CPU pur
_EVENT_COL_BIAS: dict[EventKind, dict[str, tuple[float, float, float]]] = {
    "trade": {
        "narrative": (-0.25, +0.78, +0.20),
        "social": (-0.20, +0.72, +0.18),
        "alignment": (+0.10, +0.45, -0.15),
    },
    "dispute": {
        "narrative": (-0.65, +0.25, +0.48),
        "social": (-0.52, +0.20, +0.40),
        "alignment": (-0.42, +0.05, +0.35),
    },
    "purge": {
        "narrative": (-0.82, -0.30, -0.76),
        "social": (-0.45, +0.22, -0.78),
        "alignment": (-0.78, -0.25, -0.68),
    },
    "alliance": {
        "narrative": (+0.45, +0.58, -0.20),
        "social": (+0.38, +0.68, +0.52),
        "alignment": (+0.52, +0.35, -0.35),
    },
    "schism": {
        "narrative": (-0.75, -0.20, +0.78),
        "social": (-0.68, -0.15, +0.62),
        "alignment": (-0.74, -0.18, +0.66),
    },
}


def _normalized_entropy(counts: Counter[str], max_bins: int) -> float:
    total = sum(counts.values())
    if total <= 0 or max_bins <= 1:
        return 0.0
    h = 0.0
    for c in counts.values():
        if c > 0:
            p = c / total
            h -= p * math.log(p)
    return round(min(1.0, max(0.0, h / math.log(max_bins))), 6)


def _consecutive_duplicate_rate(entities: list[EntityCognitiveState]) -> float:
    if len(entities) < 2:
        return 0.0
    overlaps: list[float] = []
    for a, b in zip(entities, entities[1:]):
        sa = set(a.coord_ids())
        sb = set(b.coord_ids())
        overlaps.append(len(sa & sb) / 7.0)
    return round(sum(overlaps) / len(overlaps), 6)


def _merge_tensor_with_zone(pole_tensor: WorldProbabilityTensor, terr: TerritoryCell) -> WorldProbabilityTensor:
    dp = terr.delta_p_zone

    def _blend_grid(base_rows: dict[int, dict[str, float]], grid_def: tuple, key: str) -> dict[int, dict[str, float]]:
        mod = dp.get(key)
        if not mod or len(mod) != 3:
            return {r: dict(v) for r, v in base_rows.items()}
        out: dict[int, dict[str, float]] = {}
        for r, row_map in base_rows.items():
            mixed: dict[str, float] = {}
            for col in range(3):
                cid = grid_def[r][col].coord_id
                mixed[cid] = 0.65 * float(row_map.get(cid, 1.0 / 3.0)) + 0.35 * float(mod[col])
            s = sum(mixed.values()) or 1.0
            out[r] = {k: round(v / s, 4) for k, v in mixed.items()}
        return out

    aln_mod = dp.get("alignment")
    if aln_mod and len(aln_mod) == 3:
        aln_out: dict[str, float] = {}
        for r in range(3):
            for c in range(3):
                cid = ALIGNMENT_GRID[r][c].coord_id
                aln_out[cid] = 0.70 * float(pole_tensor.alignment.get(cid, 1.0 / 9.0)) + 0.30 * (float(aln_mod[c]) / 3.0)
        s = sum(aln_out.values()) or 1.0
        aln_final = {k: round(v / s, 4) for k, v in aln_out.items()}
    else:
        aln_final = dict(pole_tensor.alignment)

    return WorldProbabilityTensor(
        world_name=f"{pole_tensor.world_name} — {terr.name}",
        narrative=_blend_grid(pole_tensor.narrative, NARRATIVE_GRID, "narrative"),
        social=_blend_grid(pole_tensor.social, SOCIAL_GRID, "social"),
        alignment=aln_final,
        faction_profiles=dict(pole_tensor.faction_profiles),
    )


def _event_projections_for_entity(
    entity: EntityCognitiveState,
    entity_pole: PoleId,
    event_pole_origin: PoleId,
    event_kind: EventKind,
    tension: float,
    rng: random.Random,
) -> dict[str, float]:
    """Projection signée rapide sur les 7 axes d'un agent pour un événement civilisationnel."""
    # Un événement issu du pôle adverse inverse partiellement la polarité perçue -> source de bifurcation épistémique !
    pole_sign = 1.0 if entity_pole == event_pole_origin else -1.0
    col_bias = _EVENT_COL_BIAS[event_kind]
    projs: dict[str, float] = {}
    for axis in entity.axes:
        base_v = col_bias[axis.grid][axis.col]
        # Combine l'orientation structurelle de l'axe avec l'affiliation de pôle et la tension locale
        signed = base_v * (0.55 + 0.45 * pole_sign) + (0.18 * tension * pole_sign)
        jitter = rng.uniform(-0.14, 0.14)
        projs[axis.coord_id] = float(np.clip(signed + jitter, -1.0, 1.0))
    return projs


def _maybe_shift_alignment(
    entity: EntityCognitiveState,
    hp: SimulationHyperparams,
    event_intensity: float,
    delta_theta: float,
    rng: random.Random,
) -> tuple[EntityCognitiveState, bool]:
    """Dérive lente d'alignement sous choc majeur, freinée par `alignment_hysteresis_rho` et `alignment_lr`."""
    align_axis = entity.alignment_axis()
    # Probabilité faible et réaliste : exige choc majeur + forte friction/dissonance + faible inertie résiduelle
    if event_intensity < 0.75:
        return entity, False
    # Pression éthique cumulée modulée par alignment_lr et inversement par la densité rho_7
    inertia = max(0.05, 1.0 - align_axis.density)
    flip_prob = hp.alignment_lr * inertia * (1.2 + abs(delta_theta) + entity.dissonance_load * 0.5) * 4.5
    if rng.random() >= min(0.35, flip_prob):
        return entity, False

    # Déplacement d'une seule case adjacente sur la grille 3×3 d'alignement (pas de téléportation chaotique)
    row, col = align_axis.row, align_axis.col
    neighbors: list[tuple[int, int]] = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = row + dr, col + dc
        if 0 <= nr <= 2 and 0 <= nc <= 2:
            neighbors.append((nr, nc))
    nr, nc = rng.choice(neighbors)
    new_spec = ALIGNMENT_GRID[nr][nc]
    new_axes: list[AxisState] = []
    for ax in entity.axes:
        if ax.grid == "alignment":
            new_axes.append(
                AxisState(
                    coord_id=new_spec.coord_id,
                    grid="alignment",
                    row=new_spec.row,
                    col=new_spec.col,
                    anchor_phrase=new_spec.default_anchor,
                    anchor_neg=new_spec.default_anchor_neg,
                    short_label=new_spec.default_short_label,
                    weight=ax.weight,
                    density=round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 6),
                    satiety=ax.satiety,
                    baseline_weight=ax.baseline_weight,
                )
            )
        else:
            new_axes.append(ax)
    return entity.model_copy(update={"axes": new_axes}), True


def _make_heir(
    parent: EntityCognitiveState,
    heir_id: str,
    heir_name: str,
    solver: ConstrainedEntitySolver,
    hp: SimulationHyperparams,
    previous_coords: list[str],
    conserve_share: float,
    seed: int,
) -> EntityCognitiveState:
    """Succession générationnelle : hérite `inheritance_ratio` des poids, I_0 et cicatrices de lignée."""
    rng = random.Random(seed)
    fresh = solver.sample_one(
        seed=seed,
        entity_id=heir_id,
        name=heir_name,
        faction=parent.faction,
        previous_coords=set(previous_coords),
        conserve_share=conserve_share,
    ).model_copy(update={"lineage": parent.lineage})
    ratio = hp.inheritance_ratio
    parent_by_slot = {(a.grid, 0 if a.grid == "alignment" else a.row): a for a in parent.axes}
    blended_axes: list[AxisState] = []
    for ax in fresh.axes:
        slot_key = (ax.grid, 0 if ax.grid == "alignment" else ax.row)
        p_ax = parent_by_slot.get(slot_key)
        if p_ax is not None:
            w = float(np.clip(ratio * p_ax.weight + (1.0 - ratio) * ax.weight, 0.08, 0.98))
            if ax.grid == "alignment":
                rho = round(max(0.85, min(0.95, hp.alignment_hysteresis_rho)), 6)
            else:
                rho = float(np.clip(ratio * p_ax.density + (1.0 - ratio) * ax.density, 0.15, 0.95))
            # Avec probabilité `ratio`, l'héritier conserve la même coordonnée sur cette ligne
            if rng.random() < ratio * 0.75:
                spec = get_coordinate(p_ax.coord_id)
                blended_axes.append(
                    AxisState(
                        coord_id=spec.coord_id,
                        grid=spec.grid,
                        row=spec.row,
                        col=spec.col,
                        anchor_phrase=p_ax.anchor_phrase,
                        anchor_neg=p_ax.anchor_neg,
                        short_label=p_ax.short_label,
                        weight=round(w, 6),
                        density=round(rho, 6),
                        satiety=0.0,
                        baseline_weight=round(w, 6),
                    )
                )
            else:
                blended_axes.append(ax.model_copy(update={"weight": round(w, 6), "density": round(rho, 6), "baseline_weight": round(w, 6)}))
        else:
            blended_axes.append(ax)

    # Héritage du niveau de formation I_0 avec léger bruit inter-générationnel
    heir_i0 = float(np.clip(ratio * parent.base_intelligence + (1.0 - ratio) * fresh.base_intelligence + rng.gauss(0.0, 0.03), 0.12, 0.95))
    inherited_scars = list(parent.historical_scars[-2:])

    # Vérifie l'alignement strict des 7 axes et les incompatibilités : repli sur `fresh` uniquement en cas d'incompatibilité
    from packages.cognitive_core.solver import check_incompatibilities
    if check_incompatibilities([a.coord_id for a in blended_axes]):
        blended_axes = [
            ax.model_copy(
                update={
                    "weight": round(
                        float(
                            np.clip(
                                ratio * parent_by_slot[(ax.grid, 0 if ax.grid == "alignment" else ax.row)].weight
                                + (1.0 - ratio) * ax.weight,
                                0.08,
                                0.98,
                            )
                        ),
                        6,
                    ),
                    "baseline_weight": round(
                        float(
                            np.clip(
                                ratio * parent_by_slot[(ax.grid, 0 if ax.grid == "alignment" else ax.row)].weight
                                + (1.0 - ratio) * ax.weight,
                                0.08,
                                0.98,
                            )
                        ),
                        6,
                    ),
                }
            )
            for ax in fresh.axes
        ]

    return EntityCognitiveState(
        entity_id=heir_id,
        name=heir_name,
        axes=blended_axes,
        base_intelligence=round(heir_i0, 4),
        base_threshold=fresh.base_threshold,
        base_lambda=fresh.base_lambda,
        ecological_role=fresh.ecological_role,
        faction=parent.faction,
        lineage=parent.lineage,
        historical_scars=inherited_scars,
        is_materialized=False,
    )


def _snapshot_generation(
    gen: int,
    entities: list[EntityCognitiveState],
    initial_weights: dict[str, list[float]],
    alignment_flips: int,
    bifurcations: int,
    milestones: int,
) -> GenerationSnapshot:
    nar_counts = Counter(a.coord_id for e in entities for a in e.axes if a.grid == "narrative")
    soc_counts = Counter(a.coord_id for e in entities for a in e.axes if a.grid == "social")
    aln_counts = Counter(a.coord_id for e in entities for a in e.axes if a.grid == "alignment")
    role_counts = Counter(e.ecological_role for e in entities)

    all_w = [a.weight for e in entities for a in e.axes]
    w_var = float(np.var(np.asarray(all_w, dtype=np.float64))) if all_w else 0.0

    drifts: list[float] = []
    for e in entities:
        w0 = initial_weights.get(e.lineage)
        if w0 is not None and len(w0) == len(e.axes):
            drifts.append(sum(abs(ax.weight - w0[i]) for i, ax in enumerate(e.axes)) / len(e.axes))
    mean_drift = sum(drifts) / len(drifts) if drifts else 0.0

    return GenerationSnapshot(
        generation=gen,
        population_size=len(entities),
        grid_entropy_narrative=_normalized_entropy(nar_counts, 9),
        grid_entropy_social=_normalized_entropy(soc_counts, 9),
        grid_entropy_alignment=_normalized_entropy(aln_counts, 9),
        mean_weight_variance=round(w_var, 6),
        mean_weight_drift=round(mean_drift, 6),
        alignment_flips_in_gen=alignment_flips,
        bifurcations_in_gen=bifurcations,
        milestones_in_gen=milestones,
        duplicate_consecutive_rate=_consecutive_duplicate_rate(entities),
        role_counts=dict(sorted(role_counts.items())),
        entity_ids=[e.entity_id for e in entities],
    )


class SilentCivilizationSimulator:
    """Passe 2 (`CIV-01.2`) : simulation silencieuse multi-générationnelle 100 % CPU (< 50 ms)."""

    def simulate(
        self,
        macro: MacroGenesisResult,
        *,
        hp: SimulationHyperparams | None = None,
        population_size: int = 28,
        seed: int | None = None,
    ) -> SilentSimulationResult:
        t0 = time.perf_counter()
        hp_obj = hp or SimulationHyperparams()
        sim_seed = macro.seed if seed is None else seed
        rng = random.Random(sim_seed * 7919 + 17)
        pop_n = max(24, min(32, int(population_size)))

        # Construit un solveur par pôle enrichi des profils d'éducation de chaque faction
        edu_map = {f.faction_id: f.education_profile for f in macro.factions}
        pole_a = macro.pole_by_id("pole_a")
        pole_b = macro.pole_by_id("pole_b")
        faction_pole: dict[str, PoleId] = {f.faction_id: f.pole_id for f in macro.factions}

        # 1. Peuplement initial (24–32 PNJ répartis sur les factions et la grille 4×4)
        entities: list[EntityCognitiveState] = []
        entity_territories: dict[str, str] = {}
        lineages: dict[str, LineageRecord] = {}
        initial_weights_by_lineage: dict[str, list[float]] = {}
        previous_coords: list[str] | None = None

        territories = [t.model_copy(deep=True) for t in macro.territories]

        conserve_count = 0
        total_nar = 0
        for idx in range(pop_n):
            terr = territories[idx % len(territories)]
            fac_id = terr.controlling_faction_id
            pid = faction_pole[fac_id]
            pole_tensor = (pole_a.tensor if pid == "pole_a" else pole_b.tensor).model_copy(
                update={"faction_profiles": edu_map}
            )
            zone_tensor = _merge_tensor_with_zone(pole_tensor, terr)
            solver = ConstrainedEntitySolver(zone_tensor, hp_obj)

            surname = _SURNAMES[(idx + sim_seed) % len(_SURNAMES)]
            first = _FIRST_NAMES[(idx * 3 + sim_seed) % len(_FIRST_NAMES)]
            lineage_id = f"lin_{idx + 1:02d}_{surname.lower()}"
            eid = f"civ_g0_{idx + 1:02d}_{first.lower()}"
            conserve_share = (conserve_count / total_nar) if total_nar > 0 else 0.0
            ent = solver.sample_one(
                seed=sim_seed * 131 + idx * 17,
                entity_id=eid,
                name=f"{first} {surname}",
                faction=fac_id,
                previous_coords=set(previous_coords or ()),
                conserve_share=conserve_share,
            ).model_copy(update={"lineage": lineage_id})
            for ax in ent.axes:
                if ax.grid == "narrative":
                    total_nar += 1
                    if ax.col == 0:
                        conserve_count += 1
            entities.append(ent)
            entity_territories[eid] = terr.territory_id
            previous_coords = ent.coord_ids()
            initial_weights_by_lineage[lineage_id] = [a.weight for a in ent.axes]
            lineages[lineage_id] = LineageRecord(
                lineage_id=lineage_id,
                surname=surname,
                faction_id=fac_id,
                pole_id=pid,
                founder_entity_id=eid,
                member_ids=[eid],
                generations_spanned=1,
            )

        snapshots: list[GenerationSnapshot] = [
            _snapshot_generation(0, entities, initial_weights_by_lineage, 0, 0, 0)
        ]
        all_events: list[EpistemicBifurcation] = []
        total_alignment_flips = 0
        total_bifurcations = 0
        total_milestones = 0
        heir_counter = 0

        # 2. Boucle multi-générationnelle (num_generations × cycles_per_gen)
        for gen in range(1, hp_obj.num_generations + 1):
            gen_align_flips = 0
            gen_bifurcations = 0
            gen_milestones = 0

            for cyc in range(1, hp_obj.cycles_per_gen + 1):
                # Sélectionne un territoire sous tension (biaisé vers la Marche Frontière)
                weights_t = [0.25 + t.tension + (0.35 if t.zone_band == "borderland" else 0.0) for t in territories]
                t_idx = rng.choices(range(len(territories)), weights=weights_t, k=1)[0]
                terr = territories[t_idx]

                ev_kind, domain, base_intensity = _EVENT_KINDS[(gen * 7 + cyc * 3 + rng.randint(0, 4)) % len(_EVENT_KINDS)]
                event_intensity = float(np.clip(base_intensity + 0.15 * terr.tension, 0.15, 0.98))
                event_pole_origin: PoleId = terr.controlling_pole
                stake_cost = round(float(np.clip(0.20 + 0.60 * terr.tension, 0.10, 0.90)), 4)

                # Sélectionne les participants locaux + voisins sur la grille 4×4 (6 à 10 agents des 2 pôles)
                pole_a_ents = [i for i, e in enumerate(entities) if faction_pole[e.faction] == "pole_a"]
                pole_b_ents = [i for i, e in enumerate(entities) if faction_pole[e.faction] == "pole_b"]
                sample_a = rng.sample(pole_a_ents, k=min(4, len(pole_a_ents)))
                sample_b = rng.sample(pole_b_ents, k=min(4, len(pole_b_ents)))
                participants = sample_a + sample_b

                pole_a_js: list[float] = []
                pole_b_js: list[float] = []
                weight_deltas: list[float] = []
                affected_ids: list[str] = []
                affected_factions: set[str] = set()

                for p_i in participants:
                    ent = entities[p_i]
                    e_pole = faction_pole[ent.faction]
                    raw_p = _event_projections_for_entity(ent, e_pole, event_pole_origin, ev_kind, terr.tension, rng)

                    regime = compute_situated_intelligence(ent, raw_p, hp_obj, stake_cost=stake_cost)
                    turn_seed = sim_seed * 1009 + gen * 211 + cyc * 47 + p_i
                    perceived, deltas = inject_perceptual_noise(ent, raw_p, regime.noise_sigma, seed=turn_seed)
                    activations, _bs, subspace = extract_active_subspace(ent, raw_p, perceived, deltas, regime)
                    dual = compute_dual_integral(ent, perceived, subspace, hp_obj, domain=domain, stake_cost=stake_cost)
                    social_pressure = 0.72 if ev_kind in ("purge", "schism") else 0.20
                    gate, _hot = evaluate_binary_gate(
                        ent, dual, hp_obj, stake_cost=stake_cost, social_pressure=social_pressure
                    )
                    next_ent, _planks = apply_post_turn_update(
                        ent,
                        perceived,
                        activations,
                        subspace,
                        dual,
                        gate,
                        hp_obj,
                        target_id=terr.name,
                        event_intensity=event_intensity,
                    )
                    # Mesure le delta cumulatif de poids (révèle directement weight_lr sur horizon long)
                    w_delta = sum(abs(next_ent.axes[k].weight - ent.axes[k].weight) for k in range(7))
                    weight_deltas.append(w_delta)

                    # Dérive lente d'alignement sous choc majeur
                    next_ent, flipped_align = _maybe_shift_alignment(
                        next_ent, hp_obj, event_intensity, gate.delta_theta, rng
                    )
                    if flipped_align:
                        gen_align_flips += 1
                        total_alignment_flips += 1

                    entities[p_i] = next_ent
                    affected_ids.append(next_ent.entity_id)
                    affected_factions.add(next_ent.faction)
                    if e_pole == "pole_a":
                        pole_a_js.append(dual.j_total)
                    else:
                        pole_b_js.append(dual.j_total)

                mean_a = sum(pole_a_js) / len(pole_a_js) if pole_a_js else 0.0
                mean_b = sum(pole_b_js) / len(pole_b_js) if pole_b_js else 0.0
                div_gap = abs(mean_a - mean_b)
                is_bif = div_gap >= 0.25 or (mean_a * mean_b < 0.0 and div_gap >= 0.15)
                if is_bif:
                    gen_bifurcations += 1
                    total_bifurcations += 1

                # Magnitude événementielle combinant divergence épistémique, choc et drift de poids
                mean_w_delta = sum(weight_deltas) / len(weight_deltas) if weight_deltas else 0.0
                delta_mag = round(float(np.clip(0.45 * div_gap + 0.35 * event_intensity + 1.8 * mean_w_delta, 0.0, 1.5)), 4)
                is_milestone = delta_mag >= hp_obj.milestone_delta_threshold
                if is_milestone:
                    gen_milestones += 1
                    total_milestones += 1

                # Mise à jour immuable du territoire (tension / prospérité / bascule éventuelle de contrôle)
                new_tension = float(
                    np.clip(
                        terr.tension + (0.10 if ev_kind in ("purge", "schism", "dispute") else -0.06),
                        0.08,
                        0.98,
                    )
                )
                new_prosp = float(
                    np.clip(
                        terr.prosperity + (0.08 if ev_kind in ("trade", "alliance") else -0.07),
                        0.08,
                        0.96,
                    )
                )
                new_pole = terr.controlling_pole
                if is_milestone and ev_kind in ("purge", "schism") and terr.zone_band == "borderland" and abs(mean_b) > abs(mean_a):
                    new_pole = "pole_b" if terr.controlling_pole == "pole_a" else "pole_a"
                territories[t_idx] = terr.model_copy(
                    update={"tension": round(new_tension, 4), "prosperity": round(new_prosp, 4), "controlling_pole": new_pole}
                )

                # Cicatrices historiques sur les participants lors des jalons majeurs (libellé français)
                fr_noun, fr_indef, fr_de = EVENT_KIND_LABELS_FR[ev_kind]
                scar_label = f"G{gen}C{cyc} ({fr_noun} à {terr.name})"
                if is_milestone:
                    for p_i in participants:
                        ent = entities[p_i]
                        scars = (list(ent.historical_scars) + [scar_label])[-4:]
                        entities[p_i] = ent.model_copy(update={"historical_scars": scars})
                        lin = lineages[ent.lineage]
                        if scar_label not in lin.notable_scars:
                            lin.notable_scars.append(scar_label)

                def _cap(s: str) -> str:
                    s_clean = s.strip()
                    return (s_clean[0].upper() + s_clean[1:]) if s_clean else s_clean

                ev = EpistemicBifurcation(
                    event_id=f"ev_g{gen}_c{cyc}_{ev_kind}",
                    generation=gen,
                    cycle=cyc,
                    territory_id=terr.territory_id,
                    territory_name=terr.name,
                    event_kind=ev_kind,
                    objective_summary=f"Épisode {fr_de} à {terr.name} (Génération {gen}, Cycle {cyc}).",
                    pole_a_mean_j=round(mean_a, 4),
                    pole_b_mean_j=round(mean_b, 4),
                    divergence_gap=round(div_gap, 4),
                    is_bifurcation=is_bif,
                    pole_a_narrative=f"{_cap(pole_a.name)} lit {fr_indef} à {terr.name} comme {'une nécessité légitime' if mean_a >= 0 else 'une menace subversive'}.",
                    pole_b_narrative=f"{_cap(pole_b.name)} lit {fr_indef} à {terr.name} comme {'une avancée juste' if mean_b >= 0 else 'une oppression intolérable'}.",
                    affected_factions=sorted(affected_factions),
                    affected_entity_ids=affected_ids,
                    delta_magnitude=delta_mag,
                    is_milestone=is_milestone,
                )
                all_events.append(ev)

            # 3. Succession générationnelle (~25 % de renouvellement par génération, héritant `inheritance_ratio`)
            if gen < hp_obj.num_generations:
                n_replace = max(4, pop_n // 4)
                # Priorise le remplacement des agents les plus usés (dissonance + friction + index déterministe)
                ranked = sorted(
                    range(len(entities)),
                    key=lambda i: (-(entities[i].lying_friction + entities[i].dissonance_load), (i * 17 + gen) % pop_n),
                )
                for idx_rep in ranked[:n_replace]:
                    parent = entities[idx_rep]
                    heir_counter += 1
                    pid = faction_pole[parent.faction]
                    t_id = entity_territories[parent.entity_id]
                    terr = next(t for t in territories if t.territory_id == t_id)
                    pole_tensor = (pole_a.tensor if pid == "pole_a" else pole_b.tensor).model_copy(
                        update={"faction_profiles": edu_map}
                    )
                    solver = ConstrainedEntitySolver(_merge_tensor_with_zone(pole_tensor, terr), hp_obj)
                    lin = lineages[parent.lineage]
                    first = _FIRST_NAMES[(heir_counter * 5 + sim_seed + gen) % len(_FIRST_NAMES)]
                    heir_id = f"civ_g{gen}_{heir_counter:03d}_{first.lower()}"
                    prev_coords = entities[(idx_rep - 1) % len(entities)].coord_ids()
                    cur_nar = [a for e in entities for a in e.axes if a.grid == "narrative"]
                    cur_conserve_share = (
                        sum(1 for a in cur_nar if a.col == 0) / len(cur_nar) if cur_nar else 0.0
                    )
                    heir = _make_heir(
                        parent,
                        heir_id=heir_id,
                        heir_name=f"{first} {lin.surname}",
                        solver=solver,
                        hp=hp_obj,
                        previous_coords=prev_coords,
                        conserve_share=cur_conserve_share,
                        seed=sim_seed * 313 + gen * 59 + heir_counter,
                    )
                    entities[idx_rep] = heir
                    entity_territories[heir_id] = t_id
                    lin.member_ids.append(heir_id)
                    lin.generations_spanned += 1

            snapshots.append(
                _snapshot_generation(
                    gen,
                    entities,
                    initial_weights_by_lineage,
                    gen_align_flips,
                    gen_bifurcations,
                    gen_milestones,
                )
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        final_snap = snapshots[-1]
        n_events = max(1, len(all_events))
        total_cycles = hp_obj.num_generations * hp_obj.cycles_per_gen

        mean_grid_entropy = round(
            (final_snap.grid_entropy_narrative + final_snap.grid_entropy_social + final_snap.grid_entropy_alignment) / 3.0,
            6,
        )
        role_entropy = _normalized_entropy(Counter(e.ecological_role for e in entities), 4)
        alignment_flip_rate = round(total_alignment_flips / max(1, pop_n * hp_obj.num_generations), 6)
        milestone_density = round(total_milestones / n_events, 6)
        bifurcation_rate = round(total_bifurcations / n_events, 6)

        metrics = {
            "duplicate_consecutive_rate": final_snap.duplicate_consecutive_rate,
            "grid_entropy_narrative": final_snap.grid_entropy_narrative,
            "grid_entropy_social": final_snap.grid_entropy_social,
            "grid_entropy_alignment": final_snap.grid_entropy_alignment,
            "mean_grid_entropy": mean_grid_entropy,
            "role_entropy": role_entropy,
            "final_weight_variance": final_snap.mean_weight_variance,
            "mean_weight_drift": final_snap.mean_weight_drift,
            "alignment_flip_count": total_alignment_flips,
            "alignment_flip_rate": alignment_flip_rate,
            "milestone_count": total_milestones,
            "milestone_density": milestone_density,
            "epistemic_bifurcation_count": total_bifurcations,
            "epistemic_bifurcation_rate": bifurcation_rate,
            "total_events": len(all_events),
            "total_cycles": total_cycles,
            "elapsed_ms": elapsed_ms,
        }

        # Empreinte SHA-256 déterministe (hors elapsed_ms)
        canonical_payload = {
            "seed": sim_seed,
            "hp": hp_obj.config_hash(),
            "entities": [e.model_dump(mode="json") for e in entities],
            "events": [ev.model_dump(mode="json") for ev in all_events],
            "lineages": [l.model_dump(mode="json") for l in lineages.values()],
        }
        sha = hashlib.sha256(
            json.dumps(canonical_payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

        return SilentSimulationResult(
            seed=sim_seed,
            hyperparams_hash=hp_obj.config_hash(),
            num_generations=hp_obj.num_generations,
            cycles_per_gen=hp_obj.cycles_per_gen,
            elapsed_ms=elapsed_ms,
            initial_population_size=pop_n,
            final_entities=entities,
            entity_territories=entity_territories,
            territory_states=territories,
            lineage_records=list(lineages.values()),
            events=all_events,
            generation_snapshots=snapshots,
            metrics=metrics,
            determinism_sha256=sha,
        )
