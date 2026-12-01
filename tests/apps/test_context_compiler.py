"""Tests unitaires EXO-01.2 — `ContextCompiler` en mode `AMPLIFICATION` (0 Mo VRAM, < 50 ms)."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.exocortex.context_compiler import ContextCompiler, FlatRagBaseline
from apps.exocortex.ui import build_dashboard_state, render_compiled_context_markdown
from packages.audit_harness.probes.exocortex_topology_probe import build_exocortex_synthetic_corpus
from packages.cognitive_core.transmission import contains_technical_leak
from packages.memory_topology.embedding_bridge import (
    BgeM3CpuProvider,
    CachedEmbeddingProvider,
    MockEmbeddingProvider,
)
from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph
from packages.schemas.exocortex import CompiledContextResult


def _build_compiler_and_flat(embedder: CachedEmbeddingProvider, seed: int = 101):
    corpus = build_exocortex_synthetic_corpus(seed=seed)
    graph = SQLiteKnowledgeGraph(":memory:")
    for note in corpus.notes:
        graph.upsert_node(note.note_id, note.title, topic=note.topic, summary=note.summary)
    graph.add_edges(corpus.edges)
    store = LanceNoteStore(embedder=embedder)
    store.upsert_notes(corpus.notes, persist=False)
    compiler = ContextCompiler(
        embedder=embedder,
        store=store,
        graph=graph,
        axes=corpus.axes,
        consensus_threshold=0.30,
        base_threshold=0.14,
    )
    flat = FlatRagBaseline(store)
    return corpus, compiler, flat, graph


def test_context_compiler_counter_edge_seam_hold_parallax_latency_and_clean_block() -> None:
    """Vérifie contre-arête 2 sauts, dissonance à chaud, parallaxe, SeamHold, latence < 50 ms et 0 fuite."""
    embedder = CachedEmbeddingProvider(MockEmbeddingProvider())
    corpus, compiler, flat, graph = _build_compiler_and_flat(embedder, seed=101)
    try:
        # Chauffe du cache d'embeddings (simule un cache bge-m3 chaud)
        embedder.embed([q.query for q in corpus.queries])

        q1 = corpus.queries[0]
        res_cc = compiler.compile(q1.query, session_id="sess_a", top_k=3, max_hops=2, stake_cost=q1.stake_cost)
        res_flat = flat.compile(q1.query, top_k=3, session_id="sess_a")

        assert res_cc.cognitive_mode == "AMPLIFICATION"
        assert 1 <= res_cc.k_active <= 3
        assert len(res_cc.active_axes) <= 3
        assert res_cc.latency_ms < 50.0
        assert res_cc.compiled_block.startswith("[Contexte compilé]")
        assert contains_technical_leak(res_cc.compiled_block) == []

        # Sérialisation JSON sans perte
        restored = CompiledContextResult.model_validate_json(res_cc.model_dump_json())
        assert restored == res_cc

        # Zone de couture (q4) : suspension de clôture obligatoire (`SeamHoldDirective`)
        q_seam = corpus.queries[3]
        res_seam = compiler.compile(
            q_seam.query,
            session_id="sess_a",
            top_k=3,
            max_hops=2,
            stake_cost=q_seam.stake_cost,
            precomputed_axis_projections=q_seam.seam_axis_projections,
        )
        assert res_seam.in_seam_zone is True
        assert res_seam.seam_hold is not None
        assert res_seam.seam_hold.active is True
        assert "[Suspension de clôture]" in res_seam.compiled_block
        assert contains_technical_leak(res_seam.compiled_block) == []
        assert res_seam.latency_ms < 50.0

        # Parallaxe inter-sessions (Delta P) lors d'un changement net d'angle sur la même session
        res_shift = compiler.compile(
            corpus.queries[2].query,
            session_id="sess_a",
            top_k=3,
            precomputed_axis_projections={
                "execution_velocity": -0.75,
                "architectural_integrity": 0.80,
                "resource_sustainability": -0.60,
                "operational_urgency": 0.85,
            },
        )
        assert res_shift.delta_parallax > 0.05
        assert res_shift.topological_signature is not None
        assert res_shift.topological_signature.k_active <= 3

        # Dashboard view helper & flat baseline sanity
        dash = build_dashboard_state(res_seam)
        assert dash["seam_hold_active"] is True
        md = render_compiled_context_markdown(res_seam)
        assert "Anti-fermeture active" in md
        assert res_flat.seam_hold is None
    finally:
        graph.close()


@pytest.mark.skipif(
    not Path("models/bge-m3-onnx/model.onnx").exists(),
    reason="Modèle ONNX CPU bge-m3 absent localement",
)
def test_context_compiler_detects_2hop_hidden_contradictions_missed_by_flat_rag_under_bge_m3() -> None:
    """Sous bge-m3 ONNX CPU réel (< 50 ms cache chaud), ContextCompiler remonte les contre-arêtes à 2 sauts."""
    embedder = CachedEmbeddingProvider(BgeM3CpuProvider("models/bge-m3-onnx"))
    corpus, compiler, flat, graph = _build_compiler_and_flat(embedder, seed=202)
    try:
        # Pré-chauffe du cache sur les requêtes
        embedder.embed([q.query for q in corpus.queries])

        cc_hits = 0
        flat_hits = 0
        for q in corpus.queries[:3]:
            r_cc = compiler.compile(q.query, session_id="bge_s", top_k=3, max_hops=2, stake_cost=q.stake_cost)
            r_fl = flat.compile(q.query, top_k=3, session_id="bge_s")

            assert r_cc.latency_ms < 50.0
            assert contains_technical_leak(r_cc.compiled_block) == []

            target = q.expected_hidden_contradiction_id
            assert target is not None
            if target in {i.note_id for i in r_cc.selected_notes}:
                cc_hits += 1
            if target in {i.note_id for i in r_fl.selected_notes}:
                flat_hits += 1

        assert cc_hits == 3
        assert cc_hits > flat_hits
    finally:
        graph.close()
