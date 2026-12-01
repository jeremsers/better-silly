"""Tests unitaires COG-01.2 — Typage explicite `BIPOLAR` vs `UNIDIRECTIONAL` et calibration `bge-m3`."""

from __future__ import annotations

from pathlib import Path

import pytest

from packages.cognitive_core.bipolar_projection import (
    project_axis_bipolar,
    project_axis_unidirectional,
    project_axis_value,
)
from packages.cognitive_core.embedding_interface import MockEmbeddingProvider
from packages.cognitive_core.pipeline_stages_1_3 import compute_raw_projections
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.memory_topology.embedding_bridge import BgeM3CpuProvider, CachedEmbeddingProvider
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


def _make_mixed_entity() -> EntityCognitiveState:
    return EntityCognitiveState(
        entity_id="npc_polarity",
        name="Vigie Kaelen",
        axes=[
            AxisState.from_coord(
                "matiere_sanctuaire",
                weight=0.85,
                density=0.75,
                anchor_phrase="incendie critique, menace immédiate et effondrement imminent des remparts",
                anchor_neg="calme absolu et sécurité totale",
                polarity_mode="UNIDIRECTIONAL",
                ambient_floor=0.45,
                kappa_uni=2.5,
            ),
            AxisState.from_coord(
                "regle_preuve",
                weight=0.80,
                density=0.75,
                anchor_phrase="vérifier les preuves tangibles et les registres authentiques",
                anchor_neg="falsifier les registres et mentir sans preuve",
                polarity_mode="BIPOLAR",
            ),
            AxisState.from_coord("secret_verrou", weight=0.65, density=0.65),
            AxisState.from_coord("social_masque", weight=0.60, density=0.60),
            AxisState.from_coord("social_pacte", weight=0.65, density=0.65),
            AxisState.from_coord("social_resonance", weight=0.55, density=0.55),
            AxisState.from_coord("loyal_bon", weight=0.70, density=0.90),
        ],
        base_intelligence=0.58,
        base_threshold=0.18,
        base_lambda=0.45,
        ecological_role="pilier",
    )


def test_unidirectional_neutral_zero_and_monotonic_no_negatives() -> None:
    """Un axe UNIDIRECTIONAL retourne 0.0 sous le plancher ambiant et croît monotonement dans [0, 1]."""
    assert project_axis_unidirectional(0.05, ambient_floor=0.20, kappa_uni=2.5) == 0.0
    assert project_axis_unidirectional(0.20, ambient_floor=0.20, kappa_uni=2.5) == 0.0
    assert project_axis_unidirectional(-0.50, ambient_floor=0.20, kappa_uni=2.5) == 0.0

    samples = [0.15, 0.25, 0.35, 0.50, 0.70, 0.95]
    values = [project_axis_unidirectional(c, ambient_floor=0.20, kappa_uni=2.5) for c in samples]
    assert all(0.0 <= v <= 1.0 for v in values)
    for a, b in zip(values, values[1:]):
        assert b >= a
    assert values[-1] == 1.0


def test_bipolar_formula_backwards_compatibility() -> None:
    """Les axes BIPOLAR conservent exactement la formule différentielle v2.0.0."""
    axis_bi = AxisState.from_coord("regle_preuve", weight=0.8, density=0.7)
    assert axis_bi.polarity_mode == "BIPOLAR"
    val_pos = project_axis_value(axis_bi, cos_pos=0.72, cos_neg=0.52, bipolar_gain_kappa=3.1)
    val_neg = project_axis_value(axis_bi, cos_pos=0.48, cos_neg=0.68, bipolar_gain_kappa=3.1)
    assert val_pos == pytest.approx(project_axis_bipolar(0.72, 0.52, bipolar_gain_kappa=3.1))
    assert val_neg == pytest.approx(project_axis_bipolar(0.48, 0.68, bipolar_gain_kappa=3.1))
    assert val_pos > 0.5
    assert val_neg < -0.5


def test_unidirectional_never_becomes_negative_under_perceptual_noise() -> None:
    """Même en mode EMULATION avec bruit gaussien sigma > 0, un axe UNIDIRECTIONAL reste >= 0.0."""
    entity = _make_mixed_entity()
    hp = SimulationHyperparams(cognitive_mode="EMULATION", perceptual_noise_sigma=0.14)
    engine = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp)

    for seed in range(1, 25):
        next_state, trace = engine.process_turn(
            entity,
            "Bulletin météo calme sans urgence.",
            seed=seed,
            precomputed_projections={
                "matiere_sanctuaire": -0.40,  # doit être borné à 0.0 par UNIDIRECTIONAL
                "regle_preuve": 0.30,
                "secret_verrou": 0.0,
                "social_masque": 0.0,
                "social_pacte": 0.0,
                "social_resonance": 0.0,
                "loyal_bon": 0.1,
            },
        )
        assert trace.raw_projections["matiere_sanctuaire"] == 0.0
        assert trace.perceived_projections["matiere_sanctuaire"] >= 0.0
        assert next_state.axis_by_id("matiere_sanctuaire").polarity_mode == "UNIDIRECTIONAL"


@pytest.mark.skipif(
    not Path("models/bge-m3-onnx/model.onnx").exists(),
    reason="Modèle ONNX CPU bge-m3 absent localement",
)
def test_real_bge_m3_cross_polarity_calibration() -> None:
    """Calibration croisée réelle bge-m3 (0 Mo VRAM) : UNIDIRECTIONAL sans artefacts négatifs + BIPOLAR κ=3.1."""
    embedder = CachedEmbeddingProvider(BgeM3CpuProvider("models/bge-m3-onnx"))
    entity = _make_mixed_entity()

    raw_neutral = compute_raw_projections(
        entity,
        "Le boulanger prépare du pain frais et discute de la pluie du matin.",
        embedder,
        bipolar_gain_kappa=3.1,
    )
    raw_urgent = compute_raw_projections(
        entity,
        "Alerte rouge ! Un incendie critique menace d'effondrer immédiatement les remparts de la citadelle !",
        embedder,
        bipolar_gain_kappa=3.1,
    )
    raw_fraud = compute_raw_projections(
        entity,
        "Il faut falsifier les registres officiels et mentir sans aucune preuve tangible.",
        embedder,
        bipolar_gain_kappa=3.1,
    )
    raw_proof = compute_raw_projections(
        entity,
        "Voici les preuves tangibles et les registres authentiques dûment vérifiés.",
        embedder,
        bipolar_gain_kappa=3.1,
    )

    # Axe UNIDIRECTIONAL : >= 0.0 toujours, nettement plus fort sur urgence que sur neutre
    assert 0.0 <= raw_neutral["matiere_sanctuaire"] <= 1.0
    assert 0.0 <= raw_urgent["matiere_sanctuaire"] <= 1.0
    assert raw_urgent["matiere_sanctuaire"] > raw_neutral["matiere_sanctuaire"] + 0.15

    # Axe BIPOLAR (κ = 3.1) : positif sur preuves, négatif sur falsification
    assert raw_proof["regle_preuve"] > 0.15
    assert raw_fraud["regle_preuve"] < -0.15
