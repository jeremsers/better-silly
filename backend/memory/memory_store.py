"""Mémoire épisodique RAG isolée par lignée (CORE-04).

- Embeddings bge-m3 via ONNX Runtime, `CPUExecutionProvider` exclusivement (0 Mo VRAM) ;
- table LanceDB `episodic_memories` (vector[1024]) ;
- toute recherche est pré-filtrée par `session_id` ET `node_id IN (ancestor_ids)` :
  les branches scissionnaires du DAG sont hermétiquement isolées.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import lancedb
import numpy as np
import onnxruntime as ort
import pyarrow as pa
from tokenizers import Tokenizer

logger = logging.getLogger("orchestrator.memory")

EMBEDDING_DIM = 1024
TABLE_NAME = "episodic_memories"
CPU_ONLY_PROVIDERS = ["CPUExecutionProvider"]

SCHEMA = pa.schema(
    [
        pa.field("memory_id", pa.string(), nullable=False),
        pa.field("session_id", pa.string(), nullable=False),
        pa.field("node_id", pa.string(), nullable=False),
        pa.field("vector", pa.list_(pa.float32(), EMBEDDING_DIM), nullable=False),
        pa.field("summary_text", pa.string(), nullable=False),
        pa.field("importance_score", pa.float32(), nullable=False),
        pa.field("timestamp", pa.int64(), nullable=False),
    ]
)


class Embedder(Protocol):
    dim: int

    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


class OnnxEmbedder:
    """bge-m3 (dense) sur CPU. Attend `model.onnx` + `tokenizer.json` dans `model_dir`."""

    _POOLED_OUTPUTS = ("dense_vecs", "sentence_embedding", "pooler_output")

    def __init__(self, model_dir: Path | str, model_file: str = "model.onnx", tokenizer_file: str = "tokenizer.json",
                 max_length: int = 512, intra_op_threads: int = 0):
        model_dir = Path(model_dir)
        options = ort.SessionOptions()
        options.intra_op_num_threads = intra_op_threads  # 0 = tous les cœurs
        self.session = ort.InferenceSession(
            str(model_dir / model_file), sess_options=options, providers=CPU_ONLY_PROVIDERS
        )
        if self.session.get_providers() != CPU_ONLY_PROVIDERS:
            raise RuntimeError(f"embedder must run CPU-only, got providers {self.session.get_providers()}")
        self.tokenizer = Tokenizer.from_file(str(model_dir / tokenizer_file))
        self.tokenizer.enable_truncation(max_length=max_length)
        if self.tokenizer.padding is None:
            pad_token = "<pad>" if self.tokenizer.token_to_id("<pad>") is not None else "[PAD]"
            self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id(pad_token) or 0, pad_token=pad_token)
        self._inputs = {i.name for i in self.session.get_inputs()}
        outputs = [o.name for o in self.session.get_outputs()]
        self._output = next((name for name in self._POOLED_OUTPUTS if name in outputs), outputs[0])
        self.dim = EMBEDDING_DIM

    @property
    def providers(self) -> list[str]:
        return self.session.get_providers()

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        encodings = self.tokenizer.encode_batch(list(texts))
        input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feeds = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self._inputs:
            feeds["token_type_ids"] = np.zeros_like(input_ids)
        (output,) = self.session.run([self._output], {k: v for k, v in feeds.items() if k in self._inputs})
        vectors = output[:, 0, :] if output.ndim == 3 else output  # bge-m3 dense = pooling CLS
        if vectors.shape[1] != self.dim:
            raise RuntimeError(f"embedding dimension {vectors.shape[1]} != {self.dim}")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return (vectors / np.clip(norms, 1e-12, None)).astype(np.float32)


@dataclass(frozen=True)
class MemoryHit:
    memory_id: str
    session_id: str
    node_id: str
    summary_text: str
    importance_score: float
    timestamp: int
    distance: float


def _sql_in(values: Sequence[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def open_table(db_path: Path | str):
    """Table `episodic_memories` sans embedder (export / import de vecteurs déjà calculés)."""
    return lancedb.connect(str(db_path)).create_table(TABLE_NAME, schema=SCHEMA, exist_ok=True)


def export_session_rows(table, session_id: str) -> pa.Table:
    """Souvenirs d'une session (vecteurs compris), tous nœuds confondus (MVP-02)."""
    session_filter = f"session_id = {_sql_in([session_id])}"
    count = table.count_rows(session_filter)
    if count == 0:
        return SCHEMA.empty_table()
    rows = table.search().where(session_filter).limit(count).to_arrow()
    return rows.select(SCHEMA.names).cast(SCHEMA)


def import_rows(table, rows: pa.Table) -> int:
    if rows.num_rows:
        table.add(rows.select(SCHEMA.names).cast(SCHEMA))
    return rows.num_rows


def delete_session_rows(table, session_id: str) -> None:
    table.delete(f"session_id = {_sql_in([session_id])}")


class MemoryStore:
    def __init__(self, db_path: Path | str, embedder: Embedder):
        if embedder.dim != EMBEDDING_DIM:
            raise ValueError(f"embedder dim {embedder.dim} != {EMBEDDING_DIM}")
        self.embedder = embedder
        self._db = lancedb.connect(str(db_path))
        self.table = self._db.create_table(TABLE_NAME, schema=SCHEMA, exist_ok=True)

    def add_memory(self, session_id: str, node_id: str, text: str, importance: float) -> str:
        if not text.strip():
            raise ValueError("memory text must not be empty")
        if not 0.0 <= importance <= 1.0:
            raise ValueError(f"importance must be within [0.0, 1.0], got {importance}")
        memory_id = str(uuid.uuid4())
        vector = self.embedder.embed([text])[0]
        self.table.add([{
            "memory_id": memory_id,
            "session_id": session_id,
            "node_id": node_id,
            "vector": vector.tolist(),
            "summary_text": text,
            "importance_score": float(importance),
            "timestamp": int(time.time()),
        }])
        return memory_id

    def search_memories(self, session_id: str, ancestor_ids: Sequence[str], query: str,
                        top_k: int = 5) -> list[MemoryHit]:
        """Similarité vectorielle restreinte à la lignée `ancestor_ids` (pré-filtrage strict)."""
        if not ancestor_ids or top_k <= 0:
            return []
        lineage_filter = f"session_id = {_sql_in([session_id])} AND node_id IN ({_sql_in(ancestor_ids)})"
        # Court-circuit : aucune mémoire indexée pour cette lignée => ni embedding ni recherche.
        if self.table.count_rows(lineage_filter) == 0:
            return []
        query_vector = self.embedder.embed([query])[0]
        rows = (
            self.table.search(query_vector, vector_column_name="vector")
            .distance_type("cosine")
            .where(lineage_filter, prefilter=True)
            .limit(top_k)
            .to_list()
        )
        allowed = set(ancestor_ids)
        hits = []
        for row in rows:
            # Défense en profondeur : une fuite inter-branches est une violation d'invariant, pas un résultat.
            if row["node_id"] not in allowed or row["session_id"] != session_id:
                raise RuntimeError(f"RAG isolation breach: memory {row['memory_id']} from node {row['node_id']}")
            hits.append(MemoryHit(
                memory_id=row["memory_id"], session_id=row["session_id"], node_id=row["node_id"],
                summary_text=row["summary_text"], importance_score=float(row["importance_score"]),
                timestamp=int(row["timestamp"]), distance=float(row["_distance"]),
            ))
        return hits
