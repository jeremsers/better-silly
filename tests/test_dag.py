"""CORE-02 — Couche SQLite & Traversée DAG."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from backend.database import (
    Database,
    InvalidStateTransitionError,
    NodeNotFoundError,
    ParentNodeNotFoundError,
)
from backend.models.dag import NodeCreate, NodeType, SessionBootstrap, SessionCreate, SidecarStatus
from backend.main import create_app

ROUTING = {"modules": {"module_c_narrator": {"primary": {"type": "local_llama_server", "slot": 0}}}}


@pytest.fixture
def db(tmp_path: Path) -> Database:
    return Database(tmp_path / "dag.sqlite").initialize()


def _bootstrap(db: Database, title: str = "Campagne") -> SessionBootstrap:
    return db.create_session(SessionCreate(title=title), ROUTING)


def _turn(db: Database, session_id: str, parent_id: str, text: str) -> str:
    node = db.create_node(
        NodeCreate(session_id=session_id, parent_id=parent_id, user_raw_input=f"in:{text}", assistant_output=text)
    )
    return node.node_id


def test_sqlite_runs_in_wal_mode(db: Database) -> None:
    assert db.journal_mode() == "wal"


def test_dag_linear_ancestors(db: Database) -> None:
    boot = _bootstrap(db)
    sid, root = boot.session.id, boot.root_node.node_id
    n1 = _turn(db, sid, root, "1")
    n2 = _turn(db, sid, n1, "2")
    n3 = _turn(db, sid, n2, "3")

    assert db.get_ancestor_ids(root) == [root]
    assert db.get_ancestor_ids(n3) == [root, n1, n2, n3]  # ordonné racine -> nœud courant

    # Une bifurcation depuis n1 n'hérite pas de la branche sœur.
    n2b = _turn(db, sid, n1, "2b")
    assert db.get_ancestor_ids(n2b) == [root, n1, n2b]
    assert n2 not in db.get_ancestor_ids(n2b)

    with pytest.raises(NodeNotFoundError):
        db.get_ancestor_ids("does-not-exist")


def test_node_states_decoupled_commit(db: Database) -> None:
    boot = _bootstrap(db)
    sid, root = boot.session.id, boot.root_node.node_id
    node_id = _turn(db, sid, root, "Julien recule d'un pas.")

    # Le texte validé est immédiatement lisible ; l'état n'existe pas encore (Sidecar asynchrone).
    node = db.get_node(node_id)
    assert node.assistant_output == "Julien recule d'un pas."
    assert node.sidecar_status is SidecarStatus.PENDING
    assert db.get_node_state(node_id) is None
    assert db.has_pending_sidecar(sid)

    # Un passage à committed sans ligne node_states est refusé au niveau SQL (invariant 1:1).
    with db.connection() as conn, pytest.raises(sqlite3.IntegrityError, match="NODE_STATE_MISSING"):
        conn.execute("UPDATE nodes SET sidecar_status = 'committed' WHERE node_id = ?", (node_id,))

    world = {"entities": {}, "entities_overrides": {}, "scene": {"lieu": "Taverne"}}
    state = db.commit_node_state(node_id, world, {"julien": {"agenda_trahison": {"progress": 0.25}}})
    assert state.world_state == world
    committed = db.get_node(node_id)
    assert committed.sidecar_status is SidecarStatus.COMMITTED
    assert committed.assistant_output == node.assistant_output  # contenu du nœud intact
    assert not db.has_pending_sidecar(sid)

    # node_states est en écriture unique ; le nœud est immuable.
    with pytest.raises(InvalidStateTransitionError):
        db.commit_node_state(node_id, {"x": {}}, {})
    with db.connection() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="IMMUTABLE_NODE_STATE"):
            conn.execute("UPDATE node_states SET world_state_json = '{}' WHERE node_id = ?", (node_id,))
        with pytest.raises(sqlite3.IntegrityError, match="IMMUTABLE_NODE"):
            conn.execute("UPDATE nodes SET assistant_output = 'réécrit' WHERE node_id = ?", (node_id,))
        with pytest.raises(sqlite3.IntegrityError, match="INVALID_SIDECAR_TRANSITION"):
            conn.execute("UPDATE nodes SET sidecar_status = 'pending' WHERE node_id = ?", (node_id,))


def test_sidecar_failure_clones_parent_state(db: Database) -> None:
    boot = _bootstrap(db)
    sid, root = boot.session.id, boot.root_node.node_id
    n1 = _turn(db, sid, root, "1")
    state = db.fail_node_state(n1)
    assert db.get_node(n1).sidecar_status is SidecarStatus.FAILED
    assert state.world_state == boot.root_state.world_state
    assert state.npc_agendas == boot.root_state.npc_agendas


def test_root_node_uniqueness_constraint(db: Database) -> None:
    a = _bootstrap(db, "A")
    b = _bootstrap(db, "B")
    with db.connection() as conn:
        # 1) Une seule racine (parent_id NULL) par session.
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            conn.execute(
                "INSERT INTO nodes (node_id, session_id, parent_id, node_type, assistant_output, xray_metadata_json)"
                " VALUES ('second-root', ?, NULL, 'state_override', '', '{}')",
                (a.session.id,),
            )
        # 2) root_node_id est UNIQUE entre sessions.
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            conn.execute(
                "INSERT INTO sessions (id, title, root_node_id, routing_config_json) VALUES ('s3', 'C', ?, '{}')",
                (a.root_node.node_id,),
            )
        # 3) root_node_id est verrouillé une fois posé.
        with pytest.raises(sqlite3.IntegrityError, match="ROOT_NODE_LOCKED"):
            conn.execute(
                "UPDATE sessions SET root_node_id = ? WHERE id = ?", (b.root_node.node_id, a.session.id)
            )
        # 3b) root_node_id ne peut désigner que la racine (sans parent) de sa propre session.
        conn.execute("INSERT INTO sessions (id, title, routing_config_json) VALUES ('s4', 'D', '{}')")
        with pytest.raises(sqlite3.IntegrityError, match="INVALID_ROOT_NODE"):
            conn.execute("UPDATE sessions SET root_node_id = ? WHERE id = 's4'", (b.root_node.node_id,))
        # 4) Un nœud ne peut pas se rattacher à un parent d'une autre session.
        with pytest.raises(sqlite3.IntegrityError, match="PARENT_SESSION_MISMATCH"):
            conn.execute(
                "INSERT INTO nodes (node_id, session_id, parent_id, assistant_output, xray_metadata_json)"
                " VALUES ('cross', ?, ?, '', '{}')",
                (b.session.id, a.root_node.node_id),
            )


def test_missing_parent_raises_integrity_error_mapped_to_404(tmp_path: Path, config_env: Path) -> None:
    db = Database(tmp_path / "orchestrator.sqlite").initialize()
    boot = _bootstrap(db)
    with pytest.raises(ParentNodeNotFoundError) as excinfo:
        db.create_node(NodeCreate(session_id=boot.session.id, parent_id="ghost", assistant_output="x"))
    assert isinstance(excinfo.value.__cause__, sqlite3.IntegrityError)

    app = create_app(env_file=config_env)

    @app.post("/_test/nodes")
    def _create(payload: NodeCreate, request: Request) -> dict:
        return request.app.state.db.create_node(payload).model_dump(mode="json")

    with TestClient(app) as client:
        sid = client.post("/sessions", json={"title": "T"}).json()["session"]["id"]
        response = client.post("/_test/nodes", json={"session_id": sid, "parent_id": "ghost"})
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "PARENT_NODE_NOT_FOUND"
        assert client.get("/nodes/ghost/ancestors").status_code == 404
        assert client.get("/sessions/ghost").status_code == 404


def test_node_type_invariants_enforced_in_sql(db: Database) -> None:
    boot = _bootstrap(db)
    with db.connection() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            conn.execute(
                "INSERT INTO nodes (node_id, session_id, parent_id, node_type, assistant_output, xray_metadata_json)"
                " VALUES ('so', ?, ?, 'state_override', 'non vide', '{}')",
                (boot.session.id, boot.root_node.node_id),
            )
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            conn.execute(
                "INSERT INTO nodes (node_id, session_id, parent_id, node_type, user_raw_input, assistant_output,"
                " xray_metadata_json) VALUES ('npc', ?, ?, 'npc_initiative', 'saisie', 'x', '{}')",
                (boot.session.id, boot.root_node.node_id),
            )
    npc = db.create_node(
        NodeCreate(
            session_id=boot.session.id, parent_id=boot.root_node.node_id,
            node_type=NodeType.NPC_INITIATIVE, assistant_output="Julien s'approche.",
        )
    )
    assert npc.user_raw_input is None


def test_session_creation_bootstraps_committed_root_node(config_env: Path) -> None:
    payload = {
        "title": "La Clé Ruinée",
        "entities": [
            {
                "name": "Julien",
                "invariants": {"core_traits": ["Rusé", "Loyal envers sa sœur"]},
                "initial_state": {"location": "Boutique", "emotional_vector": {"peur": 0.4, "colere": 0.1}},
                "initial_agendas": {"agenda_trahison_julien": {"target": "Joueur", "progress": 0.0, "threshold": 0.8}},
            },
            {"name": "Capitaine Valer", "initial_state": {"location": "Poste_de_Garde"}},
        ],
    }
    with TestClient(create_app(env_file=config_env)) as client:
        response = client.post("/sessions", json=payload)
        assert response.status_code == 201, response.text
        body = response.json()
        session, root, state = body["session"], body["root_node"], body["root_state"]

        assert session["root_node_id"] == root["node_id"]
        assert root["parent_id"] is None
        assert root["node_type"] == "state_override"
        assert root["sidecar_status"] == "committed"
        assert root["assistant_output"] == ""
        assert session["routing_config"]["modules"]["module_c_narrator"]["primary"]["slot"] == 0

        julien, valer = body["entities"]
        assert state["node_id"] == root["node_id"]
        assert state["world_state"]["entities"][julien["id"]] == {
            "location": "Boutique", "emotional_vector": {"peur": 0.4, "colere": 0.1}, "name": "Julien",
        }
        assert state["world_state"]["entities"][valer["id"]]["location"] == "Poste_de_Garde"
        assert state["world_state"]["entities_overrides"] == {}
        assert state["npc_agendas"][julien["id"]]["agenda_trahison_julien"]["threshold"] == 0.8

        db: Database = client.app.state.db
        assert db.get_ancestor_ids(root["node_id"]) == [root["node_id"]]
        assert not db.has_pending_sidecar(session["id"])
        assert client.get(f"/sessions/{session['id']}").json()["root_node_id"] == root["node_id"]

        # Collections mutables sous forme de tableau refusées (invariant RFC 7396).
        bad = {"title": "X", "entities": [{"name": "Y", "initial_state": {"inventaire": ["torche"]}}]}
        assert client.post("/sessions", json=bad).status_code == 422


def test_session_bootstrap_is_atomic(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(Database, "_insert_node_state", staticmethod(boom))
    with pytest.raises(RuntimeError):
        _bootstrap(db)
    with db.connection() as conn:
        for table in ("sessions", "entities", "nodes", "node_states"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table
