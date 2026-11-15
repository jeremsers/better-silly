"""MOD-A1 — Éditeur d'entités & gestionnaire d'agendas (CRUD, validation, soft delete)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.orchestrator.prompt_builder import Role

VALER = {
    "name": "Capitaine Valer",
    "invariants": {"core_traits": ["Rigide", "Observateur", "Rancunier"], "ligne_rouge": "Ne trahit jamais la garde"},
    "initial_state": {"location": "Poste_de_Garde", "emotional_vector": {"peur": 0.1, "colere": 0.6}},
    "initial_agendas": {"agenda_arrestation": {"objective": "Arrêter le joueur", "target": "Joueur",
                                               "progress": 0.2, "threshold": 0.8}},
}


@pytest.fixture
def client(config_env: Path):
    with TestClient(create_app(env_file=config_env)) as c:
        yield c


def test_entity_crud_and_agenda_validation(client: TestClient) -> None:
    boot = client.post("/sessions", json={"title": "Entités", "entities": [{"name": "Julien"}]}).json()
    sid, root = boot["session"]["id"], boot["root_node"]["node_id"]

    # --- Création : isolation invariants / variables mutables / agendas cachés -----------------------
    created = client.post(f"/sessions/{sid}/entities", json={"entity": VALER})
    assert created.status_code == 201, created.text
    valer = created.json()["entity"]
    assert created.json()["node"] is None  # définition seule : aucun nœud créé
    assert valer["invariants"]["core_traits"] == ["Rigide", "Observateur", "Rancunier"]  # listes permises (fixes)
    assert valer["initial_state"] == VALER["initial_state"]
    assert valer["initial_agendas"] == {"agenda_arrestation": {
        "objective": "Arrêter le joueur", "target": "Joueur", "progress": 0.2, "threshold": 0.8, "triggered": False}}
    names = [e["name"] for e in client.get(f"/sessions/{sid}/entities").json()]
    assert names == ["Julien", "Capitaine Valer"]

    # --- Validation des agendas et de l'état mutable ------------------------------------------------
    def rejected(entity: dict) -> str:
        response = client.post(f"/sessions/{sid}/entities", json={"entity": entity})
        assert response.status_code == 422, entity
        return str(response.json()["detail"])

    agenda = VALER["initial_agendas"]["agenda_arrestation"]
    assert "less than or equal to 1" in rejected({**VALER, "initial_agendas": {"a": {**agenda, "progress": 1.5}}})
    assert "greater than or equal to 0" in rejected({**VALER, "initial_agendas": {"a": {**agenda, "threshold": -0.1}}})
    assert "invalid agenda ids" in rejected({**VALER, "initial_agendas": {"agenda invalide !": agenda}})
    assert "extra" in rejected({**VALER, "initial_agendas": {"a": {**agenda, "jauge": 0.5}}})  # champ inconnu
    assert "never arrays" in rejected({**VALER, "initial_state": {"inventaire": ["torche"]}})
    assert rejected({**VALER, "name": ""})
    alias = client.post(f"/sessions/{sid}/entities", json={"entity": {
        "name": "Alias", "initial_agendas": {"a": {"objective": "x", "trigger_threshold": 0.6}}}}).json()["entity"]
    assert alias["initial_agendas"]["a"]["threshold"] == 0.6  # alias du contrat 4 accepté

    # --- Mise à jour partielle ------------------------------------------------------------------------
    patched = client.patch(f"/entities/{valer['id']}", json={
        "name": "Capitaine Valer d'Ostrel",
        "initial_agendas": {"agenda_arrestation": {**agenda, "progress": 0.4}, "agenda_promotion": {"objective": "Être promu"}},
    })
    assert patched.status_code == 200
    body = patched.json()
    assert body["name"] == "Capitaine Valer d'Ostrel" and body["invariants"] == VALER["invariants"]  # inchangés
    assert body["initial_agendas"]["agenda_arrestation"]["progress"] == 0.4
    assert body["initial_agendas"]["agenda_promotion"] == {"objective": "Être promu", "target": None, "progress": 0.0,
                                                           "threshold": 0.8, "triggered": False}
    bad_patch = client.patch(f"/entities/{valer['id']}", json={"initial_agendas": {"x": {"progress": -1}}})
    assert bad_patch.status_code == 422
    assert client.patch(f"/entities/{valer['id']}", json={"sprite_manifest": {"base": "valer.png"}}).json()[
        "sprite_manifest"] == {"base": "valer.png"}

    # --- Introduction en scène : nœud state_override, état initial + agendas dans node_states ---------
    introduced = client.post(f"/entities/{valer['id']}/introduce", json={"node_id": root})
    assert introduced.status_code == 201
    node, state = introduced.json()["node"], introduced.json()["state"]
    assert node["node_type"] == "state_override" and node["assistant_output"] == "" and node["parent_id"] == root
    assert state["world_state"]["entities"][valer["id"]] == {**VALER["initial_state"], "name": "Capitaine Valer d'Ostrel"}
    assert state["npc_agendas"][valer["id"]]["agenda_promotion"]["objective"] == "Être promu"
    again = client.post(f"/entities/{valer['id']}/introduce", json={"node_id": node["node_id"]})
    assert again.status_code == 409 and again.json()["detail"]["code"] == "ALREADY_IN_SCENE"

    # --- Suppression : logique si engagée dans des nœuds passés, physique sinon ----------------------
    assert client.delete(f"/entities/{valer['id']}").json() == {"entity_id": valer["id"], "deleted": "soft"}
    assert [e["name"] for e in client.get(f"/sessions/{sid}/entities").json()] == ["Julien", "Alias"]
    archived = client.get(f"/entities/{valer['id']}").json()
    assert archived["deleted_at"] is not None  # toujours lisible pour l'historique
    every = client.get(f"/sessions/{sid}/entities", params={"include_deleted": True}).json()
    assert [e["name"] for e in every] == ["Julien", "Capitaine Valer d'Ostrel", "Alias"]
    # L'historique est intact : l'état du nœud passé contient toujours l'entité.
    assert valer["id"] in client.get(f"/nodes/{node['node_id']}").json()["state"]["world_state"]["entities"]
    # Une entité archivée n'est plus éditable ni introduite, et sort du Bloc 1 du prompt.
    assert client.patch(f"/entities/{valer['id']}", json={"name": "x"}).status_code == 409
    assert client.post(f"/entities/{valer['id']}/introduce", json={"node_id": root}).json()["detail"]["code"] == \
        "ENTITY_ARCHIVED"

    async def block1():
        return (await client.app.state.prompt_builder.build(node["node_id"], "x", Role.NARRATOR)).blocks[0].text

    universe = client.portal.call(block1)
    assert "Julien" in universe and "Valer" not in universe

    # Julien (état racine) est engagé : soft ; Alias jamais introduit : suppression physique.
    assert client.delete(f"/entities/{alias['id']}").json()["deleted"] == "hard"
    assert client.get(f"/entities/{alias['id']}").status_code == 404
    julien = boot["entities"][0]["id"]
    assert client.delete(f"/entities/{julien}").json()["deleted"] == "soft"

    # --- Création + introduction immédiate ------------------------------------------------------------
    both = client.post(f"/sessions/{sid}/entities", json={"entity": {"name": "Mira"}, "introduce_at_node_id": root})
    assert both.status_code == 201 and both.json()["node"]["parent_id"] == root
    assert client.post(f"/sessions/{sid}/entities", json={"entity": {"name": "X"},
                                                          "introduce_at_node_id": "ghost"}).status_code == 404
    assert client.get("/sessions/ghost/entities").status_code == 404
