"""Pipeline Cognitif CPU — Étages 4 à 7 (TAX-01.4).

- Étage 4 : Intégrale duale J_global / J_actif / J_total dans [-1, +1] + masques de domaine + hot_dissonance.
- Étage 5 : Opérateur d'arbitrage binaire universel (`BinaryGateOperator`) + coût de mensonge social.
- Étage 6 : Parallaxe cognitive Delta_parallaxe via rotation de satiété f_k (si K >= 2).
- Étage 7 : Mise à jour post-tour strictement immuable (P53 : retourne un nouvel EntityCognitiveState).
"""

from __future__ import annotations

import numpy as np

from packages.schemas.cognitive import (
    ActiveAxisEntry,
    AxisState,
    BinaryGateResult,
    CognitiveModuleSwitches,
    CognitiveRegime,
    CutDomain,
    DualIntegralResult,
    EntityCognitiveState,
    ParallaxResult,
    SimulationHyperparams,
)
from packages.schemas.taxonomy import same_row_alternatives

SEAM_MARGIN_THRESHOLD = 0.08
PLANK_EROSION_THRESHOLD = 0.15


def build_domain_mask(
    state: EntityCognitiveState,
    domain: CutDomain,
    domain_mask_strength: float,
) -> dict[str, float]:
    """Masque m_type pondérant les 3 grilles sans jamais isoler totalement les biais croisés."""
    primary = float(np.clip(domain_mask_strength, 0.50, 0.90))
    secondary = max(0.10, 1.0 - primary)
    medium = 0.5 * (primary + secondary)

    mask: dict[str, float] = {}
    for axis in state.axes:
        if domain == "epistemic":
            if axis.grid == "narrative" and axis.row in (1, 2):  # Règle & Secret prioritaires
                w = primary
            elif axis.grid == "narrative":
                w = medium
            else:
                w = secondary
        elif domain == "relational":
            if axis.grid == "social":
                w = primary
            elif axis.grid == "alignment":
                w = medium
            else:
                w = secondary
        elif domain == "moral":
            if axis.grid == "alignment":
                w = primary
            elif axis.grid == "social":
                w = medium
            else:
                w = secondary
        else:  # pragmatic
            if axis.grid == "narrative" and axis.row == 0:  # Matière prioritaire
                w = primary
            elif axis.grid in ("narrative", "social"):
                w = medium
            else:
                w = secondary
        mask[axis.coord_id] = round(w, 4)
    return mask


def compute_dual_integral(
    state: EntityCognitiveState,
    perceived_projections: dict[str, float],
    active_subspace: list[ActiveAxisEntry],
    hp: SimulationHyperparams,
    *,
    domain: CutDomain = "epistemic",
    stake_cost: float = 0.0,
    dual_integral_enabled: bool = True,
) -> DualIntegralResult:
    """Étage 4 : calcule J_global, J_actif, lambda_eff et J_total dans [-1, +1]."""
    mask = build_domain_mask(state, domain, hp.domain_mask_strength)
    active_ids = {entry.coord_id for entry in active_subspace}

    g_num = sum(mask[a.coord_id] * a.weight * a.density * perceived_projections[a.coord_id] for a in state.axes)
    g_den = sum(mask[a.coord_id] * a.weight * a.density for a in state.axes)
    j_global = float(np.clip(g_num / g_den, -1.0, 1.0)) if g_den > 1e-12 else 0.0

    a_axes = [a for a in state.axes if a.coord_id in active_ids]
    a_num = sum(mask[a.coord_id] * a.weight * a.density * perceived_projections[a.coord_id] for a in a_axes)
    a_den = sum(mask[a.coord_id] * a.weight * a.density for a in a_axes)
    j_active = float(np.clip(a_num / a_den, -1.0, 1.0)) if a_den > 1e-12 else j_global

    # Focalisation dynamique : combine la base de l'agent avec le hyperparamètre global working_memory_lambda
    # afin que le balayage de working_memory_lambda agisse directement même sur un état figé.
    effective_base_lambda = 0.5 * state.base_lambda + 0.5 * hp.working_memory_lambda
    lambda_eff = float(np.clip(effective_base_lambda + hp.stress_lambda_boost * max(0.0, stake_cost), 0.0, 0.90))

    if not dual_integral_enabled:
        j_total = j_global
        lambda_eff = 0.0
    else:
        j_total = float(np.clip((1.0 - lambda_eff) * j_global + lambda_eff * j_active, -1.0, 1.0))

    # Dissonance à chaud provisoire (confirmée avec theta_eff en Étage 5)
    hot_dissonance = (j_active * j_global < 0.0) and (abs(j_active - j_global) >= 0.15)
    return DualIntegralResult(
        domain=domain,
        j_global=round(j_global, 6),
        j_active=round(j_active, 6),
        j_total=round(j_total, 6),
        lambda_eff=round(lambda_eff, 6),
        hot_dissonance=hot_dissonance,
        domain_mask=mask,
    )


def evaluate_binary_gate(
    state: EntityCognitiveState,
    dual: DualIntegralResult,
    hp: SimulationHyperparams,
    *,
    stake_cost: float = 0.0,
    social_pressure: float = 0.0,
    binary_gate_enabled: bool = True,
    lying_friction_enabled: bool = True,
) -> tuple[BinaryGateResult, bool]:
    """Étage 5 : tranche la porte binaire universelle et gère la contrainte de mensonge social.

    Retourne `(BinaryGateResult, confirmed_hot_dissonance)`.
    """
    # Calibrage du seuil : reflète à la fois theta_base de l'agent et theta_base_scale courant
    mean_rho = state.mean_density()
    theta_base_eff = 0.5 * state.base_threshold + 0.5 * (hp.theta_base_scale * mean_rho)
    theta_eff = round(theta_base_eff + hp.stake_cost_gamma * max(0.0, stake_cost), 6)

    delta_theta = round(dual.j_total - theta_eff, 6)
    hesitation = abs(delta_theta) < SEAM_MARGIN_THRESHOLD
    is_seam_zone = hesitation

    if not binary_gate_enabled:
        # Mode d'ablation sans porte binaire : validation molle / conformiste
        internal_verdict = True
        public_verdict = True
        return (
            BinaryGateResult(
                theta_base=round(theta_base_eff, 6),
                theta_eff=theta_eff,
                stake_cost=round(stake_cost, 6),
                delta_theta=delta_theta,
                internal_verdict=internal_verdict,
                public_verdict=public_verdict,
                hesitation=False,
                is_lying=False,
                lying_friction_added=0.0,
                is_seam_zone=is_seam_zone,
            ),
            False,
        )

    internal_verdict = dual.j_total >= theta_eff
    global_verdict = dual.j_global >= theta_eff
    # Dissonance à chaud confirmée : J_actif * J_global < 0 ET verdict bascule contre J_global
    confirmed_hot_dissonance = (dual.j_active * dual.j_global < 0.0) and (internal_verdict != global_verdict)

    # Pression sociale externe : peut forcer un accord public contre un rejet interne
    has_mask = any(a.coord_id in ("social_masque", "social_obliquite", "social_negociation") for a in state.axes)
    pressure_threshold = 0.55 if has_mask else 0.78
    is_lying = False
    public_verdict = internal_verdict
    lying_added = 0.0

    if not internal_verdict and social_pressure >= pressure_threshold:
        public_verdict = True
        is_lying = True
        if lying_friction_enabled:
            lying_added = round(hp.lying_friction_cost * (0.5 + 0.5 * min(1.0, social_pressure)), 6)

    return (
        BinaryGateResult(
            theta_base=round(theta_base_eff, 6),
            theta_eff=theta_eff,
            stake_cost=round(stake_cost, 6),
            delta_theta=delta_theta,
            internal_verdict=internal_verdict,
            public_verdict=public_verdict,
            hesitation=hesitation,
            is_lying=is_lying,
            lying_friction_added=lying_added,
            is_seam_zone=is_seam_zone,
        ),
        confirmed_hot_dissonance,
    )


def compute_parallax(
    state: EntityCognitiveState,
    perceived_projections: dict[str, float],
    active_subspace: list[ActiveAxisEntry],
    regime: CognitiveRegime,
    *,
    target_id: str | None = None,
    parallax_enabled: bool = True,
) -> ParallaxResult:
    """Étage 6 : calcule Delta_parallaxe lors d'une rotation S(T-1) -> S(T) sur une même cible."""
    current_ids = [entry.coord_id for entry in active_subspace]
    prev_ids = list(state.previous_subspace)

    if not parallax_enabled or not regime.parallax_enabled or regime.k < 2:
        return ParallaxResult(
            enabled=False,
            target_id=target_id,
            previous_subspace=prev_ids,
            current_subspace=current_ids,
            subspace_rotated=False,
            delta_parallax=0.0,
            polarity_inverted=False,
        )

    subspace_rotated = bool(prev_ids) and (prev_ids != current_ids)
    if not target_id or not subspace_rotated or target_id not in state.target_projection_history:
        return ParallaxResult(
            enabled=True,
            target_id=target_id,
            previous_subspace=prev_ids,
            current_subspace=current_ids,
            subspace_rotated=subspace_rotated,
            delta_parallax=0.0,
            polarity_inverted=False,
        )

    prev_proj_map = state.target_projection_history[target_id]
    prev_vals = [prev_proj_map[cid] for cid in prev_ids if cid in prev_proj_map]
    curr_vals = [perceived_projections[cid] for cid in current_ids if cid in perceived_projections]

    if not prev_vals or not curr_vals:
        return ParallaxResult(
            enabled=True,
            target_id=target_id,
            previous_subspace=prev_ids,
            current_subspace=current_ids,
            subspace_rotated=subspace_rotated,
            delta_parallax=0.0,
            polarity_inverted=False,
        )

    prev_mean = sum(prev_vals) / len(prev_vals)
    curr_mean = sum(curr_vals) / len(curr_vals)
    delta_p = abs(curr_mean - prev_mean)
    polarity_inverted = (prev_mean * curr_mean) < 0.0 and delta_p >= 0.12

    return ParallaxResult(
        enabled=True,
        target_id=target_id,
        previous_subspace=prev_ids,
        current_subspace=current_ids,
        subspace_rotated=True,
        previous_mean_projection=round(prev_mean, 6),
        current_mean_projection=round(curr_mean, 6),
        delta_parallax=round(delta_p, 6),
        polarity_inverted=polarity_inverted,
    )


def apply_post_turn_update(
    state: EntityCognitiveState,
    perceived_projections: dict[str, float],
    activations: dict[str, float],
    active_subspace: list[ActiveAxisEntry],
    dual: DualIntegralResult,
    gate: BinaryGateResult,
    hp: SimulationHyperparams,
    *,
    target_id: str | None = None,
    event_intensity: float = 0.0,
) -> tuple[EntityCognitiveState, list[dict[str, str]]]:
    """Étage 7 : retourne un NOUVEL EntityCognitiveState immuable (P53 : zéro mutation en place)."""
    active_ids = [entry.coord_id for entry in active_subspace]
    active_set = set(active_ids)
    dominant_id = active_ids[0] if active_ids else None

    new_axes: list[AxisState] = []
    replaced_planks: list[dict[str, str]] = []
    allow_eroded_alignment = state.allow_eroded_alignment

    for axis in state.axes:
        cid = axis.coord_id
        s_k = perceived_projections[cid]
        a_k = activations[cid]
        lr = hp.alignment_lr if axis.grid == "alignment" else hp.weight_lr

        # 1. Mise à jour du poids w_k (freiné par la densité rho_k)
        inertia = max(0.05, 1.0 - axis.density)
        if cid in active_set:
            # Déplacement modulé par activation, marge et direction
            direction = 1.0 if s_k >= 0.0 else -0.5
            delta_w = lr * inertia * a_k * (0.5 + 0.5 * abs(gate.delta_theta)) * direction
            new_w = float(np.clip(axis.weight + delta_w, 0.05, 1.0))
        else:
            # Retour doux des axes inactifs vers baseline_weight
            new_w = float(np.clip(axis.weight + 0.05 * (axis.baseline_weight - axis.weight), 0.05, 1.0))

        # 2. Impulsion & décroissance de satiété f_k
        decayed_f = axis.satiety * (1.0 - hp.satiety_decay)
        if cid == dominant_id:
            new_f = float(np.clip(decayed_f + hp.satiety_impulse, 0.0, 0.95))
        else:
            new_f = float(np.clip(decayed_f, 0.0, 0.95))

        # 3. Cristallisation / érosion de rho_k + renouvellement de planche sur la MÊME ligne
        new_coord_id = axis.coord_id
        new_anchor = axis.anchor_phrase
        new_anchor_neg = axis.anchor_neg
        new_short_label = axis.short_label
        new_col = axis.col
        if event_intensity >= 0.75 and s_k <= -0.55 and cid in active_set:
            erosion = (0.04 if axis.grid == "alignment" else 0.25) * event_intensity
            new_rho = float(np.clip(axis.density - erosion, 0.05, 0.98))
            if axis.grid == "alignment" and new_rho < 0.85:
                allow_eroded_alignment = True
            if axis.grid != "alignment" and new_rho < PLANK_EROSION_THRESHOLD:
                alternatives = same_row_alternatives(cid)
                if alternatives:
                    replacement = alternatives[0]
                    replaced_planks.append({"from": cid, "to": replacement.coord_id, "grid": axis.grid})
                    new_coord_id = replacement.coord_id
                    new_anchor = replacement.default_anchor
                    new_anchor_neg = replacement.default_anchor_neg
                    new_short_label = replacement.default_short_label
                    new_col = replacement.col
                    new_rho = 0.35
        elif cid in active_set and s_k > 0.35 and gate.internal_verdict:
            crystallize = 0.005 if axis.grid == "alignment" else 0.02
            max_rho = 0.95 if axis.grid == "alignment" else 0.98
            new_rho = float(np.clip(axis.density + crystallize, 0.05, max_rho))
        else:
            new_rho = axis.density

        new_axes.append(
            AxisState(
                coord_id=new_coord_id,
                grid=axis.grid,
                row=axis.row,
                col=new_col,
                anchor_phrase=new_anchor,
                anchor_neg=new_anchor_neg,
                short_label=new_short_label,
                weight=round(new_w, 6),
                density=round(new_rho, 6),
                satiety=round(new_f, 6),
                baseline_weight=axis.baseline_weight,
            )
        )

    # Mise à jour de la friction de mensonge et de la charge de dissonance (décroissance partielle au calme)
    next_lying = round(float(np.clip(state.lying_friction * 0.85 + gate.lying_friction_added, 0.0, 2.0)), 6)
    dissonance_inc = 0.20 if dual.hot_dissonance else 0.0
    next_dissonance = round(float(np.clip(state.dissonance_load * 0.70 + dissonance_inc, 0.0, 2.0)), 6)

    # Historique de projection par cible (copie profonde immuable)
    next_history = {k: dict(v) for k, v in state.target_projection_history.items()}
    if target_id:
        next_history[target_id] = {k: round(v, 6) for k, v in perceived_projections.items()}

    next_state = EntityCognitiveState(
        entity_id=state.entity_id,
        name=state.name,
        axes=new_axes,
        base_intelligence=state.base_intelligence,
        base_threshold=state.base_threshold,
        base_lambda=state.base_lambda,
        ecological_role=state.ecological_role,
        lying_friction=next_lying,
        dissonance_load=next_dissonance,
        previous_subspace=list(active_ids),
        target_projection_history=next_history,
        faction=state.faction,
        lineage=state.lineage,
        historical_scars=list(state.historical_scars),
        is_materialized=state.is_materialized,
        allow_eroded_alignment=allow_eroded_alignment,
    )
    return next_state, replaced_planks
