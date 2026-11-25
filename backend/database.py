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
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, NoReturn

from backend.models.dag import (
    Entity,
    EntityCreate,
    EntityUpdate,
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

SCHEMA_VERSION = 4

# Migrations additives (ALTER TABLE) pour les bases créées par une version antérieure du schéma.
# v2 (MOD-E1) : métadonnées du Sidecar, écrites dans la même transaction que l'état (nodes est immuable).
MIGRATIONS: dict[int, tuple[str, str, str]] = {
    2: ("node_states", "sidecar_metadata_json",
        "ALTER TABLE node_states ADD COLUMN sidecar_metadata_json TEXT NOT NULL DEFAULT '{}'"
        " CHECK (json_valid(sidecar_metadata_json))"),
    # v3 (MOD-A1) : suppression logique des entités engagées dans des nœuds passés.
    3: ("entities", "deleted_at", "ALTER TABLE entities ADD COLUMN deleted_at TIMESTAMP"),
    # v4 (COG-02) : trace RAG du tour (Bloc 3 injecté, évictions, cooldown), écrite à l'insertion du nœud.
    4: ("nodes", "rag_trace_json",
        "ALTER TABLE nodes ADD COLUMN rag_trace_json TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(rag_trace_json))"),
}

# Immuabilité du contenu d'un nœud (trace RAG comprise, v4) ; recréé lors de la migration v4.
NODES_IMMUTABLE_TRIGGER = """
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
  OR NEW.rag_trace_json IS NOT OLD.rag_trace_json
BEGIN
    SELECT RAISE(ABORT, 'IMMUTABLE_NODE: node content cannot be updated');
END;
"""

# Export / import de campagne (MVP-02) : colonnes explicites, indépendantes de l'ordre physique
# (les colonnes ajoutées par migration ALTER TABLE sont en fin de table sur les bases anciennes).
SNAPSHOT_COLUMNS: dict[str, tuple[str, ...]] = {
    "sessions": ("id", "title", "root_node_id", "created_at", "routing_config_json"),
    "entities": ("id", "session_id", "name", "invariants_json", "initial_state_json", "initial_agendas_json",
                 "sprite_manifest_json", "deleted_at"),
    "nodes": ("node_id", "session_id", "parent_id", "node_type", "sidecar_status", "branch_label", "user_raw_input",
              "user_sublimated_text", "assistant_output", "xray_metadata_json", "created_at", "rag_trace_json"),
    "node_states": ("node_id", "world_state_json", "npc_agendas_json", "committed_at", "sidecar_metadata_json"),
    "meta_pins": ("id", "session_id", "source_node_id", "extracted_fact", "is_active_in_prompt"),
}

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
    sprite_manifest_json TEXT CHECK (sprite_manifest_json IS NULL OR json_valid(sprite_manifest_json)),
    deleted_at TIMESTAMP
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
    rag_trace_json TEXT NOT NULL DEFAULT '{{}}' CHECK (json_valid(rag_trace_json)),
    CHECK (node_type <> 'state_override' OR assistant_output = ''),
    CHECK (node_type <> 'npc_initiative' OR user_raw_input IS NULL)
);

CREATE TABLE IF NOT EXISTS node_states (
    node_id TEXT PRIMARY KEY REFERENCES nodes(node_id) ON DELETE CASCADE,
    world_state_json TEXT NOT NULL CHECK (json_valid(world_state_json)),
    npc_agendas_json TEXT NOT NULL CHECK (json_valid(npc_agendas_json)),
    committed_at TIMESTAMP DEFAULT {_NOW_MS},
    sidecar_metadata_json TEXT NOT NULL DEFAULT '{{}}' CHECK (json_valid(sidecar_metadata_json))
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


class EntityNotFoundError(NotFoundError):
    code = "ENTITY_NOT_FOUND"


class EntityArchivedError(DatabaseError):
    code = "ENTITY_ARCHIVED"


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
            previous = conn.execute("PRAGMA user_version").fetchone()[0]
            conn.executescript(DDL)
            for version in sorted(MIGRATIONS):
                table, column, statement = MIGRATIONS[version]
                columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                if column not in columns:
                    conn.execute(statement)
            if previous < 4:  # v4 : l'immuabilité couvre aussi la trace RAG
                conn.execute("DROP TRIGGER IF EXISTS trg_nodes_immutable")
            conn.executescript(NODES_IMMUTABLE_TRIGGER)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return self

    # ------------------------------------------------- export / import (MVP-02)
    def export_session_rows(self, session_id: str) -> dict[str, list[dict[str, Any]]]:
        """Lignes brutes d'une session (toutes tables), dans un ordre réinsérable (parents avant enfants)."""
        with self.connection() as conn:
            self._get_session(conn, session_id)  # 404 si inconnue
            return _snapshot_rows(conn, session_id)

    def import_session_rows(self, snapshot: dict[str, list[dict[str, Any]]]) -> Session:
        """Réinsère une session complète en une transaction (statuts et horodatages d'origine conservés)."""
        with self.transaction() as conn:
            _insert_snapshot(conn, snapshot)
            return self._get_session(conn, snapshot["sessions"][0]["id"])

    def session_titles(self) -> set[str]:
        with self.connection() as conn:
            return {row[0] for row in conn.execute("SELECT title FROM sessions")}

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
                initial_agendas=e.agendas_state(),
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

    def list_entities(self, session_id: str, include_deleted: bool = False) -> list[Entity]:
        """Entités de la session ; les entités archivées (soft delete) sont exclues par défaut (et du Bloc 1)."""
        query = "SELECT * FROM entities WHERE session_id = ?" + ("" if include_deleted else " AND deleted_at IS NULL")
        with self.connection() as conn:
            rows = conn.execute(query + " ORDER BY rowid", (session_id,))
            return [_row_to_entity(row) for row in rows]

    # --------------------------------------------------------------- entities
    def get_entity(self, entity_id: str) -> Entity:
        with self.connection() as conn:
            return self._get_entity(conn, entity_id)

    def create_entity(self, session_id: str, payload: EntityCreate) -> Entity:
        entity_id = new_id()
        with self.transaction() as conn:
            self._get_session(conn, session_id)
            conn.execute(
                "INSERT INTO entities (id, session_id, name, invariants_json, initial_state_json, initial_agendas_json,"
                " sprite_manifest_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (entity_id, session_id, payload.name, _dumps(payload.invariants), _dumps(payload.initial_state),
                 _dumps(payload.agendas_state()),
                 _dumps(payload.sprite_manifest) if payload.sprite_manifest is not None else None),
            )
            return self._get_entity(conn, entity_id)

    def create_and_introduce_entities(
        self, session_id: str, payloads: list[EntityCreate], node_id: str, xray_metadata: dict[str, Any],
        sidecar_metadata: dict[str, Any],
    ) -> tuple[list[Entity], Node, NodeState]:
        """Forge interne (EXT-02) : entités créées et introduites dans UN nœud enfant `state_override`, en une
        seule transaction (tout ou rien). Le nœud source doit être commité (état existant)."""
        with self.transaction() as conn:
            self._get_session(conn, session_id)
            source = self._get_node(conn, node_id)
            state = self._get_node_state(conn, node_id)
            if source.session_id != session_id or state is None:
                raise InvalidStateTransitionError(f"node {node_id} is not a committed node of session {session_id}")
            entities = []
            for payload in payloads:
                entity_id = new_id()
                conn.execute(
                    "INSERT INTO entities (id, session_id, name, invariants_json, initial_state_json,"
                    " initial_agendas_json, sprite_manifest_json) VALUES (?, ?, ?, ?, ?, ?, NULL)",
                    (entity_id, session_id, payload.name, _dumps(payload.invariants), _dumps(payload.initial_state),
                     _dumps(payload.agendas_state())),
                )
                entities.append(self._get_entity(conn, entity_id))
            world_state = {**state.world_state, "entities": {
                **state.world_state.get("entities", {}),
                **{e.id: {**e.initial_state, "name": e.name} for e in entities}}}
            agendas = {**state.npc_agendas, **{e.id: e.initial_agendas for e in entities}}
            child_id = new_id()
            self._insert_node(conn, child_id, NodeCreate(
                session_id=session_id, parent_id=node_id, node_type=NodeType.STATE_OVERRIDE, assistant_output="",
                xray_metadata=xray_metadata))
            self._insert_node_state(conn, child_id, world_state, agendas, sidecar_metadata)
            conn.execute("UPDATE nodes SET sidecar_status = 'committed' WHERE node_id = ?", (child_id,))
            return entities, self._get_node(conn, child_id), self._get_node_state(conn, child_id)

    def update_entity(self, entity_id: str, payload: EntityUpdate) -> Entity:
        """Seuls les champs fournis sont écrits ; `sprite_manifest: null` efface le manifeste."""
        provided = payload.model_fields_set
        updates: list[tuple[str, Any]] = []
        if "name" in provided and payload.name is not None:
            updates.append(("name", payload.name))
        for field, column in (("invariants", "invariants_json"), ("initial_state", "initial_state_json")):
            value = getattr(payload, field)
            if field in provided and value is not None:
                updates.append((column, _dumps(value)))
        if "initial_agendas" in provided and payload.initial_agendas is not None:
            updates.append(("initial_agendas_json",
                            _dumps({key: agenda.to_state() for key, agenda in payload.initial_agendas.items()})))
        if "sprite_manifest" in provided:
            manifest = payload.sprite_manifest
            updates.append(("sprite_manifest_json", _dumps(manifest) if manifest is not None else None))
        with self.transaction() as conn:
            entity = self._get_entity(conn, entity_id)
            if entity.deleted_at is not None:
                raise EntityArchivedError(f"entity {entity_id} is archived (soft deleted)")
            for column, value in updates:  # noms de colonnes issus de la liste fermée ci-dessus
                conn.execute(f"UPDATE entities SET {column} = ? WHERE id = ?", (value, entity_id))
            return self._get_entity(conn, entity_id)

    def is_entity_engaged(self, entity_id: str) -> bool:
        """Vrai si l'entité figure dans l'état (World State ou agendas) d'au moins un nœud de sa session."""
        with self.connection() as conn:
            entity = self._get_entity(conn, entity_id)
            key = '"' + entity_id.replace('"', '""') + '"'
            row = conn.execute(
                "SELECT 1 FROM node_states ns JOIN nodes n ON n.node_id = ns.node_id WHERE n.session_id = ?"
                " AND (json_extract(ns.world_state_json, ?) IS NOT NULL OR json_extract(ns.npc_agendas_json, ?) IS NOT NULL)"
                " LIMIT 1",
                (entity.session_id, f"$.entities.{key}", f"$.{key}"),
            ).fetchone()
        return row is not None

    def delete_entity(self, entity_id: str) -> str:
        """Suppression logique si l'entité est engagée dans l'historique (lisibilité des nœuds), physique sinon."""
        engaged = self.is_entity_engaged(entity_id)
        with self.transaction() as conn:
            entity = self._get_entity(conn, entity_id)
            if entity.deleted_at is not None:
                return "soft"
            if engaged:
                conn.execute(f"UPDATE entities SET deleted_at = {_NOW_MS} WHERE id = ?", (entity_id,))
                return "soft"
            conn.execute("DELETE FROM entities WHERE id = ?", (entity_id,))
            return "hard"

    @staticmethod
    def _get_entity(conn: sqlite3.Connection, entity_id: str) -> Entity:
        row = conn.execute("SELECT * FROM entities WHERE id = ?", (entity_id,)).fetchone()
        if row is None:
            raise EntityNotFoundError(f"entity not found: {entity_id}")
        return _row_to_entity(row)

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
            " user_raw_input, user_sublimated_text, assistant_output, xray_metadata_json, rag_trace_json)"
            " VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?)",
            (
                node_id, payload.session_id, payload.parent_id, payload.node_type, payload.branch_label,
                payload.user_raw_input, payload.user_sublimated_text, payload.assistant_output,
                _dumps(payload.xray_metadata), _dumps(payload.rag_trace),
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
        self, payload: NodeCreate, world_state: dict[str, Any], npc_agendas: dict[str, Any],
        sidecar_metadata: dict[str, Any] | None = None,
    ) -> tuple[Node, NodeState]:
        """Nœud + node_states + `committed` en une transaction (state_override, report d'état sans Sidecar)."""
        node_id = new_id()
        try:
            with self.transaction() as conn:
                self._insert_node(conn, node_id, payload)
                self._insert_node_state(conn, node_id, world_state, npc_agendas, sidecar_metadata)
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

    def list_pending_node_ids(self) -> list[str]:
        with self.connection() as conn:
            rows = conn.execute("SELECT node_id FROM nodes WHERE sidecar_status = 'pending' ORDER BY created_at, rowid")
            return [row[0] for row in rows]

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

    def commit_node_state(self, node_id: str, world_state: dict[str, Any], npc_agendas: dict[str, Any],
                          sidecar_metadata: dict[str, Any] | None = None) -> NodeState:
        """Écriture Sidecar : insère node_states puis bascule le nœud `pending -> committed` (atomique)."""
        return self._finalize_node_state(node_id, SidecarStatus.COMMITTED, world_state, npc_agendas, sidecar_metadata)

    def fail_node_state(self, node_id: str, sidecar_metadata: dict[str, Any] | None = None) -> NodeState:
        """Échec Sidecar : clone l'état T-1 du parent dans node_states pour T et marque `failed` (§7.4)."""
        node = self.get_node(node_id)
        if node.parent_id is None:
            raise InvalidStateTransitionError("root node cannot fail: it is bootstrapped committed")
        parent_state = self.get_node_state(node.parent_id)
        if parent_state is None:
            raise InvalidStateTransitionError(f"parent {node.parent_id} has no node_states to clone")
        return self._finalize_node_state(
            node_id, SidecarStatus.FAILED, parent_state.world_state, parent_state.npc_agendas, sidecar_metadata
        )

    def _finalize_node_state(
        self, node_id: str, status: SidecarStatus, world_state: dict[str, Any], npc_agendas: dict[str, Any],
        sidecar_metadata: dict[str, Any] | None = None,
    ) -> NodeState:
        with self.transaction() as conn:
            node = self._get_node(conn, node_id)
            if node.sidecar_status is not SidecarStatus.PENDING:
                raise InvalidStateTransitionError(
                    f"node {node_id} is already {node.sidecar_status.value}; node_states is write-once"
                )
            self._insert_node_state(conn, node_id, world_state, npc_agendas, sidecar_metadata)
            conn.execute("UPDATE nodes SET sidecar_status = ? WHERE node_id = ?", (status, node_id))
            state = self._get_node_state(conn, node_id)
        assert state is not None
        return state

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _insert_node_state(
        conn: sqlite3.Connection, node_id: str, world_state: dict[str, Any], npc_agendas: dict[str, Any],
        sidecar_metadata: dict[str, Any] | None = None,
    ) -> None:
        conn.execute(
            "INSERT INTO node_states (node_id, world_state_json, npc_agendas_json, sidecar_metadata_json)"
            " VALUES (?, ?, ?, ?)",
            (node_id, _dumps(world_state), _dumps(npc_agendas), _dumps(sidecar_metadata or {})),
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
            rag_trace=json.loads(row["rag_trace_json"] or "{}"),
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
            sidecar_metadata=json.loads(row["sidecar_metadata_json"]),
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
        deleted_at=row["deleted_at"],
    )


def _row_to_meta_pin(row: sqlite3.Row) -> MetaPin:
    return MetaPin(id=row["id"], session_id=row["session_id"], source_node_id=row["source_node_id"],
                   extracted_fact=row["extracted_fact"], is_active_in_prompt=bool(row["is_active_in_prompt"]))


# --------------------------------------------------------------------------- #
# Snapshots de session (MVP-02)
# --------------------------------------------------------------------------- #
class SnapshotError(DatabaseError):
    """Instantané de session incohérent (archive altérée) : DAG cassé, état manquant, références orphelines."""


def _rows(conn: sqlite3.Connection, table: str, where: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
    columns = SNAPSHOT_COLUMNS[table]
    query = f"SELECT {', '.join(columns)} FROM {table} WHERE {where}"
    return [dict(zip(columns, row)) for row in conn.execute(query, params)]


def topological_nodes(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ordre parent → enfants (BFS depuis l'unique racine) ; lève SnapshotError si le DAG est cassé."""
    by_id = {n["node_id"]: n for n in nodes}
    if len(by_id) != len(nodes):
        raise SnapshotError("duplicate node ids")
    roots = [n for n in nodes if n["parent_id"] is None]
    if len(roots) != 1:
        raise SnapshotError(f"expected exactly one root node, found {len(roots)}")
    children: dict[str, list[dict[str, Any]]] = {}
    for node in nodes:
        if node["parent_id"] is not None:
            if node["parent_id"] not in by_id:
                raise SnapshotError(f"node {node['node_id']} references a missing parent")
            children.setdefault(node["parent_id"], []).append(node)
    ordered, frontier = [], roots
    while frontier:
        ordered.extend(frontier)
        frontier = [c for n in frontier for c in sorted(children.get(n["node_id"], []),
                                                         key=lambda x: (x["created_at"] or "", x["node_id"]))]
    if len(ordered) != len(nodes):
        raise SnapshotError("nodes unreachable from the root (cycle or detached branch)")
    return ordered


def _snapshot_rows(conn: sqlite3.Connection, session_id: str) -> dict[str, list[dict[str, Any]]]:
    nodes = _rows(conn, "nodes", "session_id = ?", (session_id,))
    ordered = topological_nodes(nodes) if nodes else []
    rank = {n["node_id"]: i for i, n in enumerate(ordered)}
    states = _rows(conn, "node_states", "node_id IN (SELECT node_id FROM nodes WHERE session_id = ?)", (session_id,))
    return {  # ordre déterministe : export reproductible, comparaison exacte après réimport
        "sessions": _rows(conn, "sessions", "id = ?", (session_id,)),
        "entities": _rows(conn, "entities", "session_id = ? ORDER BY rowid", (session_id,)),
        "nodes": ordered,
        "node_states": sorted(states, key=lambda s: rank[s["node_id"]]),
        "meta_pins": _rows(conn, "meta_pins", "session_id = ? ORDER BY rowid", (session_id,)),
    }


def validate_snapshot(snapshot: dict[str, list[dict[str, Any]]]) -> None:
    """Invariants relationnels d'une session exportée, vérifiés avant toute écriture."""
    if len(snapshot.get("sessions", [])) != 1:
        raise SnapshotError("a campaign archive must contain exactly one session")
    session = snapshot["sessions"][0]
    session_id = session["id"]
    ordered = topological_nodes(snapshot["nodes"])
    if ordered[0]["node_id"] != session["root_node_id"]:
        raise SnapshotError("session root_node_id does not match the DAG root")
    node_ids = {n["node_id"] for n in snapshot["nodes"]}
    state_ids = [s["node_id"] for s in snapshot["node_states"]]
    if len(set(state_ids)) != len(state_ids) or not set(state_ids) <= node_ids:
        raise SnapshotError("node_states rows must be unique and reference session nodes")
    for node in snapshot["nodes"]:
        if node["session_id"] != session_id:
            raise SnapshotError(f"node {node['node_id']} belongs to another session")
        if node["sidecar_status"] != "pending" and node["node_id"] not in state_ids:
            raise SnapshotError(f"node {node['node_id']} is {node['sidecar_status']} but has no node_states row")
        if node["sidecar_status"] == "pending":
            raise SnapshotError(f"node {node['node_id']} is still pending (sidecar not committed)")
    for table in ("entities", "meta_pins"):
        if any(row["session_id"] != session_id for row in snapshot[table]):
            raise SnapshotError(f"{table} rows belong to another session")
    if any(pin["source_node_id"] not in node_ids for pin in snapshot["meta_pins"]):
        raise SnapshotError("meta_pins reference nodes outside the session")
    for table, rows in snapshot.items():
        for row in rows:
            for column, value in row.items():
                if column.endswith("_json") and value is not None:
                    try:
                        json.loads(value)
                    except (TypeError, ValueError) as exc:
                        raise SnapshotError(f"{table}.{column} is not valid JSON") from exc


def _insert_snapshot(conn: sqlite3.Connection, snapshot: dict[str, list[dict[str, Any]]]) -> None:
    validate_snapshot(snapshot)

    def insert(table: str, rows: list[dict[str, Any]], **forced: Any) -> None:
        columns = SNAPSHOT_COLUMNS[table]
        conn.executemany(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            [tuple(forced.get(c, row.get(c)) for c in columns) for row in rows],
        )

    session = snapshot["sessions"][0]
    insert("sessions", [session], root_node_id=None)  # posée après la racine (trigger de verrouillage)
    insert("entities", snapshot["entities"])
    insert("nodes", topological_nodes(snapshot["nodes"]))
    insert("node_states", snapshot["node_states"])
    insert("meta_pins", snapshot["meta_pins"])
    conn.execute("UPDATE sessions SET root_node_id = ? WHERE id = ?", (session["root_node_id"], session["id"]))


def write_snapshot_db(path: Path, snapshot: dict[str, list[dict[str, Any]]]) -> None:
    """Base SQLite isolée (même DDL, triggers et user_version) ne contenant que la session exportée."""
    database = Database(path).initialize()
    with database.transaction() as conn:
        _insert_snapshot(conn, snapshot)
    with database.connection() as conn:
        conn.execute("PRAGMA journal_mode = DELETE")  # fichier autonome, sans -wal / -shm


def read_snapshot_db(path: Path) -> tuple[int, dict[str, list[dict[str, Any]]]]:
    """(user_version d'origine, lignes) d'une base exportée ; migrée en place (ALTER additifs) si plus ancienne."""
    try:
        with closing(sqlite3.connect(path)) as conn:  # fermeture explicite (fichier temporaire supprimé ensuite)
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise SnapshotError("SQLite integrity_check failed")
            version = conn.execute("PRAGMA user_version").fetchone()[0]
    except sqlite3.DatabaseError as exc:
        raise SnapshotError(f"unreadable SQLite export: {exc}") from exc
    if version > SCHEMA_VERSION:
        return version, {}
    try:
        database = Database(path).initialize()
    except sqlite3.DatabaseError as exc:
        raise SnapshotError(f"unreadable SQLite export: {exc}") from exc
    with database.connection() as conn:
        sessions = [row[0] for row in conn.execute("SELECT id FROM sessions")]
        if len(sessions) != 1:
            raise SnapshotError(f"expected one session in the export, found {len(sessions)}")
        nodes = _rows(conn, "nodes", "session_id = ?", (sessions[0],))
        snapshot = _snapshot_rows(conn, sessions[0]) if nodes else {}
        if not nodes:
            raise SnapshotError("the exported session has no nodes")
    return version, snapshot
