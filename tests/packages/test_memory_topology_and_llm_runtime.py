"""Tests unitaires `packages/memory_topology` et `packages/llm_runtime` (`MONO-01.1`, 0 Mo VRAM)."""

from __future__ import annotations

from pathlib import Path

import pytest

from packages.cognitive_core import ConstrainedEntitySolver, WorldProbabilityTensor
from packages.llm_runtime import LlamaCppConnector, extract_thought_channel, load_grammar_text
from packages.memory_topology import (
    CachedEmbeddingProvider,
    EpistemicRagRetriever,
    LatentPopulationCell,
    LatentPopulationRegistry,
    LazyHydrator,
    MemoryStore,
    MentionDetector,
    MockEmbeddingProvider,
)
from packages.schemas import LlamaRuntimeProfile, LlamaRuntimeSettings, SimulationHyperparams


def test_packages_memory_topology_population_hydration_and_lancedb(tmp_path: Path) -> None:
    hp = SimulationHyperparams()
    solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)
    cell = LatentPopulationCell(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        initial_count=5,
        remaining_count=5,
    )
    reg = LatentPopulationRegistry.from_cells([cell], current_turn=1)
    reg, rec = reg.crystallize_from_pool(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        entity_id="garde_orin",
        name="Garde Orin",
        solver=solver,
        seed=42,
        current_turn=1,
    )
    assert reg.cells["porte_nord::intendance::garde"].remaining_count == 4

    dormant = rec.entity.model_copy(update={"is_materialized": False})
    det = MentionDetector([dormant])
    assert len(det.detect("On cherche le Garde Orin près des grilles.")) == 1

    encarts = LazyHydrator().resolve_indirect_mentions(
        "On cherche le Garde Orin près des grilles.",
        registry_entities=[dormant],
    )
    assert len(encarts) == 1 and encarts[0].approx_tokens <= 40

    cached = CachedEmbeddingProvider(MockEmbeddingProvider())
    store = MemoryStore(tmp_path / "lancedb", cached)
    mid = store.add_memory(
        session_id="s1",
        node_id="n1",
        text="Garde Orin a accepté un pot-de-vin à la Porte Nord.",
        importance=0.8,
        witnesses=["*"],
    )
    assert mid
    retriever = EpistemicRagRetriever(store, cached)
    assert retriever is not None


def test_packages_llm_runtime_thought_split_and_grammar_validation(tmp_path: Path) -> None:
    reply, thinking, unclosed = extract_thought_channel(
        "<|channel>thought Réflexion interne courte.<channel|>Je garde les clés du registre."
    )
    assert reply == "Je garde les clés du registre."
    assert "Réflexion interne" in thinking
    assert unclosed is False

    _, _, unclosed_open = extract_thought_channel("<|channel>thought Coupé en plein vol")
    assert unclosed_open is True

    gfile = tmp_path / "ok.gbnf"
    gfile.write_text('root ::= "ok"\n', encoding="utf-8")
    assert "root ::=" in load_grammar_text(tmp_path, "ok.gbnf")

    bad = tmp_path / "bad.gbnf"
    bad.write_text('item ::= "no_root"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="root ::="):
        load_grammar_text(tmp_path, "bad.gbnf")

    assert LlamaRuntimeProfile().slot == 0
    assert LlamaRuntimeSettings().llama_server_url.startswith("http://")
    assert LlamaCppConnector is not None
