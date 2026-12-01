"""Tests unitaires COG-01.1 — Bivalence Cognitive (`EMULATION` / `AMPLIFICATION`) & Anti-Fermeture Sémantique."""

from __future__ import annotations

from packages.cognitive_core.embedding_interface import MockEmbeddingProvider
from packages.cognitive_core.turn_engine import CognitiveTurnEngine
from packages.cognitive_core.transmission import contains_technical_leak
from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams


def _make_entity(*, base_intelligence: float = 0.36, base_threshold: float = 0.22) -> EntityCognitiveState:
    return EntityCognitiveState(
        entity_id="npc_bivalence",
        name="Archiviste Solen",
        axes=[
            AxisState.from_coord("matiere_sanctuaire", weight=0.80, density=0.72),
            AxisState.from_coord("regle_preuve", weight=0.85, density=0.78),
            AxisState.from_coord("secret_verrou", weight=0.70, density=0.68),
            AxisState.from_coord("social_masque", weight=0.60, density=0.62),
            AxisState.from_coord("social_pacte", weight=0.65, density=0.65),
            AxisState.from_coord("social_resonance", weight=0.55, density=0.58),
            AxisState.from_coord("loyal_bon", weight=0.75, density=0.90),
        ],
        base_intelligence=base_intelligence,
        base_threshold=base_threshold,
        base_lambda=0.45,
        ecological_role="pilier",
    )


def test_emulation_vs_amplification_divergence_on_same_input() -> None:
    """En AMPLIFICATION, le bruit perceptif est coupé (sigma_I = 0) et la zone de couture émet SeamHoldDirective."""
    entity = _make_entity(base_intelligence=0.34, base_threshold=0.22)
    embedder = MockEmbeddingProvider()

    # Projections calibrées pour tomber dans la zone de couture (|delta_theta| < 0.08) en régime bas/moyen
    seam_proj = {
        "matiere_sanctuaire": 0.20,
        "regle_preuve": 0.24,
        "secret_verrou": 0.18,
        "social_masque": 0.15,
        "social_pacte": 0.20,
        "social_resonance": 0.16,
        "loyal_bon": 0.22,
    }

    hp_emu = SimulationHyperparams(cognitive_mode="EMULATION", perceptual_noise_sigma=0.10, seam_guard_margin=0.08)
    hp_amp = SimulationHyperparams(cognitive_mode="AMPLIFICATION", perceptual_noise_sigma=0.10, seam_guard_margin=0.08)

    _, trace_emu = CognitiveTurnEngine(embedder, hyperparams=hp_emu).process_turn(
        entity,
        "Demande d'accès partiel aux registres scellés.",
        seed=42,
        domain="epistemic",
        precomputed_projections=seam_proj,
    )
    _, trace_amp = CognitiveTurnEngine(embedder, hyperparams=hp_amp).process_turn(
        entity,
        "Demande d'accès partiel aux registres scellés.",
        seed=42,
        domain="epistemic",
        precomputed_projections=seam_proj,
    )

    assert trace_emu.cognitive_mode == "EMULATION"
    assert trace_amp.cognitive_mode == "AMPLIFICATION"

    # AMPLIFICATION coupe strictement epsilon_I (noise_sigma = 0, noise_deltas = 0)
    assert trace_emu.regime.noise_sigma > 0.0
    assert any(abs(v) > 0.0 for v in trace_emu.noise_deltas.values())
    assert trace_amp.regime.noise_sigma == 0.0
    assert all(v == 0.0 for v in trace_amp.noise_deltas.values())

    # Zone de couture : AMPLIFICATION émet SeamHoldDirective et bloque la clôture binaire sèche
    assert trace_amp.binary_gate.is_seam_zone is True
    assert trace_amp.binary_gate.hesitation is True
    assert trace_amp.binary_gate.seam_hold is not None
    assert trace_amp.binary_gate.seam_hold.active is True
    assert len(trace_amp.binary_gate.seam_hold.flip_conditions) >= 1
    assert "Suspension de clôture" in trace_amp.transmission_block
    assert contains_technical_leak(trace_amp.transmission_block) == []

    # EMULATION ne produit pas SeamHoldDirective, mais bloque la certitude absolue si en zone de couture
    assert trace_emu.binary_gate.seam_hold is None
    if trace_emu.binary_gate.is_seam_zone:
        assert trace_emu.binary_gate.hesitation is True
        assert "hésitant" in trace_emu.transmission_block.lower()


def test_emulation_blocks_certainty_inside_seam_zone() -> None:
    """En EMULATION (même avec sigma = 0), |delta_theta| < seam_guard_margin force hesitation=True."""
    entity = _make_entity(base_intelligence=0.60, base_threshold=0.22)
    hp = SimulationHyperparams(cognitive_mode="EMULATION", perceptual_noise_sigma=0.0, seam_guard_margin=0.08)
    seam_proj = {a.coord_id: 0.21 for a in entity.axes}
    _, trace = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp).process_turn(
        entity,
        "Requête ambiguë proche du seuil.",
        seed=7,
        precomputed_projections=seam_proj,
    )
    assert abs(trace.binary_gate.delta_theta) < hp.seam_guard_margin
    assert trace.binary_gate.is_seam_zone is True
    assert trace.binary_gate.hesitation is True
    assert "Accord franc" not in trace.transmission_block
    assert "Refus ferme" not in trace.transmission_block


def test_density_ceiling_invariant_after_100_reinforcements() -> None:
    """Invariant anti-fermeture : rho_k <= max_density_ceiling (0.98) même après 100 renforcements consécutifs."""
    state = _make_entity(base_intelligence=0.75, base_threshold=0.10)
    hp = SimulationHyperparams(max_density_ceiling=0.98, perceptual_noise_sigma=0.0)
    engine = CognitiveTurnEngine(MockEmbeddingProvider(), hyperparams=hp)

    strong_pos = {a.coord_id: 0.95 for a in state.axes}
    for turn in range(1, 101):
        state, trace = engine.process_turn(
            state,
            "Confirmation répétée des convictions.",
            turn_index=turn,
            seed=1000 + turn,
            precomputed_projections=strong_pos,
        )
        assert trace.binary_gate.internal_verdict is True

    for axis in state.axes:
        assert axis.density <= 0.98
        assert axis.density < 1.0
        if axis.grid == "alignment":
            assert axis.density <= 0.95
