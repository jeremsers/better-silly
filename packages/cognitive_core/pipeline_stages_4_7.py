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
    SeamHoldDirective,
    SimulationHyperparams,
    UpdateDeltaResult,
)
from packages.schemas.taxonomy import get_coordinate, same_row_alternatives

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
    extra_lambda_boost: float = 0.0,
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
    lambda_eff = float(
        np.clip(
            effective_base_lambda + hp.stress_lambda_boost * max(0.0, stake_cost) + max(0.0, extra_lambda_boost),
            0.0,
            0.90,
        )
    )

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


def evaluate_update_delta(
    state: EntityCognitiveState,
    dual: DualIntegralResult,
    hp: SimulationHyperparams,
    *,
    target_id: str | None = None,
) -> UpdateDeltaResult:
    """PSY-01.1 — Dérivée d'actualisation émotionnelle Delta_act = J_total(x, T) - J_exp(cible, T)."""
    target_key = target_id or "__default__"
    j_exp_before = state.target_expectation_ema.get(target_key)

    if j_exp_before is None:
        return UpdateDeltaResult(
            target_key=target_key,
            j_expected_before=None,
            j_expected_after=round(float(dual.j_total), 6),
            delta_act=0.0,
            shock_kind="none",
            charge_spike=0.0,
            theta_relief=0.0,
            lambda_boost=0.0,
        )

    delta_act = float(dual.j_total - j_exp_before)
    alpha = float(hp.expectation_ema_alpha)
    j_exp_after = float(np.clip((1.0 - alpha) * j_exp_before + alpha * dual.j_total, -1.0, 1.0))

    if delta_act < -hp.update_shock_threshold:
        excess = abs(delta_act) - hp.update_shock_threshold
        charge_spike = float(np.clip(0.20 + 0.55 * excess, 0.0, 0.75))
        lambda_boost = float(np.clip(0.06 + 0.18 * excess, 0.0, 0.22))
        return UpdateDeltaResult(
            target_key=target_key,
            j_expected_before=round(float(j_exp_before), 6),
            j_expected_after=round(j_exp_after, 6),
            delta_act=round(delta_act, 6),
            shock_kind="negative_shock",
            charge_spike=round(charge_spike, 6),
            theta_relief=0.0,
            lambda_boost=round(lambda_boost, 6),
        )

    if delta_act > hp.update_shock_threshold:
        excess = delta_act - hp.update_shock_threshold
        theta_relief = float(np.clip(0.08 + 0.30 * excess, 0.0, 0.35))
        return UpdateDeltaResult(
            target_key=target_key,
            j_expected_before=round(float(j_exp_before), 6),
            j_expected_after=round(j_exp_after, 6),
            delta_act=round(delta_act, 6),
            shock_kind="positive_surprise",
            charge_spike=0.0,
            theta_relief=round(theta_relief, 6),
            lambda_boost=0.0,
        )

    return UpdateDeltaResult(
        target_key=target_key,
        j_expected_before=round(float(j_exp_before), 6),
        j_expected_after=round(j_exp_after, 6),
        delta_act=round(delta_act, 6),
        shock_kind="none",
        charge_spike=0.0,
        theta_relief=0.0,
        lambda_boost=0.0,
    )


def _build_seam_hold_directive(
    delta_theta: float,
    seam_guard_margin: float,
    active_subspace: list[ActiveAxisEntry] | None,
    stake_cost: float,
) -> SeamHoldDirective:
    """Construit la directive d'anti-fermeture sémantique en mode AMPLIFICATION."""
    conditions: list[str] = []
    if active_subspace:
        primary = active_subspace[0]
        label = (
            primary.short_label.strip()
            if primary.short_label and primary.short_label.strip()
            else get_coordinate(primary.coord_id).default_short_label
        )
        if delta_theta < 0.0:
            conditions.append(f"apporter un élément décisif favorable autour de : {label}")
        else:
            conditions.append(f"confirmer la solidité du point critique : {label}")
    if stake_cost > 0.15:
        conditions.append("réduire l'enjeu ou clarifier les garanties matérielles")
    if len(conditions) < 2:
        conditions.append("lever l'ambiguïté factuelle avant toute clôture")
    return SeamHoldDirective(
        active=True,
        margin=round(abs(delta_theta), 6),
        seam_guard_margin=round(seam_guard_margin, 6),
        blocking_reason="Marge décisionnelle dans la zone de couture : clôture binaire suspendue",
        flip_conditions=conditions[:2],
    )


def evaluate_binary_gate(
    state: EntityCognitiveState,
    dual: DualIntegralResult,
    hp: SimulationHyperparams,
    *,
    stake_cost: float = 0.0,
    social_pressure: float = 0.0,
    theta_relief: float = 0.0,
    active_subspace: list[ActiveAxisEntry] | None = None,
    binary_gate_enabled: bool = True,
    lying_friction_enabled: bool = True,
) -> tuple[BinaryGateResult, bool]:
    """Étage 5 : tranche la porte binaire universelle et gère la contrainte de mensonge social.

    Retourne `(BinaryGateResult, confirmed_hot_dissonance)`.
    """
    # Calibrage du seuil : reflète à la fois theta_base de l'agent et theta_base_scale courant
    mean_rho = state.mean_density()
    theta_base_eff = 0.5 * state.base_threshold + 0.5 * (hp.theta_base_scale * mean_rho)
    theta_eff = round(theta_base_eff + hp.stake_cost_gamma * max(0.0, stake_cost) - max(0.0, theta_relief), 6)

    delta_theta = round(dual.j_total - theta_eff, 6)
    seam_margin = float(hp.seam_guard_margin)
    is_seam_zone = abs(delta_theta) < seam_margin
    hesitation = is_seam_zone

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
                seam_hold=None,
            ),
            False,
        )

    internal_verdict = dual.j_total >= theta_eff
    global_verdict = dual.j_global >= theta_eff
    # Dissonance à chaud confirmée : J_actif * J_global < 0 ET verdict bascule contre J_global
    confirmed_hot_dissonance = (dual.j_active * dual.j_global < 0.0) and (internal_verdict != global_verdict)

    # Anti-fermeture sémantique (COG-01.1) : suspension de clôture en mode AMPLIFICATION dans la zone de couture
    seam_hold: SeamHoldDirective | None = None
    if hp.cognitive_mode == "AMPLIFICATION" and is_seam_zone:
        seam_hold = _build_seam_hold_directive(delta_theta, seam_margin, active_subspace, stake_cost)

    # Pression sociale externe : peut forcer un accord public contre un rejet interne
    has_mask = any(a.coord_id in ("social_masque", "social_obliquite", "social_negociation") for a in state.axes)
    pressure_threshold = 0.55 if has_mask else 0.78
    is_lying = False
    public_verdict = internal_verdict
    lying_added = 0.0

    if seam_hold is None and not internal_verdict and social_pressure >= pressure_threshold:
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
            seam_hold=seam_hold,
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


def compute_epistemic_pain(
    axis: AxisState,
    s_k: float,
    hp: SimulationHyperparams,
    *,
    hot_dissonance: bool = False,
) -> float:
    """PSY-01.2 — Calcule la douleur épistémique D_epist(k, T) dans [0, 1]."""
    raw_pain = max(0.0, -float(s_k)) * float(axis.density)
    denom = max(1e-6, 1.0 - float(hp.epistemic_pain_threshold))
    d_epist = float(np.clip((raw_pain - float(hp.epistemic_pain_threshold)) / denom, 0.0, 1.0))
    if hot_dissonance and s_k < 0.0 and axis.density >= 0.55:
        d_epist = float(np.clip(d_epist + 0.20, 0.0, 1.0))
    return round(d_epist, 6)


def apply_post_turn_update_detailed(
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
    update_delta: UpdateDeltaResult | None = None,
) -> tuple[EntityCognitiveState, list[dict[str, str]], dict[str, float], float]:
    """Étage 7 détaillé : retourne `(next_state, replaced_planks, epistemic_pain_by_axis, effective_satiety_impulse)`."""
    active_ids = [entry.coord_id for entry in active_subspace]
    active_set = set(active_ids)
    dominant_id = active_ids[0] if active_ids else None

    epistemic_pain_by_axis: dict[str, float] = {
        axis.coord_id: compute_epistemic_pain(
            axis,
            perceived_projections[axis.coord_id],
            hp,
            hot_dissonance=dual.hot_dissonance,
        )
        for axis in state.axes
    }
    dom_pain = epistemic_pain_by_axis.get(dominant_id, 0.0) if dominant_id else 0.0
    effective_satiety_impulse = round(
        float(hp.satiety_impulse * (1.0 - hp.satiety_pain_inhibition * dom_pain)),
        6,
    )

    new_axes: list[AxisState] = []
    replaced_planks: list[dict[str, str]] = []
    allow_eroded_alignment = state.allow_eroded_alignment

    for axis in state.axes:
        cid = axis.coord_id
        s_k = perceived_projections[cid]
        a_k = activations[cid]
        lr = hp.alignment_lr if axis.grid == "alignment" else hp.weight_lr
        max_rho = min(hp.max_density_ceiling, 0.95 if axis.grid == "alignment" else hp.max_density_ceiling)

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

        # 2. Impulsion & décroissance de satiété f_k (modulée par l'inhibition de douleur épistémique PSY-01.2)
        decayed_f = axis.satiety * (1.0 - hp.satiety_decay)
        if cid == dominant_id:
            new_f = float(np.clip(decayed_f + effective_satiety_impulse, 0.0, 0.95))
        else:
            new_f = float(np.clip(decayed_f, 0.0, 0.95))

        # 3. Cristallisation / érosion de rho_k + plafond strict anti-fermeture (rho_k <= max_density_ceiling)
        new_coord_id = axis.coord_id
        new_anchor = axis.anchor_phrase
        new_anchor_neg = axis.anchor_neg
        new_short_label = axis.short_label
        new_col = axis.col
        if event_intensity >= 0.75 and s_k <= -0.55 and cid in active_set:
            erosion = (0.04 if axis.grid == "alignment" else 0.25) * event_intensity
            new_rho = float(np.clip(axis.density - erosion, 0.05, max_rho))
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
            new_rho = float(np.clip(axis.density + crystallize, 0.05, max_rho))
        else:
            new_rho = float(np.clip(axis.density, 0.05, max_rho))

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
                polarity_mode=axis.polarity_mode,
                ambient_floor=axis.ambient_floor,
                kappa_uni=axis.kappa_uni,
            )
        )

    # Mise à jour de la friction de mensonge, charge de dissonance et charge résiduelle de choc d'actualisation
    next_lying = round(float(np.clip(state.lying_friction * 0.85 + gate.lying_friction_added, 0.0, 2.0)), 6)
    dissonance_inc = 0.20 if dual.hot_dissonance else 0.0
    next_dissonance = round(float(np.clip(state.dissonance_load * 0.70 + dissonance_inc, 0.0, 2.0)), 6)
    shock_inc = (0.50 * update_delta.charge_spike) if update_delta is not None else 0.0
    next_update_shock = round(float(np.clip(state.update_shock_load * 0.50 + shock_inc, 0.0, 2.0)), 6)

    # Historique de projection et attente glissante par cible (copie profonde immuable P53)
    next_history = {k: dict(v) for k, v in state.target_projection_history.items()}
    if target_id:
        next_history[target_id] = {k: round(v, 6) for k, v in perceived_projections.items()}

    next_expectation_ema = dict(state.target_expectation_ema)
    if update_delta is not None:
        next_expectation_ema[update_delta.target_key] = round(float(update_delta.j_expected_after), 6)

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
        update_shock_load=next_update_shock,
        previous_subspace=list(active_ids),
        target_projection_history=next_history,
        target_expectation_ema=next_expectation_ema,
        faction=state.faction,
        lineage=state.lineage,
        historical_scars=list(state.historical_scars),
        is_materialized=state.is_materialized,
        allow_eroded_alignment=allow_eroded_alignment,
    )
    return next_state, replaced_planks, epistemic_pain_by_axis, effective_satiety_impulse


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
    update_delta: UpdateDeltaResult | None = None,
) -> tuple[EntityCognitiveState, list[dict[str, str]]]:
    """Étage 7 : retourne un NOUVEL EntityCognitiveState immuable (P53 : zéro mutation en place)."""
    next_state, replaced_planks, _pain, _imp = apply_post_turn_update_detailed(
        state,
        perceived_projections,
        activations,
        active_subspace,
        dual,
        gate,
        hp,
        target_id=target_id,
        event_intensity=event_intensity,
        update_delta=update_delta,
    )
    return next_state, replaced_planks
