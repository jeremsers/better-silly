"""Pont d'embeddings CPU 1024D (`bge-m3` ONNX CPU + providers déterministes) — `packages/memory_topology`."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from packages.cognitive_core.embedding_interface import (
    EMBEDDING_DIM,
    CachedEmbeddingProvider,
    EmbeddingProvider,
    MockEmbeddingProvider,
)

class BgeM3CpuProvider(EmbeddingProvider):
    """Encapsule `OnnxEmbedder` (bge-m3 ONNX sur `CPUExecutionProvider`, 0 Mo VRAM)."""

    def __init__(self, model_dir: Path | str = Path("models/bge-m3-onnx"), intra_op_threads: int = 0):
        self.model_dir = Path(model_dir)
        self.intra_op_threads = intra_op_threads
        self._embedder: Any = None

    def _ensure_loaded(self) -> Any:
        if self._embedder is None:
            from packages.memory_topology.memory_store import OnnxEmbedder

            self._embedder = OnnxEmbedder(self.model_dir, intra_op_threads=self.intra_op_threads)
        return self._embedder

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        embedder = self._ensure_loaded()
        return embedder.embed(texts)

    def provider_info(self) -> dict[str, Any]:
        loaded = self._embedder is not None
        providers = self._embedder.providers if loaded else ["CPUExecutionProvider (lazy)"]
        return {
            "provider": "BgeM3CpuProvider",
            "device": "CPU",
            "onnx_providers": providers,
            "vram_mb": 0,
            "dim": self.dim,
            "model_dir": str(self.model_dir),
        }



__all__ = [
    "EMBEDDING_DIM",
    "BgeM3CpuProvider",
    "CachedEmbeddingProvider",
    "EmbeddingProvider",
    "MockEmbeddingProvider",
]
