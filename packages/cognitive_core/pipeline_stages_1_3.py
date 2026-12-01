"""Pipeline Cognitif CPU — Étages 1 à 3 (TAX-01.3).

- Étage 1 : Projection signée dans l'espace 1024D (`bge-m3` CPU), conservation stricte du signe.
- Étage 2 : Intelligence située I_eff(x, T), mapping vers `CognitiveRegime` (System 1 / System 2)
  et injection du bruit perceptif gaussien seedé epsilon_I.
- Étage 3 : Mémoire de travail `ActiveSubspace` S(T) = Top_K(w_k * |s_k| * (1 - f_k)) et angles morts.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

from packages.cognitive_core.bipolar_projection import (
    clamp_precomputed_projection,
    project_axis_value,
)
from packages.cognitive_core.embedding_interface import EmbeddingProvider
from packages.cognitive_core.isomorphism import enforce_halford_k
from packages.schemas.cognitive import (
    ActiveAxisEntry,
    CognitiveModuleSwitches,
    CognitiveRegime,
    EntityCognitiveState,
    SimulationHyperparams,
)
from packages.schemas.taxonomy import get_coordinate


@dataclass(frozen=True)
class Stages1To3Output:
    raw_projections: dict[str, float]
    perceived_projections: dict[str, float]
    noise_deltas: dict[str, float]
    activations: dict[str, float]
    blind_spots: list[str]
    regime: CognitiveRegime
    active_subspace: list[ActiveAxisEntry]


def axis_embedding_text(coord_id: str, anchor_phrase: str) -> str:
    """Texte sémantique encodé par bge-m3 pour un axe (sans fuite d'identifiant technique)."""
    spec = get_coordinate(coord_id)
    return f"{spec.row_label} — {spec.col_label} : {anchor_phrase}. {spec.semantic_domain}"


def compute_raw_projections(
    state: EntityCognitiveState,
    input_text: str,
    embedder: EmbeddingProvider,
    *,
    signed_projection: bool = True,
    bipolar_gain_kappa: float = 3.1,
    precomputed_projections: dict[str, float] | None = None,
) -> dict[str, float]:
    """Étage 1 : projection signée bipolaire dans [-1, +1] (0 Mo VRAM, CPU pur).

    Formule différentielle :
        s_k^brut = clip(kappa * (cos(x, e_k^+) - cos(x, e_k^-)), -1.0, +1.0)
    qui neutralise le biais positif de proximité thématique des embeddings denses (`bge-m3`).
    """
    if precomputed_projections is not None:
        raw = {
            axis.coord_id: clamp_precomputed_projection(axis, precomputed_projections.get(axis.coord_id, 0.0))
            for axis in state.axes
        }
    else:
        pos_texts = [a.anchor_phrase for a in state.axes]
        neg_texts = [a.anchor_neg or get_coordinate(a.coord_id).default_anchor_neg for a in state.axes]
        n_axes = len(state.axes)
        vectors = embedder.embed([input_text, *pos_texts, *neg_texts])
        v_x = vectors[0]
        raw = {}
        for idx, axis in enumerate(state.axes):
            cos_pos = float(np.dot(v_x, vectors[1 + idx]))
            cos_neg = float(np.dot(v_x, vectors[1 + n_axes + idx]))
            raw[axis.coord_id] = project_axis_value(
                axis,
                cos_pos,
                cos_neg,
                bipolar_gain_kappa=bipolar_gain_kappa,
            )

    if not signed_projection:
        # Mode d'ablation : écrase les oppositions négatives en 0 (reproduit l'ancien max(0, s_k)).
        return {cid: max(0.0, val) for cid, val in raw.items()}
    return raw


def compute_situated_intelligence(
    state: EntityCognitiveState,
    raw_projections: dict[str, float],
    hp: SimulationHyperparams,
    *,
    stake_cost: float = 0.0,
    extra_cognitive_charge: float = 0.0,
    situated_intelligence_enabled: bool = True,
) -> CognitiveRegime:
    """Étage 2 : calcule I_eff(x, T) sur le Top-3 (limite de Halford) et mappe vers CognitiveRegime."""
    # Résolution calculée sur les Top-3 axes triés par w_k * rho_k * |s_k^brut|
    # afin qu'un stimulus pertinent dans le domaine ne soit pas dilué par les axes orthogonaux.
    top_axes = sorted(
        state.axes,
        key=lambda a: (-(a.weight * a.density * abs(raw_projections[a.coord_id])), a.coord_id),
    )[:3]
    denom = sum(a.weight * a.density for a in top_axes)
    if denom > 1e-12:
        resolution = sum(a.weight * a.density * abs(raw_projections[a.coord_id]) for a in top_axes) / denom
    else:
        resolution = 0.0
    resolution = float(np.clip(resolution, 0.0, 1.0))

    # Charge cognitive agrégée : mensonge + dissonance + choc d'actualisation + pression de l'enjeu
    cognitive_charge = max(
        0.0,
        state.lying_friction
        + state.dissonance_load
        + state.update_shock_load
        + max(0.0, extra_cognitive_charge)
        + 0.5 * max(0.0, stake_cost),
    )

    if not situated_intelligence_enabled:
        # Mode d'ablation : régime neutre figé (K=2, bruit nul, budget thinking nominal)
        return CognitiveRegime(
            band="medium",
            i_eff=round(state.base_intelligence, 6),
            resolution_integral=round(resolution, 6),
            cognitive_charge=round(cognitive_charge, 6),
            k=2,
            parallax_enabled=True,
            rag_top_k=3,
            history_turns=5,
            noise_sigma=0.0,
            effective_projection_threshold=hp.projection_threshold,
            thinking_budget=hp.thinking_budget_bounds[1],
            max_tokens=320,
            max_temperature=0.85,
        )

    alpha_i = hp.intelligence_floor_alpha
    beta_i = hp.cognitive_load_beta
    i_eff_raw = state.base_intelligence * (alpha_i + (1.0 - alpha_i) * resolution) - beta_i * cognitive_charge
    i_eff = float(np.clip(i_eff_raw, 0.0, 1.0))

    low_th, high_th = hp.intelligence_thresholds
    b_low, b_mid, b_high = hp.thinking_budget_bounds
    amplification = hp.cognitive_mode == "AMPLIFICATION"

    if i_eff < low_th:
        # Régime Bas : System 1 réflexe, tunnel mono-axe K=1, parallaxe coupée
        return CognitiveRegime(
            band="low",
            i_eff=round(i_eff, 6),
            resolution_integral=round(resolution, 6),
            cognitive_charge=round(cognitive_charge, 6),
            k=enforce_halford_k(1),
            parallax_enabled=False,
            rag_top_k=1,
            history_turns=2,
            noise_sigma=0.0 if amplification else hp.perceptual_noise_sigma,
            effective_projection_threshold=min(0.95, hp.projection_threshold * 1.35),
            thinking_budget=b_low,
            max_tokens=260,
            max_temperature=0.85,
        )
    if i_eff <= high_th:
        # Régime Moyen : contraste binaire K=2, bruit réduit (~sigma/3), thinking intermédiaire (>= 80 tok pour gemma-4)
        frac = (i_eff - low_th) / max(1e-6, (high_th - low_th))
        mid_min = max(b_low, int(round(b_mid * 0.65)))
        thinking = int(round(mid_min + frac * (b_mid - mid_min)))
        return CognitiveRegime(
            band="medium",
            i_eff=round(i_eff, 6),
            resolution_integral=round(resolution, 6),
            cognitive_charge=round(cognitive_charge, 6),
            k=enforce_halford_k(2),
            parallax_enabled=True,
            rag_top_k=3,
            history_turns=5,
            noise_sigma=0.0 if amplification else round(hp.perceptual_noise_sigma / 3.0, 6),
            effective_projection_threshold=hp.projection_threshold,
            thinking_budget=thinking,
            max_tokens=320,
            max_temperature=0.85,
        )

    # Régime Élevé : System 2, triangulation K=3, parallaxe complète, bruit nul
    frac = (i_eff - high_th) / max(1e-6, (1.0 - high_th))
    high_min = max(b_mid, b_high // 2)
    thinking = int(round(high_min + frac * (b_high - high_min)))
    return CognitiveRegime(
        band="high",
        i_eff=round(i_eff, 6),
        resolution_integral=round(resolution, 6),
        cognitive_charge=round(cognitive_charge, 6),
        k=enforce_halford_k(3),
        parallax_enabled=True,
        rag_top_k=6,
        history_turns=10,
        noise_sigma=0.0,
        effective_projection_threshold=max(0.05, hp.projection_threshold * 0.85),
        thinking_budget=thinking,
        max_tokens=380,
        max_temperature=0.85,
    )


def inject_perceptual_noise(
    state: EntityCognitiveState,
    raw_projections: dict[str, float],
    noise_sigma: float,
    seed: int,
) -> tuple[dict[str, float], dict[str, float]]:
    """Injecte epsilon_{I,k} ~ N(0, sigma^2) via une instance Random(seed) isolée."""
    if noise_sigma <= 0.0:
        return dict(raw_projections), {a.coord_id: 0.0 for a in state.axes}

    rng = random.Random(seed)
    perceived: dict[str, float] = {}
    deltas: dict[str, float] = {}
    for axis in state.axes:
        cid = axis.coord_id
        eps = rng.gauss(0.0, noise_sigma)
        low_bound = 0.0 if axis.polarity_mode == "UNIDIRECTIONAL" else -1.0
        val = float(np.clip(raw_projections[cid] + eps, low_bound, 1.0))
        perceived[cid] = round(val, 6)
        deltas[cid] = round(val - raw_projections[cid], 6)
    return perceived, deltas


def extract_active_subspace(
    state: EntityCognitiveState,
    raw_projections: dict[str, float],
    perceived_projections: dict[str, float],
    noise_deltas: dict[str, float],
    regime: CognitiveRegime,
) -> tuple[dict[str, float], list[str], list[ActiveAxisEntry]]:
    """Étage 3 : a_k = w_k * |s_k| * (1 - f_k) et S(T) = Top_K(a_k) + angles morts."""
    activations: dict[str, float] = {}
    blind_spots: list[str] = []

    for axis in state.axes:
        cid = axis.coord_id
        s_k = perceived_projections[cid]
        a_k = axis.weight * abs(s_k) * (1.0 - axis.satiety)
        activations[cid] = round(a_k, 6)
        if abs(s_k) < regime.effective_projection_threshold:
            blind_spots.append(cid)

    # Tri déterministe décroissant par activation, départage par coord_id (plafond Halford K <= 3)
    ordered = sorted(state.axes, key=lambda a: (-activations[a.coord_id], a.coord_id))
    selected = ordered[: enforce_halford_k(regime.k)]

    subspace = [
        ActiveAxisEntry(
            coord_id=a.coord_id,
            grid=a.grid,
            anchor_phrase=a.anchor_phrase,
            short_label=a.short_label or get_coordinate(a.coord_id).default_short_label,
            raw_projection=round(raw_projections[a.coord_id], 6),
            perceived_projection=round(perceived_projections[a.coord_id], 6),
            noise_delta=round(noise_deltas[a.coord_id], 6),
            activation=activations[a.coord_id],
            is_blind_spot=a.coord_id in blind_spots,
            weight=a.weight,
            density=a.density,
            satiety=a.satiety,
        )
        for a in selected
    ]
    return activations, blind_spots, subspace


def run_stages_1_to_3(
    state: EntityCognitiveState,
    input_text: str,
    embedder: EmbeddingProvider,
    hp: SimulationHyperparams,
    *,
    seed: int,
    stake_cost: float = 0.0,
    switches: CognitiveModuleSwitches | None = None,
    precomputed_projections: dict[str, float] | None = None,
) -> Stages1To3Output:
    """Exécute les Étages 1 à 3 de manière purement fonctionnelle et déterministe."""
    sw = switches or CognitiveModuleSwitches()
    raw = compute_raw_projections(
        state,
        input_text,
        embedder,
        signed_projection=sw.signed_projection,
        bipolar_gain_kappa=hp.bipolar_gain_kappa,
        precomputed_projections=precomputed_projections,
    )
    regime = compute_situated_intelligence(
        state,
        raw,
        hp,
        stake_cost=stake_cost,
        situated_intelligence_enabled=sw.situated_intelligence,
    )
    perceived, deltas = inject_perceptual_noise(state, raw, regime.noise_sigma, seed=seed)
    activations, blind_spots, subspace = extract_active_subspace(
        state, raw, perceived, deltas, regime
    )
    return Stages1To3Output(
        raw_projections={k: round(v, 6) for k, v in raw.items()},
        perceived_projections=perceived,
        noise_deltas=deltas,
        activations=activations,
        blind_spots=blind_spots,
        regime=regime,
        active_subspace=subspace,
    )
