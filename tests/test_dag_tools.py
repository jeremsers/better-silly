"""DAG-04 — State Diff & Méta-Extraction (meta_pins injectés dans le Bloc 3)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.models.dag import NodeCreate
from backend.orchestrator.prompt_builder import Role
from backend.orchestrator.state_diff import json_diff

PIN = "Le capitaine Valer est le frère caché de Julien."


@pytest.fixture
def client(config_env: Path):
    with TestClient(create_app(env_file=config_env)) as c:
        yield c


def _session(client: TestClient, title: str = "Diff") -> tuple[dict, str]:
    boot = client.post("/sessions", json={"title": title, "entities": [{
        "name": "Julien",
        "initial_state": {"location": "Boutique",
                          "relations": {"PNJ_Julien": {"mefiance": 0.20, "statut": "Allié"}}},
        "initial_agendas": {"agenda_trahison": {"progress": 0.1}},
    }]}).json()
    return boot, boot["entities"][0]["id"]


def _turn(client: TestClient, session_id: str, parent: str, text: str) -> str:
    db = client.app.state.db
    state = db.get_node_state(parent)
    node, _ = db.create_node_with_state(
        NodeCreate(session_id=session_id, parent_id=parent, user_raw_input="…", assistant_output=text),
        state.world_state, state.npc_agendas)
    return node.node_id


def test_json_diff_detects_nested_changes(client: TestClient) -> None:
    # Fonction pure : exemple §4.3 + ajouts/suppressions + tableaux + nombres équivalents.
    before = {"relations": {"PNJ_Julien": {"mefiance": 0.20, "statut": "Allié"}}, "lieu": "Taverne",
              "torche": {"qty": 1}, "notes": [1, 2], "or": 10}
    after = {"relations": {"PNJ_Julien": {"mefiance": 0.85, "statut": "Hostile"}}, "lieu": "Taverne",
             "cle": {"qty": 1}, "notes": [1, 3, 4], "or": 10.0}
    assert json_diff(before, after) == [
        {"path": ["cle"], "op": "added", "before": None, "after": {"qty": 1}},
        {"path": ["notes", 1], "op": "changed", "before": 2, "after": 3},
        {"path": ["notes", 2], "op": "added", "before": None, "after": 4},
        {"path": ["relations", "PNJ_Julien", "mefiance"], "op": "changed", "before": 0.2, "after": 0.85},
        {"path": ["relations", "PNJ_Julien", "statut"], "op": "changed", "before": "Allié", "after": "Hostile"},
        {"path": ["torche"], "op": "removed", "before": {"qty": 1}, "after": None},
    ]
    assert json_diff(after, after) == []
    assert json_diff({"flag": True}, {"flag": 1}) == [{"path": ["flag"], "op": "changed", "before": True, "after": 1}]

    # Imbrication extrême (bien au-delà de la limite de récursion Python) : aucun plantage.
    deep_a: dict = {"v": 1}
    deep_b: dict = {"v": 2}
    for _ in range(20_000):
        deep_a, deep_b = {"n": deep_a}, {"n": deep_b}
    (change,) = json_diff(deep_a, deep_b)
    assert len(change["path"]) == 20_001 and change["path"][-1] == "v"

    # Endpoint : deux branches divergentes d'une même session.
    boot, julien = _session(client)
    root = boot["root_node"]["node_id"]
    trahison = client.post(f"/nodes/{root}/state-override", json={"entities_overrides": {
        julien: {"relations": {"PNJ_Julien": {"mefiance": 0.85, "statut": "Hostile"}}}}}).json()["node"]["node_id"]
    egouts = client.post(f"/nodes/{root}/state-override", json={"entities_overrides": {
        julien: {"location": "Égouts"}}}).json()["node"]["node_id"]

    response = client.get("/nodes/diff", params={"node_a": egouts, "node_b": trahison})
    assert response.status_code == 200, response.text
    diff = response.json()
    assert diff["common_ancestor_id"] == root
    assert diff["world_state"] == [
        {"path": ["entities", julien, "location"], "op": "changed", "before": "Égouts", "after": "Boutique"},
        {"path": ["entities", julien, "relations", "PNJ_Julien", "mefiance"], "op": "changed",
         "before": 0.2, "after": 0.85},
        {"path": ["entities", julien, "relations", "PNJ_Julien", "statut"], "op": "changed",
         "before": "Allié", "after": "Hostile"},
    ]
    assert diff["npc_agendas"] == [] and diff["summary"] == {"added": 0, "removed": 0, "changed": 3}
    # Lignée directe : l'ancêtre commun est le nœud le plus ancien des deux.
    assert client.get("/nodes/diff", params={"node_a": root, "node_b": egouts}).json()["common_ancestor_id"] == root

    other_boot, _ = _session(client, "Autre")
    cross = client.get("/nodes/diff", params={"node_a": root, "node_b": other_boot["root_node"]["node_id"]})
    assert cross.status_code == 400 and cross.json()["detail"]["code"] == "CROSS_SESSION_DIFF"
    assert client.get("/nodes/diff", params={"node_a": root, "node_b": "ghost"}).status_code == 404
    pending = client.app.state.db.create_node(NodeCreate(session_id=boot["session"]["id"], parent_id=root,
                                                         user_raw_input="x", assistant_output="y"))
    assert client.get("/nodes/diff", params={"node_a": root, "node_b": pending.node_id}).status_code == 409


def _block3(client: TestClient, node_id: str, role: Role = Role.NARRATOR, **kwargs) -> str:
    builder = client.app.state.prompt_builder

    async def build():
        return await builder.build(node_id, "Je réfléchis.", role, **kwargs)

    return client.portal.call(build).blocks[2].text


def test_meta_pin_injected_across_branches(client: TestClient) -> None:
    boot, _ = _session(client)
    sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
    a1 = _turn(client, sid, root, "Branche A : Julien vous accueille.")
    a2 = _turn(client, sid, a1, "Branche A : il vous sert un verre.")
    b1 = _turn(client, sid, root, "Branche B : Valer appelle Julien « petit frère ».")

    # Épinglage depuis la branche B (secondaire).
    response = client.post("/meta-pins", json={"source_node_id": b1, "extracted_fact": f"  {PIN} "})
    assert response.status_code == 201
    pin = response.json()
    assert pin == {"id": pin["id"], "session_id": sid, "source_node_id": b1, "extracted_fact": PIN,
                   "is_active_in_prompt": True}

    # Injection trans-branche dans le Bloc 3 de la branche A (sanctuarisé), sans fuite de l'historique de B.
    builder = client.app.state.prompt_builder

    async def narrator():
        return await builder.build(a2, "Je réfléchis.", Role.NARRATOR)

    prompt = client.portal.call(narrator)
    assert PIN in prompt.blocks[2].text
    assert "Méta-connaissances épinglées :\n- " + PIN in prompt.blocks[2].text
    assert all(PIN not in b.text for i, b in enumerate(prompt.blocks) if i != 2)
    assert "Branche B" not in prompt.prompt  # isolation de l'historique (Bloc 4) préservée
    # Même Bloc 3 pour le Critic : le préfixe reste partagé (Prefix Cache).
    assert _block3(client, a2, Role.CRITIC, candidate_output="x") == prompt.blocks[2].text

    # Désactivation à chaud : ignoré à l'assemblage ; réactivation ; suppression.
    assert client.patch(f"/meta-pins/{pin['id']}", json={"is_active_in_prompt": False}).json()[
        "is_active_in_prompt"] is False
    assert PIN not in _block3(client, a2)
    assert [p["id"] for p in client.get(f"/sessions/{sid}/meta-pins").json()] == [pin["id"]]  # toujours listé
    client.patch(f"/meta-pins/{pin['id']}", json={"is_active_in_prompt": True,
                                                  "extracted_fact": "Valer et Julien sont frères."})
    assert "Valer et Julien sont frères." in _block3(client, a2)
    assert client.delete(f"/meta-pins/{pin['id']}").status_code == 204
    assert "Valer et Julien" not in _block3(client, a2)
    assert client.get(f"/sessions/{sid}/meta-pins").json() == []

    # Les pins d'une autre session ne traversent jamais la frontière de session.
    other, _ = _session(client, "Autre")
    client.post("/meta-pins", json={"source_node_id": other["root_node"]["node_id"], "extracted_fact": "Secret étranger"})
    assert "Secret étranger" not in _block3(client, a2)

    # Erreurs.
    assert client.post("/meta-pins", json={"source_node_id": "ghost", "extracted_fact": "x"}).status_code == 404
    assert client.post("/meta-pins", json={"source_node_id": b1, "extracted_fact": ""}).status_code == 422
    assert client.patch(f"/meta-pins/{pin['id']}", json={"is_active_in_prompt": True}).status_code == 404
    assert client.patch("/meta-pins/x", json={}).status_code == 422
    assert client.delete("/meta-pins/ghost").status_code == 404
