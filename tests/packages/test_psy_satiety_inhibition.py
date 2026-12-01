"""Tests unitaires PSY-01.2 — Inhibition de la satiété face aux douleurs épistémiques (D_epist)."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import MockEmbeddingProvider
from packages.cognitive_core.pipeline_stages_4_7 import compute_epistemic_pain
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


def _make_sentinel() -> EntityCognitiveState:
    return EntityCognitiveState(
        entity_id="sentinel_pain",
        name="Sentinelle Vael",
        axes=[
            AxisState.from_coord("matiere_sanctuaire", weight=0.88, density=0.88),
            AxisState.from_coord("regle_preuve", weight=0.76, density=0.65),
            AxisState.from_coord("secret_verrou", weight=0.74, density=0.65),
            AxisState.from_coord("social_masque", weight=0.58, density=0.55),
            AxisState.from_coord("social_pacte", weight=0.78, density=0.60),
            AxisState.from_coord("social_resonance", weight=0.55, density=0.50),
            AxisState.from_coord("loyal_bon", weight=0.70, density=0.90),
        ],
        base_intelligence=0.52,
        base_threshold=0.18,
        base_lambda=0.45,
        ecological_role="pilier",
    )


def test_epistemic_pain_keeps_dense_threatened_axis_in_active_subspace_over_4_turns() -> None:
    """Sur 4 tours de menace frontale contre un axe dense (rho_k >= 0.80), l'axe critique reste dans S(T)."""
    hp_inhibited = SimulationHyperparams(
        perceptual_noise_sigma=0.0,
        satiety_impulse=0.45,
        satiety_decay=0.30,
        epistemic_pain_threshold=0.45,
        satiety_pain_inhibition=0.85,
    )
    hp_no_inhib = SimulationHyperparams(
        perceptual_noise_sigma=0.0,
        satiety_impulse=0.45,
        satiety_decay=0.30,
        epistemic_pain_threshold=0.45,
        satiety_pain_inhibition=0.0,
    )

    threat_proj = {
        "matiere_sanctuaire": -0.92,  # menace frontale sur axe dense rho=0.88
        "regle_preuve": 0.65,
        "secret_verrou": 0.62,
        "social_masque": 0.40,
        "social_pacte": 0.68,
        "social_resonance": 0.35,
        "loyal_bon": -0.20,
    }

    state_inhib = _make_sentinel()
    state_raw = _make_sentinel()
    eng_inhib = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp_inhibited)
    eng_raw = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp_no_inhib)

    present_inhib: list[bool] = []
    present_raw: list[bool] = []
    inhibited_turns = 0
    for turn in range(1, 5):
        state_inhib, tr_i = eng_inhib.process_turn(
            state_inhib,
            f"Assaut répété #{turn} contre le sanctuaire !",
            turn_index=turn,
            seed=200 + turn,
            domain="pragmatic",
            precomputed_projections=threat_proj,
        )
        state_raw, tr_r = eng_raw.process_turn(
            state_raw,
            f"Assaut répété #{turn} contre le sanctuaire !",
            turn_index=turn,
            seed=200 + turn,
            domain="pragmatic",
            precomputed_projections=threat_proj,
        )
        present_inhib.append("matiere_sanctuaire" in [e.coord_id for e in tr_i.active_subspace])
        present_raw.append("matiere_sanctuaire" in [e.coord_id for e in tr_r.active_subspace])
        assert tr_i.epistemic_pain_by_axis["matiere_sanctuaire"] > 0.55
        assert tr_i.effective_satiety_impulse is not None
        if tr_i.active_subspace[0].coord_id == "matiere_sanctuaire":
            assert tr_i.effective_satiety_impulse < hp_inhibited.satiety_impulse * 0.55
            inhibited_turns += 1

    # Avec inhibition active, l'axe critique dense reste dans S(T) sur les 4 tours consécutifs
    assert inhibited_turns >= 2
    assert present_inhib == [True, True, True, True]
    # Sans inhibition, la satiété finit par évincer l'axe critique hors de S(T)
    assert False in present_raw
    assert state_inhib.axis_by_id("matiere_sanctuaire").satiety < state_raw.axis_by_id("matiere_sanctuaire").satiety


def test_benign_exchange_preserves_v200_satiety_rotation_and_parallax() -> None:
    """Sur un échange bénin (D_epist == 0), la rotation de satiété et la parallaxe v2.0.0 sont inchangées."""
    hp_default = SimulationHyperparams(perceptual_noise_sigma=0.0, satiety_pain_inhibition=0.85)
    hp_zero = SimulationHyperparams(perceptual_noise_sigma=0.0, satiety_pain_inhibition=0.0)

    benign_proj = {
        "matiere_sanctuaire": 0.72,
        "regle_preuve": 0.65,
        "secret_verrou": 0.60,
        "social_masque": 0.25,
        "social_pacte": 0.68,
        "social_resonance": 0.45,
        "loyal_bon": 0.30,
    }

    s_def = _make_sentinel()
    s_zero = _make_sentinel()
    e_def = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp_default)
    e_zero = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp_zero)

    for turn in range(1, 4):
        s_def, tr_def = e_def.process_turn(
            s_def,
            f"Discussion commerciale sereine tour {turn}.",
            turn_index=turn,
            seed=300 + turn,
            target_id="marchand_sol",
            precomputed_projections=benign_proj,
        )
        s_zero, tr_zero = e_zero.process_turn(
            s_zero,
            f"Discussion commerciale sereine tour {turn}.",
            turn_index=turn,
            seed=300 + turn,
            target_id="marchand_sol",
            precomputed_projections=benign_proj,
        )
        assert tr_def.epistemic_pain_by_axis == {a.coord_id: 0.0 for a in s_def.axes}
        assert tr_def.effective_satiety_impulse == hp_default.satiety_impulse
        assert [e.coord_id for e in tr_def.active_subspace] == [e.coord_id for e in tr_zero.active_subspace]
        assert tr_def.parallax.delta_parallax == tr_zero.parallax.delta_parallax
        assert s_def.axis_by_id("matiere_sanctuaire").satiety == s_zero.axis_by_id("matiere_sanctuaire").satiety


def test_hot_dissonance_reinforces_epistemic_pain() -> None:
    """Une dissonance à chaud renforce D_epist sur un axe dense opposé."""
    hp = SimulationHyperparams(epistemic_pain_threshold=0.45)
    axis = AxisState.from_coord("secret_verrou", weight=0.80, density=0.75)
    pain_calm = compute_epistemic_pain(axis, -0.70, hp, hot_dissonance=False)
    pain_hot = compute_epistemic_pain(axis, -0.70, hp, hot_dissonance=True)
    assert pain_calm > 0.0
    assert pain_hot > pain_calm
