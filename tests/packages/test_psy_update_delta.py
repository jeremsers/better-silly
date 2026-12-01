"""Tests unitaires PSY-01.1 — Dérivée d'actualisation émotionnelle (Delta_act)."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import MockEmbeddingProvider
from packages.cognitive_core.transmission import (
    LatentTransmissionProjector,
    contains_technical_leak,
    estimate_tokens,
)
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


def _make_npc(*, entity_id: str, expected_j: float | None) -> EntityCognitiveState:
    ema = {"emissaire_valen": expected_j} if expected_j is not None else {}
    return EntityCognitiveState(
        entity_id=entity_id,
        name="Capitaine Orlan",
        axes=[
            AxisState.from_coord("matiere_sanctuaire", weight=0.78, density=0.70),
            AxisState.from_coord("regle_preuve", weight=0.80, density=0.75),
            AxisState.from_coord("secret_verrou", weight=0.72, density=0.72),
            AxisState.from_coord("social_masque", weight=0.58, density=0.60),
            AxisState.from_coord("social_pacte", weight=0.82, density=0.76),
            AxisState.from_coord("social_resonance", weight=0.74, density=0.68),
            AxisState.from_coord("loyal_bon", weight=0.75, density=0.90),
        ],
        base_intelligence=0.62,
        base_threshold=0.18,
        base_lambda=0.45,
        ecological_role="pilier",
        faction="ordre_du_sceau",
        historical_scars=["siège de la Porte Nord"],
        target_expectation_ema=ema,
    )


def test_trusting_npc_suffers_higher_shock_and_lower_ieff_than_suspicious_npc() -> None:
    """Sur une même entrée négative, un PNJ confiant (J_exp > 0) subit un choc supérieur à un PNJ méfiant (J_exp < 0)."""
    hp = SimulationHyperparams(perceptual_noise_sigma=0.0, expectation_ema_alpha=0.35, update_shock_threshold=0.25)
    engine = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp)

    trusting = _make_npc(entity_id="orlan_trust", expected_j=0.55)
    suspicious = _make_npc(entity_id="orlan_susp", expected_j=-0.50)

    # Snapshot pour vérifier l'immuabilité P53
    trusting_before_json = trusting.model_dump_json()

    betrayal_proj = {
        "matiere_sanctuaire": -0.55,
        "regle_preuve": -0.60,
        "secret_verrou": -0.65,
        "social_masque": -0.35,
        "social_pacte": -0.75,
        "social_resonance": -0.70,
        "loyal_bon": -0.60,
    }

    next_trust, trace_trust = engine.process_turn(
        trusting,
        "L'émissaire rompt le pacte et livre les plans de la porte nord.",
        seed=101,
        target_id="emissaire_valen",
        domain="relational",
        precomputed_projections=betrayal_proj,
    )
    next_susp, trace_susp = engine.process_turn(
        suspicious,
        "L'émissaire rompt le pacte et livre les plans de la porte nord.",
        seed=101,
        target_id="emissaire_valen",
        domain="relational",
        precomputed_projections=betrayal_proj,
    )

    # Immuabilité stricte P53
    assert trusting.model_dump_json() == trusting_before_json

    assert trace_trust.update_delta is not None
    assert trace_susp.update_delta is not None
    assert trace_trust.update_delta.shock_kind == "negative_shock"
    assert trace_susp.update_delta.shock_kind == "none"

    # Le PNJ confiant subit une hausse de charge cognitive et une baisse d'I_eff nettement supérieures
    assert trace_trust.regime.cognitive_charge > trace_susp.regime.cognitive_charge + 0.30
    assert trace_trust.regime.i_eff < trace_susp.regime.i_eff - 0.08
    assert trace_trust.dual_integral.lambda_eff > trace_susp.dual_integral.lambda_eff

    # L'attente glissante EMA est mise à jour sur le nouvel état sans jamais muter l'ancien
    assert next_trust.target_expectation_ema["emissaire_valen"] < 0.55
    assert next_trust.update_shock_load > 0.0
    assert next_susp.update_shock_load == 0.0

    # Transmission : zéro décimale, zéro fuite technique, marqueur qualitatif présent
    assert contains_technical_leak(trace_trust.transmission_block) == []
    assert "choc" in trace_trust.transmission_block.lower() or "inattendu" in trace_trust.transmission_block.lower()


def test_positive_surprise_relieves_theta_eff_without_rewriting_weights_immediately() -> None:
    """Si Delta_act > +tau_shock, theta_eff s'allège temporairement sans réécrire brutalement w_k."""
    hp = SimulationHyperparams(perceptual_noise_sigma=0.0, update_shock_threshold=0.25)
    engine = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp)

    suspicious = _make_npc(entity_id="orlan_susp_open", expected_j=-0.60)
    neutral = _make_npc(entity_id="orlan_neutral_open", expected_j=0.35)

    goodwill_proj = {
        "matiere_sanctuaire": 0.45,
        "regle_preuve": 0.40,
        "secret_verrou": 0.35,
        "social_masque": 0.20,
        "social_pacte": 0.55,
        "social_resonance": 0.50,
        "loyal_bon": 0.45,
    }

    next_susp, trace_susp = engine.process_turn(
        suspicious,
        "L'émissaire restitue spontanément les sceaux volés sans contrepartie.",
        seed=55,
        target_id="emissaire_valen",
        domain="relational",
        precomputed_projections=goodwill_proj,
    )
    _, trace_neutral = engine.process_turn(
        neutral,
        "L'émissaire restitue spontanément les sceaux volés sans contrepartie.",
        seed=55,
        target_id="emissaire_valen",
        domain="relational",
        precomputed_projections=goodwill_proj,
    )

    assert trace_susp.update_delta is not None
    assert trace_susp.update_delta.shock_kind == "positive_surprise"
    assert trace_susp.update_delta.theta_relief > 0.0
    assert trace_susp.binary_gate.theta_eff < trace_neutral.binary_gate.theta_eff
    # Les poids w_k ne sautent pas brutalement (évolution bornée par weight_lr)
    for old_a, new_a in zip(suspicious.axes, next_susp.axes):
        assert abs(new_a.weight - old_a.weight) <= 0.08
    assert contains_technical_leak(trace_susp.transmission_block) == []


def test_level1_dormant_encart_strictly_within_40_tokens() -> None:
    """L'encart Niveau 1 respecte strictement <= 40 tokens et 0 décimale même avec choc récent."""
    npc = _make_npc(entity_id="orlan_l1", expected_j=0.60).model_copy(
        update={
            "name": "Capitaine-Général Orlan de Val-Brume",
            "faction": "ordre_du_sceau_imperial_des_marches",
            "historical_scars": ["trahison sanglante du siège hivernal de la Porte Nord"],
            "update_shock_load": 0.45,
        }
    )
    projector = LatentTransmissionProjector()
    encart = projector.format_dormant_resonance(npc)
    assert estimate_tokens(encart) <= 40
    assert contains_technical_leak(encart) == []
