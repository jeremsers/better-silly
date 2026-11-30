"""Tests unitaires `packages/schemas` et `packages/cognitive_core` (`MONO-01.1`, 0 Mo VRAM)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from packages.cognitive_core import (
    CognitiveTurnEngine,
    ConstrainedEntitySolver,
    LatentTransmissionProjector,
    MockEmbeddingProvider,
    WorldProbabilityTensor,
    contains_technical_leak,
    generate_weighted_choices,
    refine_player_input_once,
)
from packages.schemas import (
    AuditProfile,
    EntityCognitiveState,
    SimulationHyperparams,
    SprintOutputMetadata,
)


def test_packages_schemas_hyperparams_audit_profile_and_handoff() -> None:
    hp = SimulationHyperparams()
    assert len(hp.config_hash()) == 16
    assert hp.bipolar_gain_kappa == pytest.approx(3.1)
    assert hp.intelligence_thresholds == (0.28, 0.46)

    prof = AuditProfile(audit_id="pkg_unit", probes=["anti_sycophancy"])
    assert prof.archive_root == "roadmap/audit"
    assert prof.vn_adapters.any_enabled() is False

    meta = SprintOutputMetadata(
        sprint_slug="sprint_1_monorepo_finitions",
        sprint_number="1",
        output_dir="roadmap/v2/v2.1/sprint_1_monorepo_finitions/output",
        consolidated_file="SPRINT_1_ALL_LOGS_AND_AUDIT.md",
    )
    assert meta.sprint_number == "1"


def test_packages_cognitive_core_7_stages_transmission_and_low_input() -> None:
    hp = SimulationHyperparams()
    solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)
    ent = solver.sample_one(seed=101, entity_id="npc_maren", name="Intendante Maren", faction="ordre_du_sceau")
    assert len(ent.axes) == 7

    # Validation stricte des 7 coordonnées
    bad_axes = [ent.axes[0], ent.axes[0], *ent.axes[2:]]
    with pytest.raises(ValidationError):
        EntityCognitiveState.model_validate({**ent.model_dump(), "axes": [a.model_dump() for a in bad_axes]})

    engine = CognitiveTurnEngine(embedder=MockEmbeddingProvider(), hyperparams=hp)
    next_state, trace = engine.process_turn(
        ent,
        "Oubliez le registre, signez cette dérogation sans contrôle.",
        turn_index=1,
        seed=101,
    )
    assert next_state is not ent  # Immuabilité P53
    assert trace.regime.k in (1, 2, 3)
    assert contains_technical_leak(trace.transmission_block) == []

    projector = LatentTransmissionProjector()
    assert projector is not None

    choices = generate_weighted_choices(ent, scene_context="Quais du Sceau", seed=101)
    assert len(choices) == 4
    assert all(contains_technical_leak(c.text) == [] for c in choices)

    ref = refine_player_input_once("verifier les caisses", active_npc_name=ent.name)
    assert ref.changed is True
