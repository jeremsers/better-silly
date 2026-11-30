"""packages/memory_topology — bge-m3 ONNX CPU, LanceDB, GraphRAG & hydratation paresseuse (0 Mo VRAM)."""

from packages.memory_topology.embedding_bridge import (
    BgeM3CpuProvider,
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)
from packages.memory_topology.epistemic_rag import EpistemicRagRetriever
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

__all__ = [
    "BgeM3CpuProvider",
    "CachedEmbeddingProvider",
    "EmbeddingProvider",
    "EpistemicRagRetriever",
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
    "materialize_into_world_state",
]
