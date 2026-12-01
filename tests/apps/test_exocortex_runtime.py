"""Tests d'intégration EXO-01.1 — Verticale `apps/exocortex/`, mutualisation runtime et isolation physique (0 Mo VRAM)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from apps.exocortex.collectors import LocalTelemetryCollector, ObsidianVaultCollector, TelemetryEvent
from apps.exocortex.config import EXOCORTEX_DATA_DIR, default_exocortex_paths
from apps.exocortex.distiller import NoteDistiller
from apps.rpg_engine.app import RPG_DATA_DIR
from packages.llm_runtime.llama_cpp import LlamaCppConnector
from packages.memory_topology.embedding_bridge import CachedEmbeddingProvider, MockEmbeddingProvider
from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.obsidian_io import read_obsidian_note, write_obsidian_note
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph
from packages.schemas.contracts import ModuleRequest
from packages.schemas.exocortex import KnowledgeEdge, ObsidianNote
from packages.schemas.runtime import LlamaRuntimeProfile, LlamaRuntimeSettings
from scripts.check_boundaries import check_monorepo_boundaries


def test_exocortex_physical_isolation_and_ast_boundaries() -> None:
    """Isolation physique `data/exocortex/` vs `data/rpg/` et 0 violation AST sur tout le monorepo."""
    assert EXOCORTEX_DATA_DIR == Path("data/exocortex")
    assert RPG_DATA_DIR == Path("data/rpg")
    assert EXOCORTEX_DATA_DIR.resolve() != RPG_DATA_DIR.resolve()
    assert check_monorepo_boundaries(".") == []


def test_exocortex_obsidian_vault_sqlite_graph_lancedb_and_telemetry(tmp_path: Path) -> None:
    """Collecteur Obsidian incrémental + graphe SQLite WAL typé + LanceNoteStore + télémétrie locale."""
    paths = default_exocortex_paths(tmp_path / "exocortex")
    paths.ensure_dirs()

    note_a = ObsidianNote(
        note_id="alpha_plan",
        title="Plan de migration cache local",
        topic="architecture",
        tags=["cache", "sprint3"],
        summary="Accélère la compilation en cachant les vecteurs.",
        body="Ce plan prolonge [[beta_spec]] et améliore la latence.",
        wikilinks=["beta_spec"],
    )
    note_b = ObsidianNote(
        note_id="beta_spec",
        title="Spécification du stockage WAL",
        topic="stockage",
        tags=["sqlite"],
        summary="Définit les garanties transactionnelles locales.",
        body="Le mode WAL impose un système de fichiers local compatible POSIX.",
    )
    write_obsidian_note(paths.vault_dir / "alpha_plan.md", note_a)
    write_obsidian_note(paths.vault_dir / "beta_spec.md", note_b)

    parsed_a = read_obsidian_note(paths.vault_dir / "alpha_plan.md")
    assert parsed_a.note_id == "alpha_plan"
    assert "beta_spec" in parsed_a.wikilinks

    embedder = CachedEmbeddingProvider(MockEmbeddingProvider())
    graph = SQLiteKnowledgeGraph(paths.sqlite_graph_path)
    store = LanceNoteStore(embedder=embedder, db_dir=paths.lancedb_dir)

    collector = ObsidianVaultCollector(paths.vault_dir, graph=graph, store=store)
    rep1 = collector.sync_once()
    assert rep1.scanned_count == 2
    assert rep1.indexed_count == 2
    assert rep1.edges_added >= 1
    assert store.count() == 2

    # Seconde passe incrémentale sans modification -> 0 réindexation
    rep2 = collector.sync_once()
    assert rep2.indexed_count == 0

    # Arête explicite `contredit` à 2 sauts
    graph.add_edge(KnowledgeEdge(source_id="beta_spec", target_id="gamma_block", edge_type="bloque", weight=1.2))
    counters = graph.find_counter_edges(["alpha_plan"], max_hops=2)
    assert any(c.note_id == "gamma_block" and c.edge_type == "bloque" and c.hops == 2 for c in counters)

    # Télémétrie locale sous data/exocortex/
    tele = LocalTelemetryCollector(paths.telemetry_log_path)
    tele.record(TelemetryEvent(source="obsidian_watcher", event_kind="vault_sync", payload={"count": 2}))
    recent = tele.read_recent(limit=10)
    assert len(recent) == 1
    assert recent[0].event_kind == "vault_sync"


def test_exocortex_distiller_shares_packages_llm_runtime_connector() -> None:
    """`NoteDistiller` utilise le même `LlamaCppConnector` partagé (budget additif + split `<|channel>thought`)."""

    class _FakeResponse:
        status_code = 200
        text = ""

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                '<|channel>thought\nAnalyse interne rapide.\n<channel|>'
                                '{"summary": "Synthèse distillée.", "tags": ["exo"], '
                                '"edges": [{"target_id": "note_cible", "edge_type": "contredit"}]}'
                            )
                        }
                    }
                ],
                "usage": {"prompt_tokens": 24, "completion_tokens": 30},
            }

    class _FakeClient:
        def __init__(self) -> None:
            self.last_payload: dict[str, Any] = {}

        async def post(self, url: str, json: dict[str, Any], timeout: float, **kwargs: Any) -> _FakeResponse:
            self.last_payload = dict(json)
            return _FakeResponse()

    fake_client = _FakeClient()
    settings = LlamaRuntimeSettings(llama_server_url="http://127.0.0.1:8080")
    connector = LlamaCppConnector(fake_client, lambda: settings)  # type: ignore[arg-type]
    profile = LlamaRuntimeProfile(type="local_llama_server", slot=0, temperature=0.4, max_tokens=200)
    distiller = NoteDistiller(connector=connector, profile=profile)

    artifact = asyncio.run(
        distiller.distill_with_llm(
            note_id="note_src",
            title="Décision cache",
            raw_text="Cette option contredit [[note_cible]].",
            thinking_budget=64,
        )
    )
    assert artifact.used_llm is True
    assert "Analyse interne" in artifact.thinking_text
    assert artifact.note.summary == "Synthèse distillée."
    assert any(e.edge_type == "contredit" and e.target_id == "note_cible" for e in artifact.edges)
    # Vérifie le budget additif partagé (max_tokens 200 + thinking_budget 64 = 264)
    assert fake_client.last_payload["max_tokens"] == 264
    assert isinstance(ModuleRequest(prompt="ok"), ModuleRequest)
