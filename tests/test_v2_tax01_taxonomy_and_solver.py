"""Tests unitaires TAX-01.1 & TAX-01.2 — Grilles 3×3, SimulationHyperparams, P_world & Solveur."""

from __future__ import annotations

import time

import numpy as np
import pytest
from pydantic import ValidationError

from backend.cognitive.models import AxisState, EntityCognitiveState, SimulationHyperparams
from backend.cognitive.solver import ConstrainedEntitySolver, check_incompatibilities
from backend.cognitive.taxonomy import (
    ALIGNMENT_GRID,
    ALL_COORDINATES,
    NARRATIVE_GRID,
    SOCIAL_GRID,
    coords_in_row,
    get_coordinate,
    same_row_alternatives,
)
from backend.cognitive.world_tensor import WorldProbabilityTensor


def _valid_axes(align_rho: float = 0.90) -> list[AxisState]:
    return [
        AxisState.from_coord("matiere_sanctuaire", weight=0.8, density=0.8),
        AxisState.from_coord("regle_preuve", weight=0.7, density=0.7),
        AxisState.from_coord("secret_verrou", weight=0.6, density=0.75),
        AxisState.from_coord("social_bastion", weight=0.7, density=0.8),
        AxisState.from_coord("social_pacte", weight=0.6, density=0.7),
        AxisState.from_coord("social_resonance", weight=0.5, density=0.6),
        AxisState.from_coord("loyal_neutre", weight=0.7, density=align_rho),
    ]


def test_taxonomy_has_27_canonical_coordinates() -> None:
    assert len(ALL_COORDINATES) == 27
    assert len(NARRATIVE_GRID) == 3 and all(len(r) == 3 for r in NARRATIVE_GRID)
    assert len(SOCIAL_GRID) == 3 and all(len(r) == 3 for r in SOCIAL_GRID)
    assert len(ALIGNMENT_GRID) == 3 and all(len(r) == 3 for r in ALIGNMENT_GRID)
    assert len(coords_in_row("narrative", 0)) == 3
    assert len(same_row_alternatives("matiere_sanctuaire")) == 2
    for spec in ALL_COORDINATES.values():
        assert spec.default_anchor_neg and spec.default_anchor_neg != spec.default_anchor
        assert spec.default_short_label and "«" not in spec.default_short_label
        assert 2 <= len(spec.default_short_label.split()) <= 7
    with pytest.raises(ValueError):
        get_coordinate("unknown_coord")


def test_entity_cognitive_state_enforces_7_axes_and_unique_rows() -> None:
    valid = EntityCognitiveState(
        entity_id="e1",
        name="Vane",
        axes=_valid_axes(),
        base_intelligence=0.6,
        base_threshold=0.2,
        base_lambda=0.45,
    )
    assert len(valid.axes) == 7
    assert valid.alignment_axis().coord_id == "loyal_neutre"

    # Deux coordonnées sur la même ligne narrative (row 0) -> ValidationError
    bad_narrative = _valid_axes()
    bad_narrative[1] = AxisState.from_coord("matiere_levier", weight=0.7, density=0.7)
    with pytest.raises(ValidationError, match="narrative"):
        EntityCognitiveState(
            entity_id="e2",
            name="Bad",
            axes=bad_narrative,
            base_intelligence=0.5,
            base_threshold=0.2,
            base_lambda=0.4,
        )

    # Deux coordonnées sur la même ligne sociale (row 0) -> ValidationError
    bad_social = _valid_axes()
    bad_social[4] = AxisState.from_coord("social_masque", weight=0.6, density=0.7)
    with pytest.raises(ValidationError, match="social"):
        EntityCognitiveState(
            entity_id="e3",
            name="BadSocial",
            axes=bad_social,
            base_intelligence=0.5,
            base_threshold=0.2,
            base_lambda=0.4,
        )

    # Alignement rho_7 hors [0.85, 0.95] par défaut -> ValidationError
    with pytest.raises(ValidationError, match="rho_7"):
        EntityCognitiveState(
            entity_id="e4",
            name="LowRhoAlign",
            axes=_valid_axes(align_rho=0.60),
            base_intelligence=0.5,
            base_threshold=0.2,
            base_lambda=0.4,
        )


def test_simulation_hyperparams_roundtrip_yaml_json_and_hash() -> None:
    default_hp = SimulationHyperparams()
    assert default_hp.intelligence_thresholds == (0.28, 0.46)
    assert default_hp.milestone_delta_threshold == 0.52
    assert default_hp.perceptual_noise_sigma == pytest.approx(0.06)
    assert default_hp.bipolar_gain_kappa == pytest.approx(3.1)

    hp = SimulationHyperparams(working_memory_lambda=0.55, stake_cost_gamma=0.42)
    j = hp.to_json()
    y = hp.to_yaml()
    assert SimulationHyperparams.from_json(j) == hp
    assert SimulationHyperparams.from_yaml(y) == hp
    assert SimulationHyperparams.from_json(j).config_hash() == hp.config_hash()
    assert SimulationHyperparams(working_memory_lambda=0.56).config_hash() != hp.config_hash()

    # Bornes invalides rejetées
    with pytest.raises(ValidationError):
        SimulationHyperparams(repetition_penalty_alpha=0.5)
    with pytest.raises(ValidationError):
        SimulationHyperparams(intelligence_thresholds=(0.70, 0.30))
    with pytest.raises(ValidationError):
        SimulationHyperparams(weight_lr=0.02, alignment_lr=0.05)


def test_solver_determinism_bit_for_bit() -> None:
    tensor = WorldProbabilityTensor()
    solver = ConstrainedEntitySolver(tensor)
    c1 = solver.sample_cohort(16, seed=2026, faction="ordre_du_sceau")
    c2 = solver.sample_cohort(16, seed=2026, faction="ordre_du_sceau")
    assert [e.model_dump() for e in c1] == [e.model_dump() for e in c2]


def test_solver_zero_incompatibility_violations_over_1000_npcs() -> None:
    tensor = WorldProbabilityTensor()
    solver = ConstrainedEntitySolver(tensor)
    cohort = solver.sample_cohort(1000, seed=777)
    for npc in cohort:
        violations = check_incompatibilities(npc.coord_ids())
        assert violations == [], f"Violation on {npc.entity_id}: {violations}"
        coords = set(npc.coord_ids())
        if "social_retrait" in coords and "secret_verrou" in coords:
            for axis in npc.axes:
                assert axis.density >= 0.75


def test_solver_niche_compensation_on_90_percent_conserver_zone() -> None:
    tensor = WorldProbabilityTensor.biased_conservative(0.90)
    solver = ConstrainedEntitySolver(tensor)
    cohort = solver.sample_cohort(200, seed=1234)
    narrative_axes = [a for npc in cohort for a in npc.axes if a.grid == "narrative"]
    non_conserver = sum(1 for a in narrative_axes if a.col in (1, 2))
    share_non_conserver = non_conserver / len(narrative_axes)
    # Sans compensation (et anti-clonage), 90 % -> ~10 % non-conserver ; avec Règle 3, nettement plus élevé.
    assert share_non_conserver >= 0.25


def test_solver_i0_not_artificially_coupled_to_regle_preuve() -> None:
    tensor = WorldProbabilityTensor()
    solver = ConstrainedEntitySolver(tensor)
    cohort = solver.sample_cohort(600, seed=999, faction="neutre")
    preuve_i0 = [npc.base_intelligence for npc in cohort if "regle_preuve" in npc.coord_ids()]
    other_i0 = [npc.base_intelligence for npc in cohort if "regle_preuve" not in npc.coord_ids()]
    diff = abs(float(np.mean(preuve_i0)) - float(np.mean(other_i0)))
    assert diff < 0.03


def test_solver_cpu_benchmark_32_npcs_under_10ms() -> None:
    tensor = WorldProbabilityTensor()
    solver = ConstrainedEntitySolver(tensor)
    # Warm-up
    solver.sample_cohort(4, seed=1)
    t0 = time.perf_counter()
    cohort = solver.sample_cohort(32, seed=42)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(cohort) == 32
    assert elapsed_ms < 25.0  # cible < 10 ms (marge CI Windows)
