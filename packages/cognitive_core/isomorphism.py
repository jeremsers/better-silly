"""Signature Topologique & Transfert par Isomorphisme (Plafond Halford K <= 3) — COG-01.3.

Produit une `TopologicalSignature` normalisée et strictement agnostique du vocabulaire
métier (aucun `coord_id`, aucun texte d'ancre, aucun nom d'entité) et fournit un
comparateur de similarité isomorphe inter-domaines dans `[0.0, 1.0]`.
"""

from __future__ import annotations

from typing import Literal

from packages.schemas.cognitive import (
    ActiveAxisEntry,
    BinaryGateResult,
    CognitiveRegime,
    DualIntegralResult,
    ParallaxResult,
    TopologicalSignature,
)

HALFORD_MAX_K = 3


def enforce_halford_k(k: int) -> Literal[1, 2, 3]:
    """Garantit le plafond relationnel de Halford K in {1, 2, 3} sur toute la chaîne."""
    clamped = max(1, min(HALFORD_MAX_K, int(k)))
    if clamped == 1:
        return 1
    if clamped == 2:
        return 2
    return 3


def _axis_polarity(entry: ActiveAxisEntry, threshold: float) -> Literal["+", "-", "0"]:
    val = entry.perceived_projection
    if abs(val) < threshold or entry.is_blind_spot:
        return "0"
    return "+" if val > 0.0 else "-"


def _dissonance_product_sign(dual: DualIntegralResult, eps: float = 1e-6) -> Literal[-1, 0, 1]:
    prod = dual.j_active * dual.j_global
    if prod > eps:
        return 1
    if prod < -eps:
        return -1
    return 0


def build_topological_signature(
    active_subspace: list[ActiveAxisEntry],
    regime: CognitiveRegime,
    dual: DualIntegralResult,
    gate: BinaryGateResult,
    parallax: ParallaxResult,
) -> TopologicalSignature:
    """Construit la signature topologique agnostique du lexique à l'Étage 6."""
    k_active = enforce_halford_k(regime.k)
    bounded_subspace = active_subspace[:k_active]
    threshold = regime.effective_projection_threshold
    polarities = [_axis_polarity(entry, threshold) for entry in bounded_subspace]
    return TopologicalSignature(
        k_active=k_active,
        polarities=polarities,
        dissonance_product_sign=_dissonance_product_sign(dual),
        hot_dissonance=bool(dual.hot_dissonance),
        delta_parallax=round(max(0.0, float(parallax.delta_parallax)), 6),
        delta_theta=round(float(gate.delta_theta), 6),
        in_seam_zone=bool(gate.is_seam_zone),
    )


def _polarity_sequence_similarity(
    pol_a: list[Literal["+", "-", "0"]],
    pol_b: list[Literal["+", "-", "0"]],
) -> float:
    """Compare deux séquences ordonnées de polarités sur [0.0, 1.0]."""
    max_len = max(len(pol_a), len(pol_b))
    if max_len == 0:
        return 1.0
    score = 0.0
    for idx in range(max_len):
        if idx >= len(pol_a) or idx >= len(pol_b):
            continue
        pa, pb = pol_a[idx], pol_b[idx]
        if pa == pb:
            score += 1.0
        elif "0" in (pa, pb):
            score += 0.35
    return score / max_len


def compute_isomorphism_similarity(
    sig_a: TopologicalSignature,
    sig_b: TopologicalSignature,
) -> float:
    """Calcule la similarité structurelle isomorphe inter-domaines dans [0.0, 1.0].

    Pondération normalisée :
    - 0.32 : alignement des polarités ordonnées sur S(T)
    - 0.18 : concordance du régime relationnel Halford K
    - 0.18 : concordance du signe de J_actif * J_global
    - 0.12 : concordance de la dissonance à chaud (`hot_dissonance`)
    - 0.10 : proximité de la marge décisionnelle normalisée `delta_theta` + `in_seam_zone`
    - 0.10 : proximité du glissement de parallaxe `delta_parallax`
    """
    sim_pol = _polarity_sequence_similarity(sig_a.polarities, sig_b.polarities)
    sim_k = max(0.0, 1.0 - abs(sig_a.k_active - sig_b.k_active) / 2.0)

    if sig_a.dissonance_product_sign == sig_b.dissonance_product_sign:
        sim_sign = 1.0
    elif 0 in (sig_a.dissonance_product_sign, sig_b.dissonance_product_sign):
        sim_sign = 0.40
    else:
        sim_sign = 0.0

    sim_hot = 1.0 if sig_a.hot_dissonance == sig_b.hot_dissonance else 0.0

    same_theta_sign = (sig_a.delta_theta >= 0.0) == (sig_b.delta_theta >= 0.0)
    theta_dist = min(1.0, abs(sig_a.delta_theta - sig_b.delta_theta) / 1.0)
    seam_bonus = 1.0 if sig_a.in_seam_zone == sig_b.in_seam_zone else 0.4
    sim_theta = max(0.0, (0.65 * (1.0 - theta_dist) + 0.35 * (1.0 if same_theta_sign else 0.0)) * seam_bonus)

    parallax_dist = min(1.0, abs(sig_a.delta_parallax - sig_b.delta_parallax) / 1.0)
    sim_parallax = 1.0 - parallax_dist

    total = (
        0.32 * sim_pol
        + 0.18 * sim_k
        + 0.18 * sim_sign
        + 0.12 * sim_hot
        + 0.10 * sim_theta
        + 0.10 * sim_parallax
    )
    return round(max(0.0, min(1.0, total)), 6)
