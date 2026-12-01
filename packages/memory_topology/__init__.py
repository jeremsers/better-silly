"""packages/memory_topology — bge-m3 ONNX CPU, LanceDB, GraphRAG & hydratation paresseuse (0 Mo VRAM)."""

from packages.memory_topology.embedding_bridge import (
    BgeM3CpuProvider,
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)
from packages.memory_topology.epistemic_rag import EpistemicRagRetriever
from packages.memory_topology.lancedb_store import LanceNoteStore
from packages.memory_topology.latent_population import (
    LatentPopulationCell,
    LatentPopulationRegistry,
    MacroMilestoneShock,
    PoolExhaustedError,
    RelationalEdge,
)
from packages.memory_topology.lazy_hydrator import LazyHydrator, materialize_into_world_state
from packages.memory_topology.memory_store import MemoryStore, OnnxEmbedder
from packages.memory_topology.mention_detector import MentionDetector
from packages.memory_topology.obsidian_io import (
    extract_wikilinks,
    load_vault_notes,
    parse_obsidian_markdown,
    read_obsidian_note,
    render_obsidian_markdown,
    write_obsidian_note,
)
from packages.memory_topology.sqlite_graph import SQLiteKnowledgeGraph

__all__ = [
    "BgeM3CpuProvider",
    "CachedEmbeddingProvider",
    "EmbeddingProvider",
    "EpistemicRagRetriever",
    "LanceNoteStore",
    "LatentPopulationCell",
    "LatentPopulationRegistry",
    "LazyHydrator",
    "MacroMilestoneShock",
    "MemoryStore",
    "MentionDetector",
    "MockEmbeddingProvider",
    "OnnxEmbedder",
    "PoolExhaustedError",
    "RelationalEdge",
    "SQLiteKnowledgeGraph",
    "extract_wikilinks",
    "load_vault_notes",
    "materialize_into_world_state",
    "parse_obsidian_markdown",
    "read_obsidian_note",
    "render_obsidian_markdown",
    "write_obsidian_note",
]
