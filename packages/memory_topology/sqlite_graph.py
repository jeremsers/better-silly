"""Graphe de connaissances SQLite WAL à arêtes typées (`packages/memory_topology/sqlite_graph.py`) — EXO-01.1 / EXO-01.2.

Gère un graphe orienté/traversable sur SQLite avec les 4 relations canoniques :
- `contredit` : opposition directe ou réfutation entre deux notes/décisions
- `depend_de` : dépendance structurelle ou prérequis
- `prolonge`  : extension ou raffinement
- `bloque`    : contrainte bloquante / incompatibilité opérationnelle

Invariants :
- `0 Mo` VRAM (100 % CPU, `sqlite3` natif).
- `PRAGMA foreign_keys = ON` + mode `WAL` sur fichier disque.
- Exploration BFS déterministe à `1–2` sauts et recherche dédiée de contre-arêtes (`contredit` / `bloque`).
"""

from __future__ import annotations

import sqlite3
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Sequence

from packages.schemas.exocortex import COUNTER_EDGE_TYPES, EdgeType, GraphNeighbor, KnowledgeEdge

_DDL = (
    """
    CREATE TABLE IF NOT EXISTS knowledge_nodes (
        note_id     TEXT PRIMARY KEY,
        title       TEXT NOT NULL,
        topic       TEXT NOT NULL DEFAULT 'general',
        summary     TEXT NOT NULL DEFAULT '',
        updated_at  TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS knowledge_edges (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id   TEXT NOT NULL,
        target_id   TEXT NOT NULL,
        edge_type   TEXT NOT NULL CHECK (edge_type IN ('contredit', 'depend_de', 'prolonge', 'bloque')),
        weight      REAL NOT NULL DEFAULT 1.0 CHECK (weight > 0.0),
        rationale   TEXT NOT NULL DEFAULT '',
        created_at  TEXT NOT NULL,
        UNIQUE(source_id, target_id, edge_type)
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_kg_edges_source ON knowledge_edges(source_id, edge_type);",
    "CREATE INDEX IF NOT EXISTS idx_kg_edges_target ON knowledge_edges(target_id, edge_type);",
)


class SQLiteKnowledgeGraph:
    """Persistance SQLite WAL du graphe typé (`contredit`, `depend_de`, `prolonge`, `bloque`)."""

    def __init__(self, db_path: Path | str = ":memory:") -> None:
        self._is_memory = str(db_path) == ":memory:"
        self.db_path = Path(db_path) if not self._is_memory else Path(":memory:")
        self._mem_conn: sqlite3.Connection | None = None
        if not self._is_memory:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if self._is_memory:
            if self._mem_conn is None:
                self._mem_conn = sqlite3.connect(":memory:")
                self._mem_conn.row_factory = sqlite3.Row
                self._mem_conn.execute("PRAGMA foreign_keys = ON;")
            yield self._mem_conn
            self._mem_conn.commit()
        else:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA journal_mode = WAL;")
                conn.execute("PRAGMA foreign_keys = ON;")
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            for stmt in _DDL:
                conn.execute(stmt)

    def close(self) -> None:
        if self._mem_conn is not None:
            self._mem_conn.close()
            self._mem_conn = None

    def upsert_node(self, note_id: str, title: str, *, topic: str = "general", summary: str = "") -> None:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO knowledge_nodes (note_id, title, topic, summary, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(note_id) DO UPDATE SET
                    title = excluded.title,
                    topic = excluded.topic,
                    summary = excluded.summary,
                    updated_at = excluded.updated_at
                """,
                (note_id, title, topic, summary, now),
            )

    def add_edge(self, edge: KnowledgeEdge) -> None:
        created = edge.created_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO knowledge_edges (source_id, target_id, edge_type, weight, rationale, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_id, target_id, edge_type) DO UPDATE SET
                    weight = excluded.weight,
                    rationale = excluded.rationale,
                    created_at = excluded.created_at
                """,
                (edge.source_id, edge.target_id, edge.edge_type, edge.weight, edge.rationale, created),
            )

    def add_edges(self, edges: Sequence[KnowledgeEdge]) -> None:
        for edge in edges:
            self.add_edge(edge)

    def list_edges(self, *, edge_types: Sequence[EdgeType] | None = None) -> list[KnowledgeEdge]:
        with self._connect() as conn:
            if edge_types:
                placeholders = ",".join("?" for _ in edge_types)
                rows = conn.execute(
                    f"""
                    SELECT source_id, target_id, edge_type, weight, rationale, created_at
                    FROM knowledge_edges
                    WHERE edge_type IN ({placeholders})
                    ORDER BY source_id, target_id, edge_type
                    """,
                    tuple(edge_types),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT source_id, target_id, edge_type, weight, rationale, created_at
                    FROM knowledge_edges
                    ORDER BY source_id, target_id, edge_type
                    """
                ).fetchall()
        return [
            KnowledgeEdge(
                source_id=r["source_id"],
                target_id=r["target_id"],
                edge_type=r["edge_type"],
                weight=float(r["weight"]),
                rationale=r["rationale"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def _adjacent_edges(self, conn: sqlite3.Connection, node_id: str) -> list[tuple[str, EdgeType, float, str]]:
        """Retourne les voisins sortants et entrants (les contradictions/blocages sont symétriques à la lecture)."""
        rows = conn.execute(
            """
            SELECT target_id AS nbr, edge_type, weight, rationale
            FROM knowledge_edges WHERE source_id = ?
            UNION ALL
            SELECT source_id AS nbr, edge_type, weight, rationale
            FROM knowledge_edges WHERE target_id = ?
            """,
            (node_id, node_id),
        ).fetchall()
        out = [(str(r["nbr"]), r["edge_type"], float(r["weight"]), str(r["rationale"])) for r in rows]
        out.sort(key=lambda item: (-item[2], item[0], item[1]))
        return out

    def get_neighbors(
        self,
        seed_node_ids: Sequence[str],
        *,
        max_hops: int = 2,
        edge_types: Sequence[EdgeType] | None = None,
    ) -> list[GraphNeighbor]:
        """Parcours BFS déterministe à `1..max_hops` sauts (max 2) depuis `seed_node_ids`."""
        bounded_hops = max(1, min(2, int(max_hops)))
        allowed = set(edge_types) if edge_types else None
        seeds = [s for s in seed_node_ids if s]
        if not seeds:
            return []

        seed_set = set(seeds)
        visited_depth: dict[str, int] = {s: 0 for s in seeds}
        queue: deque[tuple[str, int]] = deque((s, 0) for s in seeds)
        discovered: dict[tuple[str, EdgeType], GraphNeighbor] = {}

        with self._connect() as conn:
            while queue:
                curr, depth = queue.popleft()
                if depth >= bounded_hops:
                    continue
                next_hop = depth + 1
                for nbr, etype, weight, rationale in self._adjacent_edges(conn, curr):
                    if nbr in seed_set:
                        continue
                    if allowed is None or etype in allowed:
                        key = (nbr, etype)
                        prev = discovered.get(key)
                        if prev is None or next_hop < prev.hops or (next_hop == prev.hops and weight > prev.weight):
                            discovered[key] = GraphNeighbor(
                                note_id=nbr,
                                via_source_id=curr,
                                edge_type=etype,
                                hops=next_hop,
                                weight=weight,
                                rationale=rationale,
                            )
                    if nbr not in visited_depth or next_hop < visited_depth[nbr]:
                        visited_depth[nbr] = next_hop
                        if next_hop < bounded_hops:
                            queue.append((nbr, next_hop))

        result = list(discovered.values())
        result.sort(key=lambda g: (g.hops, -g.weight, g.note_id, g.edge_type))
        return result

    def find_counter_edges(
        self,
        seed_node_ids: Sequence[str],
        *,
        max_hops: int = 2,
    ) -> list[GraphNeighbor]:
        """Recherche ciblée de contre-arêtes (`contredit` ou `bloque`) à distance <= 2 sauts."""
        # Parcours complet jusqu'à max_hops via n'importe quel type d'arête intermédiaire,
        # mais ne retient que les nœuds atteints par une arête finale `contredit` ou `bloque`.
        return self.get_neighbors(seed_node_ids, max_hops=max_hops, edge_types=COUNTER_EDGE_TYPES)
