"""Mémoire épisodique RAG isolée par lignée (CORE-04) et cloisonnée par témoins (M8, COG-01).

- Embeddings bge-m3 via ONNX Runtime, `CPUExecutionProvider` exclusivement (0 Mo VRAM) ;
- table LanceDB `episodic_memories` (vector[1024]) ;
- toute recherche est pré-filtrée par `session_id` ET `node_id IN (ancestor_ids)` :
  les branches scissionnaires du DAG sont hermétiquement isolées ;
- M8 : chaque souvenir porte ses témoins (`witnesses_json`, `*` = public), les projections colorées des PNJ
  (`perspective_json`), ses `[[wikilinks]]` et les nœuds qui l'ont consolidé (`superseded_by_json`, masquage relatif
  à la lignée interrogée : immuabilité du DAG, P53).
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Protocol

import lancedb
import numpy as np
import onnxruntime as ort
import pyarrow as pa
from tokenizers import Tokenizer

from packages.memory_topology.graph_rag import (
    COOLDOWN_PENALTY,
    admitted,
    compute_lexical_overlap,
    extract_wikilinks,
    hybrid_score,
    link_tokens,
    rare_link_threshold,
    tokenize_significant,
)
from packages.memory_topology.witnesses import PUBLIC, normalize_name, normalize_witnesses

logger = logging.getLogger("orchestrator.memory")

EMBEDDING_DIM = 1024
TABLE_NAME = "episodic_memories"
CPU_ONLY_PROVIDERS = ["CPUExecutionProvider"]

# Colonnes M8, ajoutées en fin de table par migration transparente (valeurs par défaut des souvenirs antérieurs).
M8_COLUMNS: dict[str, str] = {
    "witnesses_json": json.dumps([PUBLIC]),
    "perspective_json": "{}",
    "wikilinks_json": "[]",
    "superseded_by_json": "[]",
}

SCHEMA = pa.schema(
    [
        pa.field("memory_id", pa.string(), nullable=False),
        pa.field("session_id", pa.string(), nullable=False),
        pa.field("node_id", pa.string(), nullable=False),
        pa.field("vector", pa.list_(pa.float32(), EMBEDDING_DIM), nullable=False),
        pa.field("summary_text", pa.string(), nullable=False),
        pa.field("importance_score", pa.float32(), nullable=False),
        pa.field("timestamp", pa.int64(), nullable=False),
        *(pa.field(name, pa.string()) for name in M8_COLUMNS),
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
    # --- M8 (COG-01 → COG-03) ---
    witnesses: tuple[str, ...] = (PUBLIC,)
    wikilinks: tuple[str, ...] = ()
    superseded_by: tuple[str, ...] = ()  # nœuds de consolidation (`superseded_by_json`)
    # Projections colorées des seuls témoins présents sur la scène interrogée (Double opacité, P34).
    active_perspectives: dict[str, str] = field(default_factory=dict)
    hop: int = 0                 # 0 = vecteur + lexical ; 1 = voisin par wikilink (COG-02)
    score: float | None = None   # S_hybride (après cooldown éventuel)
    cosine: float | None = None
    lexical: float | None = None
    cooldown: bool = False

    @property
    def similarity(self) -> float:
        return self.cosine if self.cosine is not None else 1.0 - self.distance


def _sql_in(values: Iterable[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def _json(value: Any, default: Any) -> Any:
    try:
        parsed = json.loads(value) if value else default
    except (TypeError, ValueError):
        return default
    return parsed if isinstance(parsed, type(default)) else default


def superseders(value: str | None) -> set[str]:
    """Nœuds de consolidation d'un souvenir (`superseded_by_json`, liste JSON d'identifiants de nœuds)."""
    return {node_id for node_id in _json(value, []) if isinstance(node_id, str) and node_id}


def migrate_table(table) -> list[str]:
    """Ajoute les colonnes M8 manquantes (migration transparente et idempotente). Renvoie les colonnes ajoutées."""
    missing = {name: "'" + default.replace("'", "''") + "'" for name, default in M8_COLUMNS.items()
               if name not in table.schema.names}
    if missing:
        table.add_columns(missing)
        logger.info("episodic_memories migrated to M8 schema: added %s", ", ".join(missing))
    return sorted(missing)


def upgrade_rows(rows: pa.Table) -> pa.Table:
    """Souvenirs exportés par une version antérieure (archive de campagne) complétés au schéma courant."""
    for name, default in M8_COLUMNS.items():
        if name not in rows.column_names:
            rows = rows.append_column(name, pa.array([default] * rows.num_rows, pa.string()))
    return rows.select(SCHEMA.names).cast(SCHEMA)


def _open_or_create(db) -> Any:
    """Table existante (migrée au schéma M8) ou création au schéma courant."""
    try:
        table = db.open_table(TABLE_NAME)
    except (FileNotFoundError, ValueError):
        return db.create_table(TABLE_NAME, schema=SCHEMA, exist_ok=True)
    migrate_table(table)
    return table


def open_table(db_path: Path | str):
    """Table `episodic_memories` sans embedder (export / import de vecteurs déjà calculés)."""
    return _open_or_create(lancedb.connect(str(db_path)))


def export_session_rows(table, session_id: str) -> pa.Table:
    """Souvenirs d'une session (vecteurs compris), tous nœuds confondus (MVP-02)."""
    session_filter = f"session_id = {_sql_in([session_id])}"
    count = table.count_rows(session_filter)
    if count == 0:
        return SCHEMA.empty_table()
    rows = table.search().where(session_filter).limit(count).to_arrow()
    return upgrade_rows(rows)


def import_rows(table, rows: pa.Table) -> int:
    if rows.num_rows:
        table.add(upgrade_rows(rows))
    return rows.num_rows


def delete_session_rows(table, session_id: str) -> None:
    table.delete(f"session_id = {_sql_in([session_id])}")


def _to_hit(row: Mapping[str, Any], active: set[str] | None) -> MemoryHit:
    perspectives = _json(row.get("perspective_json"), {})
    return MemoryHit(
        memory_id=row["memory_id"], session_id=row["session_id"], node_id=row["node_id"],
        summary_text=row["summary_text"], importance_score=float(row["importance_score"]),
        timestamp=int(row["timestamp"]), distance=float(row.get("_distance", 0.0)),
        witnesses=tuple(_json(row.get("witnesses_json"), [PUBLIC])),
        wikilinks=tuple(_json(row.get("wikilinks_json"), [])),
        superseded_by=tuple(sorted(superseders(row.get("superseded_by_json")))),
        active_perspectives={k: v for k, v in perspectives.items() if active is not None and k in active},
    )


@dataclass
class RecallResult:
    hits: list[MemoryHit]
    trace: dict[str, Any]  # persistée dans `nodes.rag_trace_json` (COG-02)


def empty_trace(active_witnesses: Sequence[str] = ()) -> dict[str, Any]:
    return {"injected_node_ids": [], "hop0_ids": [], "hop1_ids": [], "evicted_bloc4_count": 0,
            "cooldown_penalized_ids": [], "defragmented_skipped_count": 0, "unwitnessed_count": 0,
            "rejected_count": 0, "active_witnesses": list(active_witnesses), "memories": []}


@dataclass
class _Scored:
    row: dict[str, Any]
    cosine: float
    lexical: float
    score: float
    shared: int
    cooled: bool

    @property
    def memory_id(self) -> str:
        return self.row["memory_id"]

    @property
    def node_id(self) -> str:
        return self.row["node_id"]

    @property
    def importance(self) -> float:
        return float(self.row["importance_score"])

    @property
    def timestamp(self) -> int:
        return int(self.row["timestamp"])

    @property
    def links(self) -> list[str]:
        return _json(self.row.get("wikilinks_json"), [])

    def hit(self, active: set[str] | None, hop: int) -> MemoryHit:
        return replace(_to_hit(self.row, active), hop=hop, score=round(self.score, 4),
                       cosine=round(self.cosine, 4), lexical=round(self.lexical, 4), cooldown=self.cooled)


def _score(row: dict[str, Any], query_tokens: set[str], entity_names: list[str], cooldown: set[str]) -> _Scored:
    summary = row["summary_text"]
    links = _json(row.get("wikilinks_json"), [])
    cosine = 1.0 - float(row.get("_distance", 1.0))
    doc_tokens = tokenize_significant(summary)
    shared = len(query_tokens & (doc_tokens | link_tokens(summary, links, entity_names)))
    lexical = compute_lexical_overlap(query_tokens, summary, links, entity_names)
    score = hybrid_score(cosine, lexical, float(row["importance_score"]))
    # Période réfractaire (P38), levée si la requête nomme explicitement l'un de ses wikilinks.
    cooled = row["node_id"] in cooldown and not query_tokens & link_tokens(summary, links)
    return _Scored(row, cosine, lexical, score - COOLDOWN_PENALTY if cooled else score, shared, cooled)


def _trace_entry(hit: MemoryHit, via: str | None) -> dict[str, Any]:
    return {"node_id": hit.node_id, "memory_id": hit.memory_id, "hop": hit.hop, "score": hit.score,
            "cosine": hit.cosine, "lexical": hit.lexical, "importance": round(hit.importance_score, 4),
            "summary": hit.summary_text, "wikilinks": list(hit.wikilinks), "witnesses": list(hit.witnesses),
            "perspectives": hit.active_perspectives, "cooldown": hit.cooldown, "via": via}


@dataclass
class _Candidates:
    """Souvenirs visibles de la lignée, triés par distance, avec les compteurs de filtrage."""

    rows: list[dict[str, Any]]
    excluded: int = 0      # évincés car leur tour figure au Bloc 4 (COG-02)
    superseded: int = 0    # masqués par une consolidation de la lignée (COG-03)
    unwitnessed: int = 0   # écartés par le cloisonnement épistémique (COG-01)


class MemoryStore:
    def __init__(self, db_path: Path | str, embedder: Embedder):
        if embedder.dim != EMBEDDING_DIM:
            raise ValueError(f"embedder dim {embedder.dim} != {EMBEDDING_DIM}")
        self.embedder = embedder
        self._db = lancedb.connect(str(db_path))
        self.table = _open_or_create(self._db)

    # ------------------------------------------------------------------ écriture
    def add_memory(self, session_id: str, node_id: str, text: str, importance: float, *,
                   witnesses: Sequence[str] | None = None, perspective_notes: Mapping[str, str] | None = None,
                   superseded_by: Sequence[str] = ()) -> str:
        """Indexe le souvenir d'un nœud. `witnesses=None` => souvenir public (`*`) ; wikilinks extraits du résumé
        et des projections."""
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
            **self._m8_columns(text, witnesses, perspective_notes, superseded_by),
        }])
        return memory_id

    @staticmethod
    def _m8_columns(text: str, witnesses: Sequence[str] | None, perspective_notes: Mapping[str, str] | None,
                    superseded_by: Sequence[str] = ()) -> dict[str, str]:
        notes = {normalize_name(k): v.strip() for k, v in (perspective_notes or {}).items()
                 if normalize_name(k) and v and v.strip()}
        links = extract_wikilinks("\n".join([text, *notes.values()]))
        return {
            "witnesses_json": json.dumps([PUBLIC] if witnesses is None else normalize_witnesses(witnesses),
                                         ensure_ascii=False),
            "perspective_json": json.dumps(dict(sorted(notes.items())), ensure_ascii=False),
            "wikilinks_json": json.dumps(links, ensure_ascii=False),
            "superseded_by_json": json.dumps(sorted(set(superseded_by))),
        }

    # ------------------------------------------- défragmentation de lignée (COG-03)
    def get_memory(self, memory_id: str) -> dict[str, Any] | None:
        rows = self.table.search().where(f"memory_id = {_sql_in([memory_id])}").limit(1).to_list()
        return rows[0] if rows else None

    def lineage_rows(self, session_id: str, ancestor_ids: Sequence[str]) -> list[dict[str, Any]]:
        """Souvenirs actifs de la lignée (vecteurs compris), hors souvenirs déjà consolidés dans cette lignée."""
        if not ancestor_ids:
            return []
        candidates = self._candidates(session_id, ancestor_ids, None, None, ())
        return candidates.rows

    def update_memory(self, memory_id: str, values: Mapping[str, Any]) -> None:
        self.table.update(where=f"memory_id = {_sql_in([memory_id])}", values=dict(values))

    def mark_superseded(self, memory_id: str, node_id: str) -> None:
        """Ajoute `node_id` aux nœuds de consolidation du souvenir (sans retirer ceux d'autres branches)."""
        row = self.get_memory(memory_id)
        if row is not None:
            consolidated = sorted(superseders(row["superseded_by_json"]) | {node_id})
            self.update_memory(memory_id, {"superseded_by_json": json.dumps(consolidated)})

    # ------------------------------------------------------------------ lecture
    def _lineage_filter(self, session_id: str, ancestor_ids: Sequence[str],
                        exclude_node_ids: Iterable[str] = ()) -> str:
        clause = f"session_id = {_sql_in([session_id])} AND node_id IN ({_sql_in(ancestor_ids)})"
        excluded = sorted(set(exclude_node_ids))
        return clause + (f" AND node_id NOT IN ({_sql_in(excluded)})" if excluded else "")

    def _candidates(self, session_id: str, ancestor_ids: Sequence[str], query_vector: np.ndarray | None,
                    active_witnesses: Sequence[str] | None, exclude_node_ids: Iterable[str]) -> _Candidates:
        """Tous les souvenirs visibles de la lignée (vecteur requis : tri par distance cosinus croissante)."""
        allowed = set(ancestor_ids)
        excluded = set(exclude_node_ids) & allowed
        base = self._lineage_filter(session_id, ancestor_ids)
        total = self.table.count_rows(base)
        visible = self._lineage_filter(session_id, ancestor_ids, excluded)
        count = self.table.count_rows(visible) if excluded else total
        result = _Candidates(rows=[], excluded=total - count)
        if count == 0:
            return result
        if query_vector is None:
            rows = self.table.search().where(visible).limit(count).to_list()
        else:
            rows = (self.table.search(query_vector, vector_column_name="vector").distance_type("cosine")
                    .where(visible, prefilter=True).limit(count).to_list())
        active = set(normalize_witnesses(active_witnesses)) if active_witnesses else None
        for row in rows:
            # Défense en profondeur : une fuite inter-branches est une violation d'invariant, pas un résultat.
            if row["node_id"] not in allowed or row["session_id"] != session_id:
                raise RuntimeError(f"RAG isolation breach: memory {row['memory_id']} from node {row['node_id']}")
            if superseders(row.get("superseded_by_json")) & allowed:
                result.superseded += 1  # consolidé dans cette lignée ; actif depuis une branche antérieure
                continue
            witnesses = set(_json(row.get("witnesses_json"), [PUBLIC]))
            if active is not None and PUBLIC not in witnesses and not witnesses & active:
                result.unwitnessed += 1
                continue
            result.rows.append(row)
        return result

    def search_memories(self, session_id: str, ancestor_ids: Sequence[str], query: str, top_k: int = 5, *,
                        active_witnesses: Sequence[str] | None = None, exclude_node_ids: Iterable[str] = (),
                        cooldown_node_ids: Iterable[str] = (), hybrid: bool = False) -> list[MemoryHit]:
        """Similarité vectorielle restreinte à la lignée `ancestor_ids` (pré-filtrage strict).

        - `active_witnesses` (COG-01) : seuls les souvenirs publics ou vécus par un personnage présent sont rendus,
          avec les projections colorées des seuls présents. Sans témoins actifs, comportement CORE-04 inchangé ;
        - `exclude_node_ids` (COG-02) : tours déjà visibles au Bloc 4, jamais rendus ;
        - `hybrid=True` (COG-02) : garde-fou anti-bruit, cooldown P38 (`cooldown_node_ids`) et Hop 1 — voir `recall`.
        """
        if hybrid:
            return self.recall(session_id, ancestor_ids, query, top_k, active_witnesses=active_witnesses,
                               exclude_node_ids=exclude_node_ids, cooldown_node_ids=cooldown_node_ids).hits
        if not ancestor_ids or top_k <= 0:
            return []
        # Court-circuit : aucune mémoire indexée pour cette lignée => ni embedding ni recherche.
        if self.table.count_rows(self._lineage_filter(session_id, ancestor_ids)) == 0:
            return []
        query_vector = self.embedder.embed([query])[0]
        candidates = self._candidates(session_id, ancestor_ids, query_vector, active_witnesses, exclude_node_ids)
        active = set(normalize_witnesses(active_witnesses)) if active_witnesses else None
        return [_to_hit(row, active) for row in candidates.rows[:top_k]]

    def recall(self, session_id: str, ancestor_ids: Sequence[str], query: str, top_k: int = 3, *,
               active_witnesses: Sequence[str] | None = None, exclude_node_ids: Iterable[str] = (),
               cooldown_node_ids: Iterable[str] = (), entity_names: Iterable[str] = ()) -> RecallResult:
        """Rappel anti-bruit du Bloc 3 (COG-02) : souvenirs Hop 0 admis par le score hybride, puis voisins Hop 1
        reliés par un wikilink rare, dans la limite de `top_k` ; renvoie aussi la trace RAG du tour.

        `entity_names` : noms des entités en scène (bonus lexical) ; par défaut, les témoins actifs.
        """
        active = set(normalize_witnesses(active_witnesses)) if active_witnesses else None
        trace = empty_trace(sorted(active or ()))
        if not ancestor_ids or top_k <= 0:
            return RecallResult([], trace)
        if self.table.count_rows(self._lineage_filter(session_id, ancestor_ids)) == 0:
            return RecallResult([], trace)
        query_vector = self.embedder.embed([query])[0]
        candidates = self._candidates(session_id, ancestor_ids, query_vector, active_witnesses, exclude_node_ids)
        trace.update(evicted_bloc4_count=candidates.excluded, defragmented_skipped_count=candidates.superseded,
                     unwitnessed_count=candidates.unwitnessed)
        query_tokens = tokenize_significant(query)
        names = list(entity_names) or list(active_witnesses or [])
        cooldown = set(cooldown_node_ids)
        scored = [_score(row, query_tokens, names, cooldown) for row in candidates.rows]

        primaries = sorted((s for s in scored if admitted(s.cosine, s.shared, s.score)),
                           key=lambda s: (-s.score, -s.importance, -s.timestamp, s.memory_id))
        selected = primaries[:top_k]
        chosen = {s.memory_id for s in selected}
        frequency = Counter(key for s in scored for key in {normalize_name(link) for link in s.links})
        limit = rare_link_threshold(len(scored))
        neighbors: list[tuple[_Scored, str]] = []
        for primary in selected:
            if len(selected) + len(neighbors) >= top_k:
                break
            rare = [link for link in primary.links if frequency[normalize_name(link)] <= limit]
            for link in rare:
                key = normalize_name(link)
                pool = [s for s in scored if s.memory_id not in chosen and not s.cooled
                        and key in {normalize_name(other) for other in s.links}]
                if pool:
                    best = max(pool, key=lambda s: (s.cosine, s.score, s.memory_id))
                    neighbors.append((best, link))
                    chosen.add(best.memory_id)
                    break  # neighbor_k = 1 par souvenir primaire

        hits = [s.hit(active, hop=0) for s in selected] + [s.hit(active, hop=1) for s, _ in neighbors]
        vias = [None] * len(selected) + [link for _, link in neighbors]
        trace.update(
            injected_node_ids=[h.node_id for h in hits],
            hop0_ids=[s.node_id for s in selected],
            hop1_ids=[s.node_id for s, _ in neighbors],
            cooldown_penalized_ids=sorted({s.node_id for s in scored if s.cooled}),
            rejected_count=len(scored) - len(primaries),
            memories=[_trace_entry(hit, via) for hit, via in zip(hits, vias, strict=True)],
        )
        return RecallResult(hits, trace)
