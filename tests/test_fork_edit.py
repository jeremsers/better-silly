"""DAG-02 — Mécanique de Fork & Édition Inline."""

from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.database import Database
from backend.main import create_app
from backend.models.dag import NodeCreate, NodeType

from .conftest import REPO_ROOT, drain_sidecar, sidecar_reply


async def _sidecar_only(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    if request.url.path == "/tokenize":
        return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
    return sidecar_reply(body) or httpx.Response(503, text="only the sidecar is simulated")


@pytest.fixture
def client(config_env: Path):
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    with TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(_sidecar_only))) as c:
        yield c


def _story(client: TestClient) -> dict:
    """root → t1 (turn) → t2 (turn) ; root → npc (npc_initiative)."""
    boot = client.post("/sessions", json={"title": "Fork", "entities": [
        {"name": "Julien", "initial_state": {"location": "Boutique"}}]}).json()
    db: Database = client.app.state.db
    sid, root, state = boot["session"]["id"], boot["root_node"]["node_id"], boot["root_state"]
    ids = {"session": sid, "root": root}
    for name, parent, fields in [
        ("t1", "root", {"user_raw_input": "J'entre.", "assistant_output": "Julien lève les yeux."}),
        ("t2", "t1", {"user_raw_input": "Je demande la clé.", "assistant_output": "Jamais.",
                      "user_sublimated_text": "D'une voix sourde, je réclame la clé."}),
        ("npc", "root", {"node_type": NodeType.NPC_INITIATIVE, "assistant_output": "Julien verrouille la porte."}),
    ]:
        node, _ = db.create_node_with_state(NodeCreate(session_id=sid, parent_id=ids[parent], **fields),
                                            state["world_state"], state["npc_agendas"])
        ids[name] = node.node_id
    return ids


def _snapshot(client: TestClient, node_id: str) -> dict:
    return client.get(f"/nodes/{node_id}").json()


def test_inline_edit_creates_sibling(client: TestClient) -> None:
    ids = _story(client)
    before = _snapshot(client, ids["t2"])

    # Édition de la narration seule.
    response = client.post(f"/nodes/{ids['t2']}/edit-sibling", json={"assistant_output": "Peut-être… pour un prix."})
    assert response.status_code == 201, response.text
    sibling = response.json()["node"]
    assert sibling["node_id"] != ids["t2"]
    assert sibling["parent_id"] == ids["t1"]  # même parent => nouvelle branche
    assert sibling["node_type"] == "turn" and sibling["sidecar_status"] == "pending"  # état recalculé par le Sidecar
    assert response.json()["state"] is None
    assert sibling["assistant_output"] == "Peut-être… pour un prix."
    assert sibling["user_raw_input"] == "Je demande la clé."
    assert sibling["user_sublimated_text"] == "D'une voix sourde, je réclame la clé."
    assert sibling["xray_metadata"]["edited_from"] == ids["t2"]
    assert sibling["xray_metadata"]["edited_fields"] == ["assistant_output"]
    drain_sidecar(client)
    settled = _snapshot(client, sibling["node_id"])
    assert settled["node"]["sidecar_status"] == "committed"
    assert settled["state"]["world_state"] == _snapshot(client, ids["t1"])["state"]["world_state"]  # patch vide

    # Édition de la saisie joueur : la version sublimée de l'ancienne saisie est invalidée.
    user_edit = client.post(f"/nodes/{ids['t2']}/edit-sibling", json={"user_input": "Je pose une pièce d'or."}).json()
    assert user_edit["node"]["user_raw_input"] == "Je pose une pièce d'or."
    assert user_edit["node"]["user_sublimated_text"] is None
    assert user_edit["node"]["assistant_output"] == "Jamais."

    # Le nœud ciblé n'a jamais été modifié ; le DAG porte désormais 3 frères sous t1.
    assert _snapshot(client, ids["t2"]) == before
    siblings = client.get(f"/nodes/{ids['t1']}/children").json()
    assert [n["node_id"] for n in siblings] == [ids["t2"], sibling["node_id"], user_edit["node"]["node_id"]]
    tree = client.get(f"/sessions/{ids['session']}/tree").json()
    assert tree["node_count"] == 6  # root, t1, t2, npc + 2 frères

    # Cas refusés : aucune modification, nœuds non éditables, saisie sur une initiative PNJ.
    def code(node: str, body: dict) -> str:
        return client.post(f"/nodes/{node}/edit-sibling", json=body).json()["detail"]["code"]

    assert code(ids["t2"], {"assistant_output": "Jamais."}) == "NO_CHANGE"
    assert code(ids["t2"], {"assistant_output": "   "}) == "EMPTY_OUTPUT"
    assert code(ids["npc"], {"user_input": "x"}) == "NPC_INITIATIVE_HAS_NO_INPUT"
    assert client.post(f"/nodes/{ids['npc']}/edit-sibling", json={"assistant_output": "Julien sourit."}).status_code == 201
    anchor = client.post(f"/nodes/{ids['t1']}/fork", json={"branch_label": "B"}).json()["node"]["node_id"]
    assert code(anchor, {"assistant_output": "x"}) == "STATE_OVERRIDE_NOT_EDITABLE"
    assert client.post("/nodes/ghost/edit-sibling", json={"assistant_output": "x"}).status_code == 404


def test_prevent_duplicate_root_node(client: TestClient) -> None:
    ids = _story(client)
    db: Database = client.app.state.db
    count = client.get(f"/sessions/{ids['session']}/tree").json()["node_count"]

    response = client.post(f"/nodes/{ids['root']}/edit-sibling", json={"assistant_output": "Une autre origine."})
    assert response.status_code == 400
    assert response.json()["detail"] == {"code": "ROOT_SIBLING_FORBIDDEN",
                                         "message": "Cannot create sibling of unique root node"}

    tree = client.get(f"/sessions/{ids['session']}/tree").json()
    assert tree["node_count"] == count
    assert [n["node_id"] for n in tree["nodes"] if n["parent_id"] is None] == [ids["root"]]
    assert client.get(f"/sessions/{ids['session']}").json()["root_node_id"] == ids["root"]
    # Même en contournant l'API, la base refuse une seconde racine (sessions.root_node_id UNIQUE + index partiel).
    with db.connection() as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO nodes (node_id, session_id, parent_id, node_type, assistant_output,"
                     " xray_metadata_json) VALUES ('root-2', ?, NULL, 'state_override', '', '{}')", (ids["session"],))


def test_fork_creates_labeled_branch_anchor(client: TestClient) -> None:
    ids = _story(client)
    response = client.post(f"/nodes/{ids['t1']}/fork", json={"branch_label": "  Test_Trahison "})
    assert response.status_code == 201
    anchor, state = response.json()["node"], response.json()["state"]
    assert anchor | {"node_id": None, "created_at": None} == {
        "node_id": None, "session_id": ids["session"], "parent_id": ids["t1"], "node_type": "state_override",
        "sidecar_status": "committed", "branch_label": "Test_Trahison", "user_raw_input": None,
        "user_sublimated_text": None, "assistant_output": "", "xray_metadata": {"fork": {"source_node_id": ids["t1"]}},
        "created_at": None, "rag_trace": {},  # M8 : trace RAG (vide pour un ancrage de fork)
    }
    assert state["world_state"] == _snapshot(client, ids["t1"])["state"]["world_state"]  # Quick-Load de l'état exact
    # Le fork depuis la racine est permis (ce n'est pas un frère de la racine).
    assert client.post(f"/nodes/{ids['root']}/fork", json={"branch_label": "Prologue"}).status_code == 201
    assert client.post(f"/nodes/{ids['t1']}/fork", json={"branch_label": ""}).status_code == 422
