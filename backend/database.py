"""Couche SQLite & traversée DAG (CORE-02).

Invariants appliqués au niveau SQL (et non seulement applicatif) :
- `nodes` est immuable : seul `sidecar_status` peut passer de 'pending' à 'committed' | 'failed',
  et uniquement si la ligne `node_states` 1:1 existe déjà ;
- `node_states` est en écriture unique ;
- une seule racine par session ; `sessions.root_node_id` est UNIQUE et verrouillé une fois posé.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, NoReturn

from backend.models.dag import (
    Entity,
    MetaPin,
    Node,
    NodeCreate,
    NodeState,
    NodeType,
    Session,
    SessionBootstrap,
    SessionCreate,
    SidecarStatus,
    TreeNode,
    build_initial_state,
    make_excerpt,
)

SCHEMA_VERSION = 1

# Caractères lus pour construire l'extrait de 80 caractères (marge pour la normalisation des espaces).
EXCERPT_SOURCE_CHARS = 240

_NOW_MS = "(strftime('%Y-%m-%d %H:%M:%f', 'now'))"

DDL = f"""
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    root_node_id TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT {_NOW_MS},
    routing_config_json TEXT NOT NULL CHECK (json_valid(routing_config_json))
);

CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    invariants_json TEXT NOT NULL CHECK (json_valid(invariants_json)),
    initial_state_json TEXT NOT NULL CHECK (json_valid(initial_state_json)),
    initial_agendas_json TEXT NOT NULL CHECK (json_valid(initial_agendas_json)),
    sprite_manifest_json TEXT CHECK (sprite_manifest_json IS NULL OR json_valid(sprite_manifest_json))
);

CREATE TABLE IF NOT EXISTS nodes (
    node_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    parent_id TEXT REFERENCES nodes(node_id),
    node_type TEXT NOT NULL DEFAULT 'turn'
        CHECK (node_type IN ('turn', 'state_override', 'npc_initiative')),
    sidecar_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (sidecar_status IN ('pending', 'committed', 'failed')),
    branch_label TEXT,
    user_raw_input TEXT,
    user_sublimated_text TEXT,
    assistant_output TEXT NOT NULL,
    xray_metadata_json TEXT NOT NULL CHECK (json_valid(xray_metadata_json)),
    created_at TIMESTAMP DEFAULT {_NOW_MS},
    CHECK (node_type <> 'state_override' OR assistant_output = ''),
    CHECK (node_type <> 'npc_initiative' OR user_raw_input IS NULL)
);

CREATE TABLE IF NOT EXISTS node_states (
    node_id TEXT PRIMARY KEY REFERENCES nodes(node_id) ON DELETE CASCADE,
    world_state_json TEXT NOT NULL CHECK (json_valid(world_state_json)),
    npc_agendas_json TEXT NOT NULL CHECK (json_valid(npc_agendas_json)),
    committed_at TIMESTAMP DEFAULT {_NOW_MS}
);

CREATE TABLE IF NOT EXISTS meta_pins (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    source_node_id TEXT NOT NULL REFERENCES nodes(node_id),
    extracted_fact TEXT NOT NULL,
    is_active_in_prompt BOOLEAN DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_nodes_session_parent ON nodes(session_id, parent_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_single_root ON nodes(session_id) WHERE parent_id IS NULL;

CREATE TRIGGER IF NOT EXISTS trg_nodes_parent_same_session
BEFORE INSERT ON nodes
WHEN NEW.parent_id IS NOT NULL
 AND EXISTS (SELECT 1 FROM nodes WHERE node_id = NEW.parent_id AND session_id <> NEW.session_id)
BEGIN
    SELECT RAISE(ABORT, 'PARENT_SESSION_MISMATCH: parent node belongs to another session');
END;

CREATE TRIGGER IF NOT EXISTS trg_nodes_immutable
BEFORE UPDATE ON nodes
WHEN NEW.node_id IS NOT OLD.node_id
  OR NEW.session_id IS NOT OLD.session_id
  OR NEW.parent_id IS NOT OLD.parent_id
  OR NEW.node_type IS NOT OLD.node_type
  OR NEW.branch_label IS NOT OLD.branch_label
  OR NEW.user_raw_input IS NOT OLD.user_raw_input
  OR NEW.user_sublimated_text IS NOT OLD.user_sublimated_text
  OR NEW.assistant_output IS NOT OLD.assistant_output
  OR NEW.xray_metadata_json IS NOT OLD.xray_metadata_json
  OR NEW.created_at IS NOT OLD.created_at
BEGIN
    SELECT RAISE(ABORT, 'IMMUTABLE_NODE: node content cannot be updated');
END;

CREATE TRIGGER IF NOT EXISTS trg_nodes_sidecar_transition
BEFORE UPDATE OF sidecar_status ON nodes
WHEN NEW.sidecar_status IS NOT OLD.sidecar_status
 AND NOT (OLD.sidecar_status = 'pending' AND NEW.sidecar_status IN ('committed', 'failed'))
BEGIN
    SELECT RAISE(ABORT, 'INVALID_SIDECAR_TRANSITION: only pending -> committed|failed is allowed');
END;

CREATE TRIGGER IF NOT EXISTS trg_nodes_sidecar_requires_state
BEFORE UPDATE OF sidecar_status ON nodes
WHEN NEW.sidecar_status IN ('committed', 'failed')
 AND NOT EXISTS (SELECT 1 FROM node_states WHERE node_id = NEW.node_id)
BEGIN
    SELECT RAISE(ABORT, 'NODE_STATE_MISSING: node_states row must exist before leaving pending');
END;

CREATE TRIGGER IF NOT EXISTS trg_node_states_write_once
BEFORE UPDATE ON node_states
BEGIN
    SELECT RAISE(ABORT, 'IMMUTABLE_NODE_STATE: node_states rows are write-once');
END;

-- Un seul trigger pour un ordre d'évaluation déterministe : le verrou prime sur la validité.
CREATE TRIGGER IF NOT EXISTS trg_sessions_root_guard
BEFORE UPDATE OF root_node_id ON sessions
WHEN (OLD.root_node_id IS NOT NULL AND NEW.root_node_id IS NOT OLD.root_node_id)
  OR (NEW.root_node_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM nodes
        WHERE node_id = NEW.root_node_id AND session_id = NEW.id AND parent_id IS NULL))
BEGIN
    SELECT CASE
        WHEN OLD.root_node_id IS NOT NULL
        THEN RAISE(ABORT, 'ROOT_NODE_LOCKED: sessions.root_node_id cannot change once set')
        ELSE RAISE(ABORT, 'INVALID_ROOT_NODE: root_node_id must be a parentless node of the session')
    END;
END;
"""

ANCESTORS_CTE = """
WITH RECURSIVE AncestorTree AS (
    SELECT node_id, parent_id, 0 AS depth
    FROM nodes
    WHERE node_id = :target_node_id

    UNION ALL

    SELECT n.node_id, n.parent_id, at.depth + 1
    FROM nodes n
    JOIN AncestorTree at ON n.node_id = at.parent_id
)
SELECT node_id FROM AncestorTree ORDER BY depth DESC;
"""


# --------------------------------------------------------------------------- #
# Erreurs métier (mappées en HTTP par backend.main)
# --------------------------------------------------------------------------- #
class DatabaseError(Exception):
    code = "DATABASE_ERROR"


class NotFoundError(DatabaseError, LookupError):
    code = "NOT_FOUND"


class SessionNotFoundError(NotFoundError):
    code = "SESSION_NOT_FOUND"


class NodeNotFoundError(NotFoundError):
    code = "NODE_NOT_FOUND"


class ParentNodeNotFoundError(NotFoundError):
    code = "PARENT_NODE_NOT_FOUND"


class MetaPinNotFoundError(NotFoundError):
    code = "META_PIN_NOT_FOUND"


class InvalidStateTransitionError(DatabaseError):
    code = "INVALID_STATE_TRANSITION"


def new_id() -> str:
    return str(uuid.uuid4())


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class Database:
    def __init__(self, path: Path | str, trace: Callable[[str], None] | None = None):
        self.path = Path(path)
        self.trace = trace  # observabilité : reçoit chaque requête SQL exécutée

    # ------------------------------------------------------------------ infra
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, isolation_level=None, timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        if self.trace is not None:
            conn.set_trace_callback(self.trace)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")

    def initialize(self) -> Database:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
            conn.executescript(DDL)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return self

    def journal_mode(self) -> str:
        with self.connection() as conn:
            return conn.execute("PRAGMA journal_mode").fetchone()[0]

    # --------------------------------------------------------------- sessions
    def create_session(self, payload: SessionCreate, routing_config: dict[str, Any]) -> SessionBootstrap:
        """Crée atomiquement session + entités + Nœud 0 (state_override, committed) + node_states initial."""
        session_id, root_id = new_id(), new_id()
        entities = [
            Entity(
                id=new_id(),
                session_id=session_id,
                name=e.name,
                invariants=e.invariants,
                initial_state=e.initial_state,
                initial_agendas=e.initial_agendas,
                sprite_manifest=e.sprite_manifest,
            )
            for e in payload.entities
        ]
        world_state, npc_agendas = build_initial_state(entities)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO sessions (id, title, routing_config_json) VALUES (?, ?, ?)",
                (session_id, payload.title, _dumps(routing_config)),
            )
            conn.executemany(
                "INSERT INTO entities (id, session_id, name, invariants_json, initial_state_json,"
                " initial_agendas_json, sprite_manifest_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        e.id, session_id, e.name, _dumps(e.invariants), _dumps(e.initial_state),
                        _dumps(e.initial_agendas), _dumps(e.sprite_manifest) if e.sprite_manifest is not None else None,
                    )
                    for e in entities
                ],
            )
            conn.execute(
                "INSERT INTO nodes (node_id, session_id, parent_id, node_type, sidecar_status, branch_label,"
                " assistant_output, xray_metadata_json) VALUES (?, ?, NULL, ?, ?, ?, '', ?)",
                (
                    root_id, session_id, NodeType.STATE_OVERRIDE, SidecarStatus.COMMITTED, None,
                    _dumps({"bootstrap": True}),
                ),
            )
            self._insert_node_state(conn, root_id, world_state, npc_agendas)
            conn.execute("UPDATE sessions SET root_node_id = ? WHERE id = ?", (root_id, session_id))
            session = self._get_session(conn, session_id)
            root_node = self._get_node(conn, root_id)
            root_state = self._get_node_state(conn, root_id)
        assert root_state is not None
        return SessionBootstrap(session=session, entities=entities, root_node=root_node, root_state=root_state)

    def get_session(self, session_id: str) -> Session:
        with self.connection() as conn:
            return self._get_session(conn, session_id)

    def list_entities(self, session_id: str) -> list[Entity]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM entities WHERE session_id = ? ORDER BY rowid", (session_id,))
            return [_row_to_entity(row) for row in rows]

    # ------------------------------------------------------------------ nodes
    def create_node(self, payload: NodeCreate) -> Node:
        """Insère un nœud enfant en `pending`. Son état sera écrit par le Sidecar (commit/fail)."""
        node_id = new_id()
        try:
            with self.transaction() as conn:
                self._insert_node(conn, node_id, payload)
                return self._get_node(conn, node_id)
        except sqlite3.IntegrityError as exc:
            self._raise_insert_error(exc, payload)

    @staticmethod
    def _insert_node(conn: sqlite3.Connection, node_id: str, payload: NodeCreate) -> None:
        conn.execute(
            "INSERT INTO nodes (node_id, session_id, parent_id, node_type, sidecar_status, branch_label,"
            " user_raw_input, user_sublimated_text, assistant_output, xray_metadata_json)"
            " VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)",
            (
                node_id, payload.session_id, payload.parent_id, payload.node_type, payload.branch_label,
                payload.user_raw_input, payload.user_sublimated_text, payload.assistant_output,
                _dumps(payload.xray_metadata),
            ),
        )

    def _raise_insert_error(self, exc: sqlite3.IntegrityError, payload: NodeCreate) -> NoReturn:
        if "FOREIGN KEY" in str(exc):
            with self.connection() as conn:
                parent_exists = conn.execute("SELECT 1 FROM nodes WHERE node_id = ?", (payload.parent_id,)).fetchone()
            if not parent_exists:
                raise ParentNodeNotFoundError(f"parent node not found: {payload.parent_id}") from exc
            raise SessionNotFoundError(f"session not found: {payload.session_id}") from exc
        raise exc

    def get_node(self, node_id: str) -> Node:
        with self.connection() as conn:
            return self._get_node(conn, node_id)

    def get_ancestor_ids(self, node_id: str) -> list[str]:
        """Lignée ordonnée racine → nœud (inclus), via CTE récursive (§7.2)."""
        with self.connection() as conn:
            ids = [row[0] for row in conn.execute(ANCESTORS_CTE, {"target_node_id": node_id})]
        if not ids:
            raise NodeNotFoundError(f"node not found: {node_id}")
        return ids

    def create_node_with_state(
        self, payload: NodeCreate, world_state: dict[str, Any], npc_agendas: dict[str, Any]
    ) -> tuple[Node, NodeState]:
        """Nœud + node_states + `committed` en une transaction (state_override, report d'état sans Sidecar)."""
        node_id = new_id()
        try:
            with self.transaction() as conn:
                self._insert_node(conn, node_id, payload)
                self._insert_node_state(conn, node_id, world_state, npc_agendas)
                conn.execute("UPDATE nodes SET sidecar_status = 'committed' WHERE node_id = ?", (node_id,))
                node, state = self._get_node(conn, node_id), self._get_node_state(conn, node_id)
        except sqlite3.IntegrityError as exc:
            self._raise_insert_error(exc, payload)
        assert state is not None
        return node, state

    def get_lineage(self, node_id: str) -> list[Node]:
        """Nœuds de la racine au nœud (inclus), dans l'ordre de la CTE ancestrale."""
        ids = self.get_ancestor_ids(node_id)
        with self.connection() as conn:
            return [self._get_node(conn, i) for i in ids]

    def get_children(self, node_id: str) -> list[Node]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT node_id FROM nodes WHERE parent_id = ? ORDER BY created_at, rowid", (node_id,)
            ).fetchall()
            return [self._get_node(conn, row[0]) for row in rows]

    def list_sessions(self) -> list[Session]:
        with self.connection() as conn:
            rows = conn.execute("SELECT id FROM sessions ORDER BY created_at DESC, rowid DESC").fetchall()
            return [self._get_session(conn, row[0]) for row in rows]

    def list_active_meta_pins(self, session_id: str) -> list[MetaPin]:
        """Méta-pins injectés dans le Bloc 3 (toutes branches de la session confondues)."""
        return [pin for pin in self.list_meta_pins(session_id) if pin.is_active_in_prompt]

    # -------------------------------------------------------------- meta_pins
    def list_meta_pins(self, session_id: str) -> list[MetaPin]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM meta_pins WHERE session_id = ? ORDER BY rowid", (session_id,)).fetchall()
        return [_row_to_meta_pin(r) for r in rows]

    def create_meta_pin(self, source_node_id: str, extracted_fact: str, active: bool = True) -> MetaPin:
        pin_id = new_id()
        with self.transaction() as conn:
            node = self._get_node(conn, source_node_id)  # 404 si le nœud source n'existe pas
            conn.execute(
                "INSERT INTO meta_pins (id, session_id, source_node_id, extracted_fact, is_active_in_prompt)"
                " VALUES (?, ?, ?, ?, ?)",
                (pin_id, node.session_id, source_node_id, extracted_fact, int(active)),
            )
            return self._get_meta_pin(conn, pin_id)

    def update_meta_pin(self, pin_id: str, *, extracted_fact: str | None = None, active: bool | None = None) -> MetaPin:
        with self.transaction() as conn:
            self._get_meta_pin(conn, pin_id)
            if extracted_fact is not None:
                conn.execute("UPDATE meta_pins SET extracted_fact = ? WHERE id = ?", (extracted_fact, pin_id))
            if active is not None:
                conn.execute("UPDATE meta_pins SET is_active_in_prompt = ? WHERE id = ?", (int(active), pin_id))
            return self._get_meta_pin(conn, pin_id)

    def delete_meta_pin(self, pin_id: str) -> None:
        with self.transaction() as conn:
            self._get_meta_pin(conn, pin_id)
            conn.execute("DELETE FROM meta_pins WHERE id = ?", (pin_id,))

    @staticmethod
    def _get_meta_pin(conn: sqlite3.Connection, pin_id: str) -> MetaPin:
        row = conn.execute("SELECT * FROM meta_pins WHERE id = ?", (pin_id,)).fetchone()
        if row is None:
            raise MetaPinNotFoundError(f"meta pin not found: {pin_id}")
        return _row_to_meta_pin(row)

    def get_tree(self, session_id: str) -> list[TreeNode]:
        """Projection légère du DAG (DAG-01) : ni xray_metadata_json ni node_states ne sont lus."""
        with self.connection() as conn:
            self._get_session(conn, session_id)  # 404 si la session n'existe pas
            rows = conn.execute(
                "SELECT node_id, parent_id, node_type, branch_label, sidecar_status, created_at,"
                " substr(CASE WHEN assistant_output <> '' THEN assistant_output"
                "             ELSE COALESCE(user_raw_input, '') END, 1, ?) AS excerpt_source"
                " FROM nodes WHERE session_id = ? ORDER BY created_at, rowid",
                (EXCERPT_SOURCE_CHARS, session_id),
            ).fetchall()
        return [
            TreeNode(
                node_id=r["node_id"], parent_id=r["parent_id"], node_type=r["node_type"],
                branch_label=r["branch_label"], sidecar_status=r["sidecar_status"], created_at=r["created_at"],
                excerpt=make_excerpt(r["excerpt_source"]),
                actions_locked=r["sidecar_status"] == SidecarStatus.PENDING,
            )
            for r in rows
        ]

    def has_pending_sidecar(self, session_id: str) -> bool:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM nodes WHERE session_id = ? AND sidecar_status = 'pending' LIMIT 1", (session_id,)
            ).fetchone()
        return row is not None

    # ------------------------------------------------------------ node_states
    def get_node_state(self, node_id: str) -> NodeState | None:
        with self.connection() as conn:
            return self._get_node_state(conn, node_id)

    def commit_node_state(self, node_id: str, world_state: dict[str, Any], npc_agendas: dict[str, Any]) -> NodeState:
        """Écriture Sidecar : insère node_states puis bascule le nœud `pending -> committed` (atomique)."""
        return self._finalize_node_state(node_id, SidecarStatus.COMMITTED, world_state, npc_agendas)

    def fail_node_state(self, node_id: str) -> NodeState:
        """Échec Sidecar : clone l'état T-1 du parent dans node_states pour T et marque `failed` (§7.4)."""
        node = self.get_node(node_id)
        if node.parent_id is None:
            raise InvalidStateTransitionError("root node cannot fail: it is bootstrapped committed")
        parent_state = self.get_node_state(node.parent_id)
        if parent_state is None:
            raise InvalidStateTransitionError(f"parent {node.parent_id} has no node_states to clone")
        return self._finalize_node_state(
            node_id, SidecarStatus.FAILED, parent_state.world_state, parent_state.npc_agendas
        )

    def _finalize_node_state(
        self, node_id: str, status: SidecarStatus, world_state: dict[str, Any], npc_agendas: dict[str, Any]
    ) -> NodeState:
        with self.transaction() as conn:
            node = self._get_node(conn, node_id)
            if node.sidecar_status is not SidecarStatus.PENDING:
                raise InvalidStateTransitionError(
                    f"node {node_id} is already {node.sidecar_status.value}; node_states is write-once"
                )
            self._insert_node_state(conn, node_id, world_state, npc_agendas)
            conn.execute("UPDATE nodes SET sidecar_status = ? WHERE node_id = ?", (status, node_id))
            state = self._get_node_state(conn, node_id)
        assert state is not None
        return state

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _insert_node_state(
        conn: sqlite3.Connection, node_id: str, world_state: dict[str, Any], npc_agendas: dict[str, Any]
    ) -> None:
        conn.execute(
            "INSERT INTO node_states (node_id, world_state_json, npc_agendas_json) VALUES (?, ?, ?)",
            (node_id, _dumps(world_state), _dumps(npc_agendas)),
        )

    @staticmethod
    def _get_session(conn: sqlite3.Connection, session_id: str) -> Session:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise SessionNotFoundError(f"session not found: {session_id}")
        return Session(
            id=row["id"],
            title=row["title"],
            root_node_id=row["root_node_id"],
            created_at=row["created_at"],
            routing_config=json.loads(row["routing_config_json"]),
        )

    @staticmethod
    def _get_node(conn: sqlite3.Connection, node_id: str) -> Node:
        row = conn.execute("SELECT * FROM nodes WHERE node_id = ?", (node_id,)).fetchone()
        if row is None:
            raise NodeNotFoundError(f"node not found: {node_id}")
        return Node(
            node_id=row["node_id"],
            session_id=row["session_id"],
            parent_id=row["parent_id"],
            node_type=row["node_type"],
            sidecar_status=row["sidecar_status"],
            branch_label=row["branch_label"],
            user_raw_input=row["user_raw_input"],
            user_sublimated_text=row["user_sublimated_text"],
            assistant_output=row["assistant_output"],
            xray_metadata=json.loads(row["xray_metadata_json"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _get_node_state(conn: sqlite3.Connection, node_id: str) -> NodeState | None:
        row = conn.execute("SELECT * FROM node_states WHERE node_id = ?", (node_id,)).fetchone()
        if row is None:
            return None
        return NodeState(
            node_id=row["node_id"],
            world_state=json.loads(row["world_state_json"]),
            npc_agendas=json.loads(row["npc_agendas_json"]),
            committed_at=row["committed_at"],
        )


def _row_to_entity(row: sqlite3.Row) -> Entity:
    return Entity(
        id=row["id"],
        session_id=row["session_id"],
        name=row["name"],
        invariants=json.loads(row["invariants_json"]),
        initial_state=json.loads(row["initial_state_json"]),
        initial_agendas=json.loads(row["initial_agendas_json"]),
        sprite_manifest=json.loads(row["sprite_manifest_json"]) if row["sprite_manifest_json"] else None,
    )


def _row_to_meta_pin(row: sqlite3.Row) -> MetaPin:
    return MetaPin(id=row["id"], session_id=row["session_id"], source_node_id=row["source_node_id"],
                   extracted_fact=row["extracted_fact"], is_active_in_prompt=bool(row["is_active_in_prompt"]))
