"""DAG-01 — Visualisation & Navigation DAG (projection légère + verrouillage Fork / Multi-Roll)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.api.guards import require_unlocked
from backend.database import Database
from backend.main import create_app
from backend.models.dag import NodeCreate, NodeType, make_excerpt

TREE_KEYS = {"node_id", "parent_id", "node_type", "branch_label", "sidecar_status", "created_at", "excerpt",
             "actions_locked"}
LONG = "Julien   fouille\nle comptoir " + "avec une lenteur calculée, " * 20


@pytest.fixture
def client(config_env: Path):
    with TestClient(create_app(env_file=config_env)) as c:
        yield c


def _seed(db: Database) -> dict[str, str]:
    """root → a (long + X-Ray de 1 Mo) → b ; root → c (state_override) ; a → p (pending)."""
    boot = db.create_session(__import__("backend.models.dag", fromlist=["SessionCreate"]).SessionCreate(
        title="Arbre", entities=[{"name": "Julien"}]), {"modules": {}})
    sid, root, state = boot.session.id, boot.root_node.node_id, boot.root_state
    ids = {"session": sid, "root": root}

    def add(name: str, parent: str, **fields) -> None:
        node, _ = db.create_node_with_state(NodeCreate(session_id=sid, parent_id=ids[parent], **fields),
                                            state.world_state, state.npc_agendas)
        ids[name] = node.node_id

    add("a", "root", user_raw_input="J'entre.", assistant_output=LONG,
        xray_metadata={"prompt": {"blob": "x" * 1_000_000}})
    add("b", "a", user_raw_input="Je demande la clé.", assistant_output="Jamais.", branch_label="Trahison")
    add("c", "root", node_type=NodeType.STATE_OVERRIDE, branch_label="Test_Override")
    ids["p"] = db.create_node(NodeCreate(session_id=sid, parent_id=ids["a"], user_raw_input="Et maintenant ?",
                                         assistant_output="")).node_id
    return ids


def test_lightweight_tree_projection(client: TestClient) -> None:
    db: Database = client.app.state.db
    ids = _seed(db)
    queries: list[str] = []
    db.trace = queries.append
    try:
        response = client.get(f"/sessions/{ids['session']}/tree")
    finally:
        db.trace = None

    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == ids["session"] and body["root_node_id"] == ids["root"]
    assert body["node_count"] == 5 and body["has_pending"] is True
    nodes = {n["node_id"]: n for n in body["nodes"]}
    assert list(nodes) == [ids[k] for k in ("root", "a", "b", "c", "p")]  # ordre de création
    for node in nodes.values():
        assert set(node) == TREE_KEYS  # projection stricte
        assert len(node["excerpt"]) <= 80
    a = nodes[ids["a"]]
    assert a["excerpt"] == make_excerpt(LONG) and a["excerpt"].endswith("…") and len(a["excerpt"]) == 80
    assert a["excerpt"].startswith("Julien fouille le comptoir")  # espaces normalisés
    assert nodes[ids["b"]] | {"created_at": None} == {
        "node_id": ids["b"], "parent_id": ids["a"], "node_type": "turn", "branch_label": "Trahison",
        "sidecar_status": "committed", "created_at": None, "excerpt": "Jamais.", "actions_locked": False,
    }
    assert nodes[ids["root"]]["parent_id"] is None and nodes[ids["root"]]["excerpt"] == ""
    assert nodes[ids["p"]]["excerpt"] == "Et maintenant ?"  # pas encore de narration : saisie utilisateur

    # Aucun gros JSON chargé : ni X-Ray (1 Mo ici) ni node_states.
    assert len(response.content) < 4_000
    sql = " ".join(queries)
    assert "FROM nodes" in sql
    assert "xray_metadata_json" not in sql and "node_states" not in sql and "SELECT * FROM nodes" not in sql

    assert client.get("/sessions/ghost/tree").status_code == 404


def test_actions_locked_when_sidecar_pending(client: TestClient) -> None:
    db: Database = client.app.state.db
    ids = _seed(db)
    tree = {n["node_id"]: n for n in client.get(f"/sessions/{ids['session']}/tree").json()["nodes"]}
    assert tree[ids["p"]]["actions_locked"] is True
    assert not any(tree[ids[k]]["actions_locked"] for k in ("root", "a", "b", "c"))

    # Garde applicative commune (tour, Fork, Multi-Roll).
    with pytest.raises(HTTPException) as excinfo:
        require_unlocked(db, ids["p"])
    assert excinfo.value.status_code == 409 and excinfo.value.detail["code"] == "SIDECAR_PENDING"
    node, state = require_unlocked(db, ids["b"])
    assert node.node_id == ids["b"] and state.node_id == ids["b"]

    for path, body in [("/turns/execute", {"parent_node_id": ids["p"], "user_input": "x"}),
                       (f"/nodes/{ids['p']}/fork", {"branch_label": "Interdit"}),
                       ("/turns/multi-roll", {"parent_node_id": ids["p"], "user_input": "x"})]:
        locked = client.post(path, json=body)
        assert locked.status_code == 409 and locked.json()["detail"]["code"] == "SIDECAR_PENDING", path

    # Une fois l'état commité, le verrou tombe.
    db.commit_node_state(ids["p"], {"entities": {}, "entities_overrides": {}}, {})
    tree = client.get(f"/sessions/{ids['session']}/tree").json()
    assert tree["has_pending"] is False
    assert json.dumps(tree).count('"actions_locked": true') == 0
