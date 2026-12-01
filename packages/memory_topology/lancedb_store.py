"""Index vectoriel partagé LanceDB + cache CPU `bge-m3` (`packages/memory_topology/lancedb_store.py`) — EXO-01.1.

Permet d'indexer et interroger des `ObsidianNote` via le bridge `bge-m3` ONNX CPU unique
(`EmbeddingProvider`), avec persistance LanceDB optionnelle sous `data/exocortex/lancedb`
et recherche cosinus en mémoire `< 5 ms` (cache chaud, `0 Mo` VRAM).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import numpy as np

from packages.cognitive_core.embedding_interface import EmbeddingProvider
from packages.schemas.exocortex import ObsidianNote


class LanceNoteStore:
    """Store vectoriel hybride (cache RAM numpy + persistance LanceDB optionnelle) pour `ObsidianNote`."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        *,
        db_dir: Path | str | None = None,
        table_name: str = "exocortex_notes",
    ) -> None:
        self.embedder = embedder
        self.db_dir = Path(db_dir) if db_dir is not None else None
        self.table_name = table_name
        self._notes: dict[str, ObsidianNote] = {}
        self._vectors: dict[str, np.ndarray] = {}
        self._matrix_ids: list[str] = []
        self._matrix: np.ndarray | None = None
        self._lancedb_table: Any = None

        if self.db_dir is not None:
            self.db_dir.mkdir(parents=True, exist_ok=True)
            self._try_load_lancedb()

    def _try_load_lancedb(self) -> None:
        """Charge une table LanceDB existante si `lancedb` est installé et le dossier déjà peuplé."""
        if self.db_dir is None:
            return
        try:
            import lancedb  # type: ignore[import-untyped]

            db = lancedb.connect(str(self.db_dir))
            existing_tables = list(db.list_tables()) if hasattr(db, "list_tables") else list(db.table_names())
            if self.table_name in existing_tables:
                tbl = db.open_table(self.table_name)
                self._lancedb_table = tbl
                rows = tbl.to_arrow().to_pylist()
                for row in rows:
                    note = ObsidianNote(
                        note_id=str(row["note_id"]),
                        title=str(row["title"]),
                        topic=str(row.get("topic", "general")),
                        summary=str(row.get("summary", "")),
                        body=str(row.get("body", "")),
                        source_path=str(row.get("source_path", "")),
                    )
                    vec = np.asarray(row["vector"], dtype=np.float32)
                    norm = float(np.linalg.norm(vec))
                    if norm > 1e-12:
                        vec = vec / norm
                    self._notes[note.note_id] = note
                    self._vectors[note.note_id] = vec
                self._rebuild_matrix()
        except Exception:
            # Reste pleinement opérationnel en RAM CPU même si LanceDB est absent ou vierge
            self._lancedb_table = None

    def _persist_lancedb(self) -> None:
        if self.db_dir is None or not self._notes:
            return
        try:
            import lancedb  # type: ignore[import-untyped]

            db = lancedb.connect(str(self.db_dir))
            rows = [
                {
                    "note_id": note.note_id,
                    "title": note.title,
                    "topic": note.topic,
                    "summary": note.summary,
                    "body": note.body,
                    "source_path": note.source_path,
                    "vector": self._vectors[note.note_id].astype(np.float32).tolist(),
                }
                for note in self._notes.values()
                if note.note_id in self._vectors
            ]
            self._lancedb_table = db.create_table(self.table_name, data=rows, mode="overwrite")
        except Exception:
            pass

    def _rebuild_matrix(self) -> None:
        if not self._vectors:
            self._matrix_ids = []
            self._matrix = None
            return
        self._matrix_ids = sorted(self._vectors.keys())
        self._matrix = np.vstack([self._vectors[nid] for nid in self._matrix_ids]).astype(np.float32)

    def upsert_notes(self, notes: Sequence[ObsidianNote], *, persist: bool = True) -> int:
        """Indexe un lot de notes en une passe vectorisée CPU (`0 Mo` VRAM)."""
        batch = list(notes)
        if not batch:
            return 0
        texts = [n.embedding_text() for n in batch]
        vecs = np.asarray(self.embedder.embed(texts), dtype=np.float32)
        norms = np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
        vecs = vecs / norms
        for note, vec in zip(batch, vecs, strict=True):
            self._notes[note.note_id] = note
            self._vectors[note.note_id] = vec
        self._rebuild_matrix()
        if persist and self.db_dir is not None:
            self._persist_lancedb()
        return len(batch)

    def get_note(self, note_id: str) -> ObsidianNote | None:
        return self._notes.get(note_id)

    def get_vector(self, note_id: str) -> np.ndarray | None:
        return self._vectors.get(note_id)

    def all_notes(self) -> list[ObsidianNote]:
        return [self._notes[nid] for nid in sorted(self._notes.keys())]

    def count(self) -> int:
        return len(self._notes)

    def search_similar(
        self,
        query: str,
        *,
        top_k: int = 5,
        query_vector: np.ndarray | None = None,
    ) -> list[tuple[ObsidianNote, float]]:
        """Recherche cosinus exacte sur les notes indexées (tri déterministe par score décroissant puis `note_id`)."""
        if self._matrix is None or not self._matrix_ids or top_k <= 0:
            return []
        if query_vector is None:
            q = np.asarray(self.embedder.embed([query])[0], dtype=np.float32)
        else:
            q = np.asarray(query_vector, dtype=np.float32)
        q_norm = float(np.linalg.norm(q))
        if q_norm > 1e-12:
            q = q / q_norm

        scores = self._matrix @ q
        ranked = sorted(
            zip(self._matrix_ids, scores.tolist(), strict=True),
            key=lambda item: (-round(float(item[1]), 6), item[0]),
        )[:top_k]
        return [(self._notes[nid], round(float(score), 6)) for nid, score in ranked]
