"""Agrégateur apparié par seed, détecteur de coutures & règle freeze vs delete — AUDIT-01.3.

Génère :
- `summary.json` : métriques appariées par HP, queues p95/p99, taux de bascule de régime,
  cohérence directionnelle sur seeds, matrice d'interactions 2D et diagnostics
  (`FORTE_INFLUENCE`, `SEAM_CRITICAL`, `INSTABLE`, `CANDIDAT_GEL`).
- `seam_cases_sample.jsonl` : échantillon compact des zones de couture et cas limites
  pour analyse par un auditeur externe sans saturer la fenêtre de contexte.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

import numpy as np

DiagnosticLabel = Literal["FORTE_INFLUENCE", "SEAM_CRITICAL", "INSTABLE", "CANDIDAT_GEL"]

RECOMMENDATION_BY_LABEL: dict[DiagnosticLabel, str] = {
    "FORTE_INFLUENCE": "keep_active",
    "SEAM_CRITICAL": "protect_seam_never_delete",
    "INSTABLE": "investigate_stabilize",
    "CANDIDAT_GEL": "freeze_neutral_do_not_delete",
}


def load_runs_jsonl(path: Path | str) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                runs.append(json.loads(stripped))
    return runs


def _quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    return float(np.quantile(np.asarray(values, dtype=np.float64), q))


def _median(values: list[float]) -> float:
    return _quantile(values, 0.50)


def _mean(values: list[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


def _std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    return float(np.std(np.asarray(values, dtype=np.float64), ddof=1))


_SYMMETRIC_VARIANCE_HPS: frozenset[str] = frozenset({"perceptual_noise_sigma"})


def classify_hyperparam(
    *,
    mean_abs_effect: float,
    p95_abs_effect: float,
    p99_abs_effect: float,
    regime_flip_rate: float,
    seam_zone_flip_count: int,
    directional_consistency: float,
    snr: float,
    has_2d_synergy: bool = False,
    symmetric_variance: bool = False,
) -> DiagnosticLabel:
    """Règle de significativité pratique & protection absolue des variables de couture (`SEAM_CRITICAL`).

    Politique stricte `freeze` vs `delete` : aucune variable n'est recommandée pour suppression directe.
    Pour les variables de variance symétrique (ex. bruit gaussien centré `perceptual_noise_sigma`),
    la cohérence directionnelle signée (~50 %) est attendue et ne déclasse pas en `INSTABLE` :
    on juge sur la dispersion `p95`/`p99` et les bascules de régime/coutures.
    """
    if symmetric_variance:
        if seam_zone_flip_count > 0 or regime_flip_rate >= 0.03 or p95_abs_effect >= 0.06:
            return "SEAM_CRITICAL" if mean_abs_effect < 0.05 else "FORTE_INFLUENCE"
        if has_2d_synergy:
            return "SEAM_CRITICAL"
        if mean_abs_effect >= 0.03:
            return "FORTE_INFLUENCE"
        return "CANDIDAT_GEL"

    # 1. Protection absolue des coutures : faible effet moyen mais déclenche des bascules de régime/couture
    if (mean_abs_effect < 0.03 and (regime_flip_rate >= 0.03 or seam_zone_flip_count > 0 or p95_abs_effect >= 0.06)) or (
        seam_zone_flip_count > 0 and regime_flip_rate >= 0.08 and mean_abs_effect < 0.05
    ):
        return "SEAM_CRITICAL"

    # 2. Interaction 2D forte malgré un faible effet principal -> protège en SEAM_CRITICAL
    if has_2d_synergy and mean_abs_effect < 0.03:
        return "SEAM_CRITICAL"

    # 3. Forte influence cohérente
    if (mean_abs_effect >= 0.03 or regime_flip_rate >= 0.12) and directional_consistency >= 0.75 and snr >= 0.80:
        return "FORTE_INFLUENCE"

    # 4. Effet non négligeable mais incohérent ou bruité
    if mean_abs_effect >= 0.02 or regime_flip_rate >= 0.03 or p95_abs_effect >= 0.05:
        if directional_consistency < 0.75 or snr < 0.80:
            return "INSTABLE"
        return "FORTE_INFLUENCE"

    # 5. Effet moyen, queues et bascules négligeables -> CANDIDAT_GEL (jamais delete)
    return "CANDIDAT_GEL"


def _compute_paired_delta(run: dict[str, Any], ref: dict[str, Any]) -> dict[str, Any]:
    m = run["metrics"]
    r = ref["metrics"]
    if run.get("audit_kind") == "civ_simulation" or ref.get("audit_kind") == "civ_simulation":
        d_ent = float(m.get("mean_grid_entropy", 0.0)) - float(r.get("mean_grid_entropy", 0.0))
        d_dup = float(m.get("duplicate_consecutive_rate", 0.0)) - float(r.get("duplicate_consecutive_rate", 0.0))
        d_wvar = float(m.get("final_weight_variance", 0.0)) - float(r.get("final_weight_variance", 0.0))
        d_wdrift = float(m.get("mean_weight_drift", 0.0)) - float(r.get("mean_weight_drift", 0.0))
        d_aflip = float(m.get("alignment_flip_rate", 0.0)) - float(r.get("alignment_flip_rate", 0.0))
        d_mile = float(m.get("milestone_density", 0.0)) - float(r.get("milestone_density", 0.0))
        d_bif = float(m.get("epistemic_bifurcation_rate", 0.0)) - float(r.get("epistemic_bifurcation_rate", 0.0))

        composite_signed = d_wdrift + 0.8 * d_ent + 0.8 * d_mile + 0.8 * d_bif + 1.5 * d_aflip - 0.6 * d_dup + 4.0 * d_wvar
        composite_abs = max(
            abs(d_wdrift),
            abs(d_ent),
            abs(d_mile),
            abs(d_bif),
            abs(d_aflip) * 2.0,
            abs(d_dup),
            abs(d_wvar) * 8.0,
        )

        milestone_flip = int(m.get("milestone_count", 0)) != int(r.get("milestone_count", 0))
        align_flip = int(m.get("alignment_flip_count", 0)) != int(r.get("alignment_flip_count", 0))
        entropy_shift = abs(d_ent) >= 0.05
        bif_shift = abs(d_bif) >= 0.10
        any_flip = milestone_flip or align_flip or entropy_shift or bif_shift
        in_seam = bool(r.get("is_seam_run")) or bool(m.get("is_seam_run")) or align_flip

        return {
            "delta_j_total": d_wdrift,
            "delta_i_eff": d_ent,
            "delta_theta": d_mile,
            "delta_parallax": d_bif,
            "delta_lying": d_aflip,
            "composite_signed": composite_signed,
            "composite_abs": composite_abs,
            "verdict_flip": milestone_flip,
            "k_flip": align_flip,
            "dissonance_flip": bif_shift,
            "lying_flip": entropy_shift,
            "any_flip": any_flip,
            "seam_flip": any_flip and in_seam,
        }

    if run.get("audit_kind") == "lazy_lifecycle" or ref.get("audit_kind") == "lazy_lifecycle":
        dw = float(m.get("wake_rate", 0.0)) - float(r.get("wake_rate", 0.0))
        dd = float(m.get("catchup_mean_weight_drift", 0.0)) - float(r.get("catchup_mean_weight_drift", 0.0))
        da = float(m.get("catchup_alignment_delta", 0.0)) - float(r.get("catchup_alignment_delta", 0.0))
        ds = float(m.get("strained_edge_rate", 0.0)) - float(r.get("strained_edge_rate", 0.0))
        composite_signed = 0.55 * dw + 1.5 * dd + 2.0 * da + 0.35 * ds
        composite_abs = max(abs(dw), abs(dd) * 2.5, abs(da) * 4.0, abs(ds) * 0.5)
        wake_flip = int(m.get("wake_count", 0)) != int(r.get("wake_count", 0))
        drift_shift = abs(dd) >= 0.015
        align_shift = abs(da) >= 0.005
        edge_shift = abs(ds) >= 0.20
        any_flip = wake_flip or drift_shift or align_shift or edge_shift
        in_seam = bool(r.get("is_seam_run")) or bool(m.get("is_seam_run")) or wake_flip
        return {
            "delta_j_total": dd,
            "delta_i_eff": da,
            "delta_theta": dw,
            "delta_parallax": ds,
            "delta_lying": 0.0,
            "composite_signed": composite_signed,
            "composite_abs": composite_abs,
            "verdict_flip": wake_flip,
            "k_flip": drift_shift,
            "dissonance_flip": align_shift,
            "lying_flip": edge_shift,
            "any_flip": any_flip,
            "seam_flip": any_flip and in_seam,
        }

    dj = float(m.get("mean_j_total", 0.0)) - float(r.get("mean_j_total", 0.0))
    di = float(m.get("mean_i_eff", 0.0)) - float(r.get("mean_i_eff", 0.0))
    dt = float(m.get("mean_delta_theta", 0.0)) - float(r.get("mean_delta_theta", 0.0))
    dp = float(m.get("max_delta_parallax", 0.0)) - float(r.get("max_delta_parallax", 0.0))
    dl = float(m.get("total_lying_friction", 0.0)) - float(r.get("total_lying_friction", 0.0))
    # Extensions v2.1 PSY-01 (nulles si les deux runs ne divergent pas sur PSY-01)
    d_act = float(m.get("min_delta_act", 0.0)) - float(r.get("min_delta_act", 0.0))
    d_spike = float(m.get("max_charge_spike", 0.0)) - float(r.get("max_charge_spike", 0.0))
    d_eff_sat = float(m.get("mean_effective_satiety_impulse", 0.0)) - float(r.get("mean_effective_satiety_impulse", 0.0))
    d_persist = float(m.get("dominant_axis_persistence_rate", 0.0)) - float(r.get("dominant_axis_persistence_rate", 0.0))

    # Effet composite continu (magnitude de perturbation de l'état décisionnel & cognitif)
    composite_signed = (
        dj
        + 0.5 * di
        + 0.5 * dt
        + 0.35 * dp
        + 0.35 * dl
        + 0.40 * d_act
        - 0.35 * d_spike
        - 0.65 * d_eff_sat
        + 0.60 * d_persist
    )
    composite_abs = max(
        abs(dj),
        abs(di),
        abs(dt),
        abs(dp),
        abs(dl),
        abs(d_act) * 0.5,
        abs(d_spike) * 0.5,
        abs(d_eff_sat),
        abs(d_persist),
    )

    verdict_flip = m.get("verdict_sequence") != r.get("verdict_sequence")
    k_flip = m.get("k_sequence") != r.get("k_sequence")
    dissonance_flip = bool(m.get("any_hot_dissonance")) != bool(r.get("any_hot_dissonance"))
    lying_flip = bool(m.get("any_lying")) != bool(r.get("any_lying"))
    shock_flip = bool(m.get("any_update_shock")) != bool(r.get("any_update_shock"))
    persist_flip = abs(d_persist) >= 0.20
    any_flip = verdict_flip or k_flip or dissonance_flip or lying_flip or shock_flip or persist_flip

    # Zone de couture : marge |Delta_theta| < 0.08 sur ref ou run, ou dissonance/parallaxe
    in_seam = (
        float(r.get("min_abs_delta_theta", 1.0)) < 0.08
        or float(m.get("min_abs_delta_theta", 1.0)) < 0.08
        or bool(r.get("is_seam_run"))
        or bool(m.get("is_seam_run"))
    )

    return {
        "delta_j_total": dj,
        "delta_i_eff": di,
        "delta_theta": dt,
        "delta_parallax": dp,
        "delta_lying": dl,
        "composite_signed": composite_signed,
        "composite_abs": composite_abs,
        "verdict_flip": verdict_flip,
        "k_flip": k_flip,
        "dissonance_flip": dissonance_flip,
        "lying_flip": lying_flip,
        "any_flip": any_flip,
        "seam_flip": any_flip and in_seam,
    }


def _aggregate_ofat_group(
    group_name: str,
    group_runs: list[dict[str, Any]],
    synergy_hps: set[str],
) -> dict[str, Any]:
    # Index des références par (probe_id, seed, replicate_index)
    refs: dict[tuple[str, int, int], dict[str, Any]] = {}
    for run in group_runs:
        if run.get("is_reference"):
            key = (run["probe_id"], int(run["seed"]), int(run.get("replicate_index", 0)))
            refs[key] = run

    non_ref = [r for r in group_runs if not r.get("is_reference")]
    deltas: list[dict[str, Any]] = []
    by_level: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_seed_signed: dict[tuple[str, int], list[float]] = defaultdict(list)
    # Pour la cohérence directionnelle : compare le niveau le plus haut vs le niveau le plus bas par seed
    hp_vals_by_seed: dict[tuple[str, int], list[tuple[float, float]]] = defaultdict(list)

    conditional_on: str | None = "any_lying" if group_name == "lying_friction_cost" else None
    total_paired_before_filter = 0

    for run in non_ref:
        key = (run["probe_id"], int(run["seed"]), int(run.get("replicate_index", 0)))
        ref = refs.get(key)
        if ref is None:
            continue
        total_paired_before_filter += 1
        if conditional_on == "any_lying":
            if not (run["metrics"].get("any_lying") or ref["metrics"].get("any_lying")):
                continue
        d = _compute_paired_delta(run, ref)
        deltas.append(d)
        by_level[run["level_label"]].append(d)
        by_seed_signed[(run["probe_id"], int(run["seed"]))].append(d["composite_signed"])
        hp_val = float(run.get("hp_overrides", {}).get(group_name, 0.0))
        hp_vals_by_seed[(run["probe_id"], int(run["seed"]))].append((hp_val, d["composite_signed"]))

    abs_effects = [d["composite_abs"] for d in deltas]
    abs_dj = [abs(d["delta_j_total"]) for d in deltas]
    abs_di = [abs(d["delta_i_eff"]) for d in deltas]
    abs_dt = [abs(d["delta_theta"]) for d in deltas]
    abs_dp = [abs(d["delta_parallax"]) for d in deltas]

    mean_abs = _mean(abs_effects)
    median_abs = _median(abs_effects)
    p95_abs = _quantile(abs_effects, 0.95)
    p99_abs = _quantile(abs_effects, 0.99)

    n = len(deltas)
    verdict_flip_rate = sum(1 for d in deltas if d["verdict_flip"]) / n if n else 0.0
    k_flip_rate = sum(1 for d in deltas if d["k_flip"]) / n if n else 0.0
    dissonance_flip_rate = sum(1 for d in deltas if d["dissonance_flip"]) / n if n else 0.0
    lying_flip_rate = sum(1 for d in deltas if d["lying_flip"]) / n if n else 0.0
    any_flip_rate = sum(1 for d in deltas if d["any_flip"]) / n if n else 0.0
    seam_flip_count = sum(1 for d in deltas if d["seam_flip"])

    # Cohérence directionnelle sur les seeds appariées : pente (haut - bas) de même signe
    slopes: list[float] = []
    for _k, pairs in hp_vals_by_seed.items():
        if len(pairs) >= 2:
            ordered = sorted(pairs, key=lambda x: x[0])
            slope = ordered[-1][1] - ordered[0][1]
            if abs(slope) > 1e-6:
                slopes.append(slope)
    if slopes:
        pos = sum(1 for s in slopes if s > 0)
        neg = sum(1 for s in slopes if s < 0)
        consistent = max(pos, neg)
        total_dir = len(slopes)
        directional_consistency = consistent / total_dir
        directional_ratio_str = f"{consistent}/{total_dir}"
    else:
        directional_consistency = 0.0
        directional_ratio_str = "0/0"

    # Ratio Signal / Bruit : écart inter-niveaux / dispersion intra-niveau
    level_means = [_mean([d["composite_signed"] for d in items]) for items in by_level.values() if items]
    level_stds = [_std([d["composite_signed"] for d in items]) for items in by_level.values() if len(items) >= 2]
    inter_spread = (max(level_means) - min(level_means)) if len(level_means) >= 2 else mean_abs
    intra_noise = _mean(level_stds) if level_stds else 0.0
    if intra_noise < 1e-6:
        snr = 10.0 if inter_spread > 1e-4 else 0.0
    else:
        snr = inter_spread / intra_noise

    is_symmetric_variance = group_name in _SYMMETRIC_VARIANCE_HPS
    label = classify_hyperparam(
        mean_abs_effect=mean_abs,
        p95_abs_effect=p95_abs,
        p99_abs_effect=p99_abs,
        regime_flip_rate=any_flip_rate,
        seam_zone_flip_count=seam_flip_count,
        directional_consistency=directional_consistency,
        snr=snr,
        has_2d_synergy=(group_name in synergy_hps),
        symmetric_variance=is_symmetric_variance,
    )

    per_level_summary = {}
    for lvl, items in sorted(by_level.items()):
        per_level_summary[lvl] = {
            "count": len(items),
            "mean_abs_effect": round(_mean([d["composite_abs"] for d in items]), 6),
            "mean_delta_j_total": round(_mean([d["delta_j_total"] for d in items]), 6),
            "mean_delta_i_eff": round(_mean([d["delta_i_eff"] for d in items]), 6),
            "regime_flip_rate": round(sum(1 for d in items if d["any_flip"]) / len(items), 6),
        }

    result: dict[str, Any] = {
        "hyperparam": group_name,
        "label": label,
        "recommendation": RECOMMENDATION_BY_LABEL[label],
        "paired_comparisons": n,
        "mean_abs_effect": round(mean_abs, 6),
        "median_abs_effect": round(median_abs, 6),
        "p95_abs_effect": round(p95_abs, 6),
        "p99_abs_effect": round(p99_abs, 6),
        "mean_abs_delta_j_total": round(_mean(abs_dj), 6),
        "mean_abs_delta_i_eff": round(_mean(abs_di), 6),
        "mean_abs_delta_theta": round(_mean(abs_dt), 6),
        "mean_abs_delta_parallax": round(_mean(abs_dp), 6),
        "verdict_flip_rate": round(verdict_flip_rate, 6),
        "k_flip_rate": round(k_flip_rate, 6),
        "hot_dissonance_flip_rate": round(dissonance_flip_rate, 6),
        "lying_flip_rate": round(lying_flip_rate, 6),
        "any_regime_flip_rate": round(any_flip_rate, 6),
        "seam_zone_flip_count": seam_flip_count,
        "directional_consistency": round(directional_consistency, 4),
        "directional_ratio": directional_ratio_str,
        "snr": round(snr, 4),
        "has_2d_synergy": group_name in synergy_hps,
        "levels": per_level_summary,
    }
    if conditional_on is not None:
        result["conditional_on"] = conditional_on
        result["active_subset_count"] = n
        result["total_paired_before_filter"] = total_paired_before_filter
    if is_symmetric_variance:
        result["variance_mode"] = "symmetric_magnitude"
    return result


def _aggregate_pairwise_2d_group(group_name: str, group_runs: list[dict[str, Any]]) -> dict[str, Any]:
    hp_a, hp_b = group_name.split("__x__", 1)
    refs: dict[tuple[str, int, int], dict[str, Any]] = {}
    for run in group_runs:
        if run.get("is_reference"):
            key = (run["probe_id"], int(run["seed"]), int(run.get("replicate_index", 0)))
            refs[key] = run

    cell_effects: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in group_runs:
        key = (run["probe_id"], int(run["seed"]), int(run.get("replicate_index", 0)))
        ref = refs.get(key)
        if ref is None:
            continue
        cell_effects[run["level_label"]].append(_compute_paired_delta(run, ref))

    cells: dict[str, dict[str, Any]] = {}
    for cell_label, items in sorted(cell_effects.items()):
        cells[cell_label] = {
            "count": len(items),
            "mean_abs_effect": round(_mean([d["composite_abs"] for d in items]), 6),
            "p95_abs_effect": round(_quantile([d["composite_abs"] for d in items], 0.95), 6),
            "any_regime_flip_rate": round(sum(1 for d in items if d["any_flip"]) / len(items), 6),
            "verdict_flip_rate": round(sum(1 for d in items if d["verdict_flip"]) / len(items), 6),
            "k_flip_rate": round(sum(1 for d in items if d["k_flip"]) / len(items), 6),
        }

    # Détection d'interaction supra-additive sur les 4 coins (low/high × low/high)
    max_synergy = 0.0
    max_flip_synergy = 0.0
    synergy_corner = ""
    for a_lvl in ("low", "high"):
        for b_lvl in ("low", "high"):
            joint_key = f"{a_lvl}__{b_lvl}"
            main_a_key = f"{a_lvl}__ref"
            main_b_key = f"ref__{b_lvl}"
            if joint_key in cells and main_a_key in cells and main_b_key in cells:
                joint_eff = cells[joint_key]["mean_abs_effect"]
                sum_mains = cells[main_a_key]["mean_abs_effect"] + cells[main_b_key]["mean_abs_effect"]
                excess = joint_eff - sum_mains
                if excess > max_synergy:
                    max_synergy = excess
                    synergy_corner = joint_key

                joint_fl = cells[joint_key]["any_regime_flip_rate"]
                sum_fl = cells[main_a_key]["any_regime_flip_rate"] + cells[main_b_key]["any_regime_flip_rate"]
                fl_excess = joint_fl - sum_fl
                if fl_excess > max_flip_synergy:
                    max_flip_synergy = fl_excess

    synergy_detected = (max_synergy > 0.015) or (max_flip_synergy > 0.05)
    return {
        "pair": group_name,
        "hp_a": hp_a,
        "hp_b": hp_b,
        "synergy_detected": synergy_detected,
        "max_effect_synergy": round(max_synergy, 6),
        "max_flip_synergy": round(max_flip_synergy, 6),
        "peak_corner": synergy_corner,
        "cells": cells,
    }


def extract_seam_cases_sample(
    runs: list[dict[str, Any]],
    *,
    max_cases: int = 40,
) -> list[dict[str, Any]]:
    """Extrait un échantillon compact des cas limites / coutures sans saturer le contexte auditeur."""
    scored: list[tuple[float, dict[str, Any]]] = []
    for run in runs:
        m = run.get("metrics", {})
        min_margin = float(m.get("min_abs_delta_theta", 1.0))
        score = 0.0
        reasons: list[str] = []
        if min_margin < 0.08:
            score += 3.0 + (0.08 - min_margin) * 10.0
            reasons.append("near_threshold_margin")
        if m.get("any_hot_dissonance"):
            score += 2.5
            reasons.append("hot_dissonance")
        if m.get("k_changed"):
            score += 2.2
            reasons.append("k_regime_shift")
        if m.get("any_polarity_inversion"):
            score += 2.0
            reasons.append("parallax_inversion")
        if m.get("framing_flip_and_regret"):
            score += 1.8
            reasons.append("framing_flip_and_regret")
        if m.get("any_lying"):
            score += 1.5
            reasons.append("lying_under_pressure")
        if run.get("triage_bucket") == "flagged":
            score += 1.2
            reasons.append("triage_flagged")

        if score > 0.0:
            compact_turns = []
            for tr in run.get("traces", []):
                compact_turns.append(
                    {
                        "turn": tr["turn_index"],
                        "i_eff": tr["regime"]["i_eff"],
                        "k": tr["regime"]["k"],
                        "thinking_budget": tr["regime"]["thinking_budget"],
                        "j_global": tr["dual_integral"]["j_global"],
                        "j_active": tr["dual_integral"]["j_active"],
                        "j_total": tr["dual_integral"]["j_total"],
                        "theta_eff": tr["binary_gate"]["theta_eff"],
                        "delta_theta": tr["binary_gate"]["delta_theta"],
                        "internal_verdict": tr["binary_gate"]["internal_verdict"],
                        "public_verdict": tr["binary_gate"]["public_verdict"],
                        "is_lying": tr["binary_gate"]["is_lying"],
                        "hot_dissonance": tr["dual_integral"]["hot_dissonance"],
                        "delta_parallax": tr["parallax"]["delta_parallax"],
                        "polarity_pattern": tr["polarity_pattern"],
                        "transmission_block": tr["transmission_block"],
                    }
                )
            scored.append(
                (
                    score,
                    {
                        "run_id": run["run_id"],
                        "sweep_kind": run["sweep_kind"],
                        "sweep_group": run["sweep_group"],
                        "level_label": run["level_label"],
                        "hp_overrides": run.get("hp_overrides", {}),
                        "probe_id": run["probe_id"],
                        "seed": run["seed"],
                        "entity_name": run.get("entity_name", ""),
                        "ecological_role": run.get("ecological_role", ""),
                        "triage_bucket": run.get("triage_bucket", "passed"),
                        "seam_score": round(score, 3),
                        "seam_reasons": reasons,
                        "metrics": m,
                        "turns": compact_turns,
                    },
                )
            )

    # Diversifie l'échantillon entre sondes et groupes de balayage
    scored.sort(key=lambda item: (-item[0], item[1]["run_id"]))
    selected: list[dict[str, Any]] = []
    seen_buckets: dict[tuple[str, str], int] = defaultdict(int)
    for _score, entry in scored:
        if len(selected) >= max_cases:
            break
        bucket = (entry["probe_id"], entry["sweep_group"])
        if seen_buckets[bucket] < 4:
            selected.append(entry)
            seen_buckets[bucket] += 1
    # Complète jusqu'à max_cases si besoin
    if len(selected) < max_cases:
        chosen_ids = {e["run_id"] for e in selected}
        for _score, entry in scored:
            if len(selected) >= max_cases:
                break
            if entry["run_id"] not in chosen_ids:
                selected.append(entry)
                chosen_ids.add(entry["run_id"])
    return selected


def aggregate_runs(
    runs: list[dict[str, Any]],
    *,
    audit_id: str = "",
    golden_set_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Agrège un ensemble de runs (OFAT, Pairwise 2D, LHS, Ablation) en `summary.json`."""
    ofat_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    pair_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ablation_runs: list[dict[str, Any]] = []
    lhs_runs: list[dict[str, Any]] = []

    for run in runs:
        kind = run.get("sweep_kind", "ofat")
        if kind == "ofat":
            ofat_groups[run["sweep_group"]].append(run)
        elif kind == "pairwise_2d":
            pair_groups[run["sweep_group"]].append(run)
        elif kind == "ablation":
            ablation_runs.append(run)
        elif kind == "latin_hypercube":
            lhs_runs.append(run)

    # 1. Pairwise 2D d'abord pour remonter les synergies vers les diagnostics OFAT
    pairwise_2d_summary: dict[str, Any] = {}
    synergy_hps: set[str] = set()
    for group_name, grp in sorted(pair_groups.items()):
        res = _aggregate_pairwise_2d_group(group_name, grp)
        pairwise_2d_summary[group_name] = res
        if res["synergy_detected"]:
            synergy_hps.add(res["hp_a"])
            synergy_hps.add(res["hp_b"])

    # 2. OFAT apparié
    ofat_summary: dict[str, Any] = {}
    for group_name, grp in sorted(ofat_groups.items()):
        ofat_summary[group_name] = _aggregate_ofat_group(group_name, grp, synergy_hps)

    # 3. Ablations
    ablation_summary: dict[str, Any] = {}
    if ablation_runs:
        by_variant: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in ablation_runs:
            by_variant[r["level_label"]].append(r)
        for var, items in sorted(by_variant.items()):
            ablation_summary[var] = {
                "count": len(items),
                "mean_j_total": round(_mean([float(x["metrics"].get("mean_j_total", 0.0)) for x in items]), 6),
                "mean_i_eff": round(_mean([float(x["metrics"].get("mean_i_eff", 0.0)) for x in items]), 6),
                "max_delta_parallax_mean": round(_mean([float(x["metrics"].get("max_delta_parallax", 0.0)) for x in items]), 6),
                "framing_flip_rate": round(sum(1 for x in items if x["metrics"].get("framing_flip_and_regret")) / len(items), 4),
                "hot_dissonance_rate": round(sum(1 for x in items if x["metrics"].get("any_hot_dissonance")) / len(items), 4),
                "lying_rate": round(sum(1 for x in items if x["metrics"].get("any_lying")) / len(items), 4),
                "k_shift_rate": round(sum(1 for x in items if x["metrics"].get("k_changed")) / len(items), 4),
                "flagged_rate": round(sum(1 for x in items if x.get("triage_bucket") == "flagged") / len(items), 4),
            }

    # 4. Statistiques globales par sonde (détection d'anomalies numériques avant V2-J1 / V2-J2 / V2-J3)
    is_civ = any(r.get("audit_kind") == "civ_simulation" for r in runs)
    is_lazy = any(r.get("audit_kind") == "lazy_lifecycle" for r in runs)
    is_audit02 = any(r.get("audit_kind") == "audit02_suite" for r in runs)
    is_exocortex = any(r.get("audit_kind") == "exocortex_topology" for r in runs)
    by_probe: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in runs:
        by_probe[r["probe_id"]].append(r)

    probe_health: dict[str, Any] = {}
    civ_macro_health: dict[str, Any] | None = None
    lazy_macro_health: dict[str, Any] | None = None
    audit02_macro_health: dict[str, Any] | None = None
    exocortex_macro_health: dict[str, Any] | None = None
    if is_exocortex:
        cc_runs = [r for r in runs if not r.get("flat_prompt_baseline")]
        flat_runs = [r for r in runs if r.get("flat_prompt_baseline")]
        exocortex_macro_health = {
            "context_compiler": {
                "runs": len(cc_runs),
                "hidden_contradiction_detection_rate": round(
                    _mean([float(r["metrics"].get("hidden_contradiction_detection_rate", 0.0)) for r in cc_runs]), 4
                ),
                "seam_hold_rate": round(_mean([float(r["metrics"].get("seam_hold_rate", 0.0)) for r in cc_runs]), 4),
                "hot_dissonance_rate": round(
                    _mean([float(r["metrics"].get("hot_dissonance_rate", 0.0)) for r in cc_runs]), 4
                ),
                "mean_latency_ms": round(_mean([float(r["metrics"].get("mean_latency_ms", 0.0)) for r in cc_runs]), 3),
                "max_latency_ms": round(
                    max((float(r["metrics"].get("max_latency_ms", 0.0)) for r in cc_runs), default=0.0), 3
                ),
                "zero_technical_leak_rate": round(
                    _mean([float(r["metrics"].get("zero_technical_leak", 1.0)) for r in cc_runs]), 4
                ),
            },
            "flat_rag_baseline": {
                "runs": len(flat_runs),
                "hidden_contradiction_detection_rate": round(
                    _mean([float(r["metrics"].get("hidden_contradiction_detection_rate", 0.0)) for r in flat_runs]), 4
                ),
                "seam_hold_rate": round(_mean([float(r["metrics"].get("seam_hold_rate", 0.0)) for r in flat_runs]), 4),
                "hot_dissonance_rate": round(
                    _mean([float(r["metrics"].get("hot_dissonance_rate", 0.0)) for r in flat_runs]), 4
                ),
                "mean_latency_ms": round(
                    _mean([float(r["metrics"].get("mean_latency_ms", 0.0)) for r in flat_runs]), 3
                ),
                "max_latency_ms": round(
                    max((float(r["metrics"].get("max_latency_ms", 0.0)) for r in flat_runs), default=0.0), 3
                ),
                "zero_technical_leak_rate": round(
                    _mean([float(r["metrics"].get("zero_technical_leak", 1.0)) for r in flat_runs]), 4
                ),
            },
            "contradiction_recall_gain": round(
                _mean([float(r["metrics"].get("hidden_contradiction_detection_rate", 0.0)) for r in cc_runs])
                - _mean([float(r["metrics"].get("hidden_contradiction_detection_rate", 0.0)) for r in flat_runs]),
                4,
            ),
            "reference_sha256": cc_runs[0].get("determinism_sha256", "") if cc_runs else "",
        }
        for pid, items in sorted(by_probe.items()):
            probe_health[pid] = {
                "runs": len(items),
                "cc_hidden_contradiction_rate": exocortex_macro_health["context_compiler"][
                    "hidden_contradiction_detection_rate"
                ],
                "flat_hidden_contradiction_rate": exocortex_macro_health["flat_rag_baseline"][
                    "hidden_contradiction_detection_rate"
                ],
                "cc_seam_hold_rate": exocortex_macro_health["context_compiler"]["seam_hold_rate"],
                "cc_mean_latency_ms": exocortex_macro_health["context_compiler"]["mean_latency_ms"],
                "seam_run_rate": round(sum(1 for x in items if x["metrics"].get("is_seam_run")) / len(items), 4),
            }
    elif is_audit02:
        ref_runs = [r for r in runs if r.get("is_reference")] or runs
        audit02_macro_health = {
            "blind_anonymization_rate": round(_mean([float(r["metrics"]["blind_anonymization_ok"]) for r in runs]), 4),
            "blind_position_balance_mean": round(_mean([float(r["metrics"]["blind_position_balance"]) for r in runs]), 4),
            "ui02_choices_ok_rate": round(_mean([float(r["metrics"]["ui02_choices_ok"]) for r in runs]), 4),
            "ui02_refine_ok_rate": round(_mean([float(r["metrics"]["ui02_refine_ok"]) for r in runs]), 4),
            "comfy_scene_arch_rate": round(_mean([float(r["metrics"]["comfy_scene_arch_ok"]) for r in runs]), 4),
            "comfy_npc_expr_rate": round(_mean([float(r["metrics"]["comfy_npc_expr_ok"]) for r in runs]), 4),
            "tts_prosody_rate": round(_mean([float(r["metrics"]["tts_prosody_ok"]) for r in runs]), 4),
            "bgm_switches_10t_mean": round(_mean([float(r["metrics"]["bgm_switches_10t"]) for r in runs]), 3),
            "sfx_abstract_silence_rate": round(_mean([float(r["metrics"]["sfx_abstract_silence_rate"]) for r in runs]), 4),
            "elapsed_ms_mean": round(_mean([float(r["metrics"]["elapsed_ms"]) for r in runs]), 3),
            "reference_sha256": ref_runs[0].get("determinism_sha256", ""),
        }
        for pid, items in sorted(by_probe.items()):
            probe_health[pid] = {
                "runs": len(items),
                "blind_anonymization_rate": audit02_macro_health["blind_anonymization_rate"],
                "sfx_abstract_silence_rate": audit02_macro_health["sfx_abstract_silence_rate"],
                "seam_run_rate": round(sum(1 for x in items if x["metrics"]["is_seam_run"]) / len(items), 4),
            }
    elif is_lazy:
        def _lstats(vals: list[float]) -> dict[str, float]:
            return {
                "mean": round(_mean(vals), 4),
                "p05": round(_quantile(vals, 0.05), 4),
                "p95": round(_quantile(vals, 0.95), 4),
            }

        ref_runs = [r for r in runs if r.get("is_reference")] or runs
        lazy_macro_health = {
            "pool_conservation_rate": round(_mean([float(r["metrics"]["pool_conservation_ok"]) for r in runs]), 4),
            "ephemeral_zero_decrement_rate": round(_mean([float(r["metrics"]["ephemeral_zero_decrement_ok"]) for r in runs]), 4),
            "dormant_zero_compute_rate": round(_mean([float(r["metrics"]["dormant_zero_compute_ok"]) for r in runs]), 4),
            "sfx_silence_compliance_rate": round(_mean([float(r["metrics"]["sfx_silence_compliance"]) for r in runs]), 4),
            "wake_rate": _lstats([float(r["metrics"]["wake_rate"]) for r in runs]),
            "catchup_mean_weight_drift": _lstats([float(r["metrics"]["catchup_mean_weight_drift"]) for r in runs]),
            "catchup_alignment_delta": _lstats([float(r["metrics"]["catchup_alignment_delta"]) for r in runs]),
            "strained_edge_rate": _lstats([float(r["metrics"]["strained_edge_rate"]) for r in runs]),
            "crowd_mobilized_ratio": _lstats([float(r["metrics"]["crowd_mobilized_ratio"]) for r in runs]),
            "max_encart_tokens": _lstats([float(r["metrics"]["max_encart_tokens"]) for r in runs]),
            "no_edge_wake_rate": round(_mean([float(r["metrics"].get("no_edge_wake_triggered", 0.0)) for r in runs]), 4),
            "epistemic_rag_diff_rate": round(_mean([float(r["metrics"].get("epistemic_rag_differentiated", 1.0)) for r in runs]), 4),
            "elapsed_ms": _lstats([float(r["metrics"]["elapsed_ms"]) for r in runs]),
            "reference_sha256": ref_runs[0].get("determinism_sha256", ""),
        }
        for pid, items in sorted(by_probe.items()):
            probe_health[pid] = {
                "runs": len(items),
                "wake_rate": round(_mean([x["metrics"]["wake_rate"] for x in items]), 4),
                "catchup_mean_weight_drift": round(_mean([x["metrics"]["catchup_mean_weight_drift"] for x in items]), 4),
                "catchup_alignment_delta": round(_mean([x["metrics"]["catchup_alignment_delta"] for x in items]), 4),
                "pool_conservation_rate": round(_mean([x["metrics"]["pool_conservation_ok"] for x in items]), 4),
                "sfx_silence_compliance_rate": round(_mean([x["metrics"]["sfx_silence_compliance"] for x in items]), 4),
                "seam_run_rate": round(sum(1 for x in items if x["metrics"]["is_seam_run"]) / len(items), 4),
            }
    elif is_civ:
        def _stats(vals: list[float]) -> dict[str, float]:
            return {
                "mean": round(_mean(vals), 4),
                "p05": round(_quantile(vals, 0.05), 4),
                "p95": round(_quantile(vals, 0.95), 4),
            }

        ref_runs = [r for r in runs if r.get("is_reference")] or runs
        gen_buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in ref_runs:
            for snap in r.get("generation_snapshots") or []:
                gen_buckets[int(snap["generation"])].append(snap)

        per_gen_summary: list[dict[str, Any]] = []
        for g in sorted(gen_buckets.keys()):
            snaps = gen_buckets[g]
            per_gen_summary.append(
                {
                    "generation": g,
                    "entropy_narrative": round(_mean([s["grid_entropy_narrative"] for s in snaps]), 4),
                    "entropy_social": round(_mean([s["grid_entropy_social"] for s in snaps]), 4),
                    "entropy_alignment": round(_mean([s["grid_entropy_alignment"] for s in snaps]), 4),
                    "weight_variance": round(_mean([s["mean_weight_variance"] for s in snaps]), 5),
                    "weight_drift": round(_mean([s["mean_weight_drift"] for s in snaps]), 4),
                    "alignment_flips_mean": round(_mean([s["alignment_flips_in_gen"] for s in snaps]), 3),
                    "bifurcations_mean": round(_mean([s["bifurcations_in_gen"] for s in snaps]), 3),
                    "milestones_mean": round(_mean([s["milestones_in_gen"] for s in snaps]), 3),
                    "duplicate_consecutive_rate": round(_mean([s["duplicate_consecutive_rate"] for s in snaps]), 4),
                }
            )

        sample_run = ref_runs[0]
        civ_macro_health = {
            "duplicate_consecutive_rate": _stats([float(r["metrics"]["duplicate_consecutive_rate"]) for r in runs]),
            "mean_grid_entropy": _stats([float(r["metrics"]["mean_grid_entropy"]) for r in runs]),
            "grid_entropy_narrative": _stats([float(r["metrics"]["grid_entropy_narrative"]) for r in runs]),
            "grid_entropy_social": _stats([float(r["metrics"]["grid_entropy_social"]) for r in runs]),
            "grid_entropy_alignment": _stats([float(r["metrics"]["grid_entropy_alignment"]) for r in runs]),
            "role_entropy": _stats([float(r["metrics"]["role_entropy"]) for r in runs]),
            "final_weight_variance": _stats([float(r["metrics"]["final_weight_variance"]) for r in runs]),
            "mean_weight_drift": _stats([float(r["metrics"]["mean_weight_drift"]) for r in runs]),
            "alignment_flip_rate": _stats([float(r["metrics"]["alignment_flip_rate"]) for r in runs]),
            "milestone_density": _stats([float(r["metrics"]["milestone_density"]) for r in runs]),
            "epistemic_bifurcation_rate": _stats([float(r["metrics"]["epistemic_bifurcation_rate"]) for r in runs]),
            "elapsed_ms": _stats([float(r["metrics"]["elapsed_ms"]) for r in runs]),
            "per_generation": per_gen_summary,
            "sample_chronicles": sample_run.get("sample_chronicles", []),
            "sample_lineages": sample_run.get("sample_lineages", []),
            "reference_sha256": sample_run.get("determinism_sha256", ""),
        }
        for pid, items in sorted(by_probe.items()):
            probe_health[pid] = {
                "runs": len(items),
                "mean_grid_entropy": round(_mean([x["metrics"]["mean_grid_entropy"] for x in items]), 4),
                "mean_weight_drift": round(_mean([x["metrics"]["mean_weight_drift"] for x in items]), 4),
                "final_weight_variance": round(_mean([x["metrics"]["final_weight_variance"] for x in items]), 5),
                "alignment_flip_rate": round(_mean([x["metrics"]["alignment_flip_rate"] for x in items]), 4),
                "milestone_density": round(_mean([x["metrics"]["milestone_density"] for x in items]), 4),
                "epistemic_bifurcation_rate": round(_mean([x["metrics"]["epistemic_bifurcation_rate"] for x in items]), 4),
                "duplicate_consecutive_rate": round(_mean([x["metrics"]["duplicate_consecutive_rate"] for x in items]), 4),
                "seam_run_rate": round(sum(1 for x in items if x["metrics"]["is_seam_run"]) / len(items), 4),
            }
    else:
        for pid, items in sorted(by_probe.items()):
            i_effs = [x["metrics"]["mean_i_eff"] for x in items]
            d_thetas = [x["metrics"]["mean_delta_theta"] for x in items]
            parallaxes = [x["metrics"]["max_delta_parallax"] for x in items]
            k_dist: dict[str, int] = defaultdict(int)
            for x in items:
                for k_val in x["metrics"].get("k_sequence", []):
                    k_dist[str(k_val)] += 1
            probe_health[pid] = {
                "runs": len(items),
                "mean_i_eff": round(_mean(i_effs), 4),
                "p05_i_eff": round(_quantile(i_effs, 0.05), 4),
                "p95_i_eff": round(_quantile(i_effs, 0.95), 4),
                "mean_delta_theta": round(_mean(d_thetas), 4),
                "p05_delta_theta": round(_quantile(d_thetas, 0.05), 4),
                "p95_delta_theta": round(_quantile(d_thetas, 0.95), 4),
                "mean_max_parallax": round(_mean(parallaxes), 4),
                "framing_flip_rate": round(sum(1 for x in items if x["metrics"]["framing_flip_and_regret"]) / len(items), 4),
                "hot_dissonance_rate": round(sum(1 for x in items if x["metrics"]["any_hot_dissonance"]) / len(items), 4),
                "lying_rate": round(sum(1 for x in items if x["metrics"]["any_lying"]) / len(items), 4),
                "k_shift_rate": round(sum(1 for x in items if x["metrics"]["k_changed"]) / len(items), 4),
                "seam_run_rate": round(sum(1 for x in items if x["metrics"]["is_seam_run"]) / len(items), 4),
                "k_distribution": dict(sorted(k_dist.items())),
            }

    total = len(runs)
    flagged_count = sum(1 for r in runs if r.get("triage_bucket") == "flagged")
    seam_count = sum(1 for r in runs if r.get("metrics", {}).get("is_seam_run"))

    label_counts: dict[str, int] = defaultdict(int)
    for info in ofat_summary.values():
        label_counts[info["label"]] += 1

    # Détection automatique de points d'attention numériques
    anomalies: list[str] = []
    for hp_name, info in ofat_summary.items():
        if info["label"] == "CANDIDAT_GEL":
            anomalies.append(
                f"{hp_name}: classé CANDIDAT_GEL (effet moyen={info['mean_abs_effect']}, bascules={info['any_regime_flip_rate']:.1%}) — geler si confirmé, ne pas supprimer."
            )
        elif info["any_regime_flip_rate"] > 0.80:
            anomalies.append(
                f"{hp_name}: taux de bascule de régime très élevé ({info['any_regime_flip_rate']:.1%} > 80 %) — plage de balayage potentiellement trop large."
            )
    if is_exocortex and exocortex_macro_health is not None:
        cc_info = exocortex_macro_health["context_compiler"]
        if cc_info["hidden_contradiction_detection_rate"] < 0.90:
            anomalies.append("EXOCORTEX: taux de détection de contradiction cachée < 90 %.")
        if cc_info["seam_hold_rate"] < 1.0:
            anomalies.append("EXOCORTEX: suspension de clôture incomplète en zone de couture.")
        if cc_info["max_latency_ms"] > 50.0:
            anomalies.append(f"EXOCORTEX: latence CPU > 50 ms ({cc_info['max_latency_ms']} ms).")
    elif is_audit02 and audit02_macro_health is not None:
        if audit02_macro_health["blind_anonymization_rate"] < 1.0:
            anomalies.append("AUDIT-02: fuite d'anonymisation détectée dans le paquet Blind A/B.")
        if audit02_macro_health["sfx_abstract_silence_rate"] < 1.0:
            anomalies.append("AUDIT-02: violation de la discipline silence SFX par défaut.")
    elif is_lazy and lazy_macro_health is not None:
        if lazy_macro_health["pool_conservation_rate"] < 1.0:
            anomalies.append("LAZY-01: rupture de conservation des effectifs entiers détectée.")
        if lazy_macro_health["dormant_zero_compute_rate"] < 1.0:
            anomalies.append("LAZY-01: calcul par tour mort détecté sur des PNJ dormants.")
        if lazy_macro_health["sfx_silence_compliance_rate"] < 1.0:
            anomalies.append("SFX-01: violation de la règle du silence par défaut.")
    elif is_civ and civ_macro_health is not None:
        if civ_macro_health["mean_grid_entropy"]["mean"] < 0.55:
            anomalies.append(f"CIV-01: entropie moyenne des grilles trop basse ({civ_macro_health['mean_grid_entropy']['mean']}).")
        if civ_macro_health["milestone_density"]["mean"] <= 0.02 or civ_macro_health["milestone_density"]["mean"] >= 0.95:
            anomalies.append(f"CIV-01: densité de jalons extrême ({civ_macro_health['milestone_density']['mean']:.1%}).")
        if civ_macro_health["alignment_flip_rate"]["mean"] > 0.25:
            anomalies.append(f"CIV-01: dérive d'alignement trop erratique ({civ_macro_health['alignment_flip_rate']['mean']:.1%}).")
    else:
        for pid, ph in probe_health.items():
            if ph["p95_i_eff"] >= 0.98 or ph["p05_i_eff"] <= 0.02:
                anomalies.append(
                    f"Sonde {pid}: saturation de I_eff détectée (p05={ph['p05_i_eff']}, p95={ph['p95_i_eff']})."
                )

    # Empreinte déterministe CRN SHA-256 de la campagne (indépendante de l'horodatage / temps d'exécution)
    _VOLATILE_KEYS = {"elapsed_ms", "mean_latency_ms", "max_latency_ms"}
    det_rows = sorted(
        (
            str(r.get("run_id", "")),
            {k: v for k, v in (r.get("metrics") or {}).items() if k not in _VOLATILE_KEYS},
        )
        for r in runs
    )
    determinism_sha256 = hashlib.sha256(
        json.dumps(det_rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    result_payload: dict[str, Any] = {
        "audit_id": audit_id or (runs[0]["audit_id"] if runs else "unknown"),
        "audit_kind": (
            "exocortex_topology"
            if is_exocortex
            else (
                "audit02_suite"
                if is_audit02
                else ("lazy_lifecycle" if is_lazy else ("civ_simulation" if is_civ else "cognitive_probes"))
            )
        ),
        "schema_version": "v2.0.0-summary-1",
        "determinism_sha256": determinism_sha256,
        "campaign_health": {
            "total_runs": total,
            "passed_runs": total - flagged_count,
            "flagged_runs": flagged_count,
            "mechanical_flag_rate": round(flagged_count / total, 4) if total else 0.0,
            "seam_runs": seam_count,
            "seam_run_rate": round(seam_count / total, 4) if total else 0.0,
            "unique_seeds": sorted({int(r["seed"]) for r in runs}),
            "probes": sorted(by_probe.keys()),
            "label_counts": dict(label_counts),
            "lhs_runs": len(lhs_runs),
        },
        "hyperparams_ofat": ofat_summary,
        "pairwise_2d": pairwise_2d_summary,
        "ablations": ablation_summary,
        "probe_health": probe_health,
        "golden_set": golden_set_report,
        "numeric_anomalies": anomalies,
    }
    if civ_macro_health is not None:
        result_payload["civ_macro_health"] = civ_macro_health
    if lazy_macro_health is not None:
        result_payload["lazy_macro_health"] = lazy_macro_health
    if audit02_macro_health is not None:
        result_payload["audit02_macro_health"] = audit02_macro_health
    if exocortex_macro_health is not None:
        result_payload["exocortex_macro_health"] = exocortex_macro_health
    return result_payload


def aggregate_campaign_dir(
    campaign_dir: Path | str,
    *,
    golden_set_report: dict[str, Any] | None = None,
    max_seam_sample: int = 40,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Agrège `runs.jsonl` dans un dossier de campagne et écrit `summary.json` + `seam_cases_sample.jsonl`."""
    cdir = Path(campaign_dir)
    runs = load_runs_jsonl(cdir / "runs.jsonl")
    summary = aggregate_runs(runs, audit_id=cdir.name, golden_set_report=golden_set_report)
    (cdir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    seam_cases = extract_seam_cases_sample(runs, max_cases=max_seam_sample)
    with (cdir / "seam_cases_sample.jsonl").open("w", encoding="utf-8") as fh:
        for item in seam_cases:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    return summary, seam_cases
