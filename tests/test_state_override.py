"""UI-02 (backend) — POST /nodes/{id}/state-override : nœud `state_override` + entities_overrides persistés."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.orchestrator.merge_patch import apply_merge_patch, effective_world_state


def _boot(client: TestClient) -> tuple[dict, str]:
    boot = client.post("/sessions", json={"title": "T", "entities": [
        {"name": "Julien", "initial_state": {"location": "Boutique", "emotional_vector": {"peur": 0.4}}},
    ]}).json()
    return boot, boot["entities"][0]["id"]


def test_state_override_endpoint_persists_entities_overrides(config_env: Path) -> None:
    with TestClient(create_app(env_file=config_env)) as client:
        boot, julien = _boot(client)
        root = boot["root_node"]["node_id"]

        response = client.post(f"/nodes/{root}/state-override",
                               json={"entities_overrides": {julien: {"location": "Égouts",
                                                                     "emotional_vector": {"peur": 0.9}}}})
        assert response.status_code == 201, response.text
        created = response.json()
        node, state = created["node"], created["state"]
        assert node["node_type"] == "state_override" and node["assistant_output"] == ""
        assert node["parent_id"] == root and node["sidecar_status"] == "committed"

        # Relecture depuis la base : overrides persistés, entities (état initial) intact.
        stored = client.get(f"/nodes/{node['node_id']}").json()["state"]["world_state"]
        assert stored == state["world_state"]
        assert stored["entities_overrides"] == {julien: {"location": "Égouts", "emotional_vector": {"peur": 0.9}}}
        assert stored["entities"] == boot["root_state"]["world_state"]["entities"]
        assert effective_world_state(stored)["entities"][julien]["location"] == "Égouts"

        # Second override chaîné : fusion RFC 7396, `null` = retour à la valeur initiale.
        second = client.post(f"/nodes/{node['node_id']}/state-override",
                             json={"entities_overrides": {julien: {"location": None}}}).json()
        overrides = second["state"]["world_state"]["entities_overrides"]
        assert overrides == {julien: {"emotional_vector": {"peur": 0.9}}}
        assert effective_world_state(second["state"]["world_state"])["entities"][julien]["location"] == "Boutique"
        # Le nœud parent n'a pas été modifié (immuabilité).
        assert client.get(f"/nodes/{node['node_id']}").json()["state"]["world_state"] == stored


def test_state_override_validation(config_env: Path) -> None:
    with TestClient(create_app(env_file=config_env)) as client:
        boot, julien = _boot(client)
        root = boot["root_node"]["node_id"]
        post = lambda body: client.post(f"/nodes/{root}/state-override", json=body)  # noqa: E731
        assert post({"entities_overrides": {}}).json()["detail"]["code"] == "EMPTY_OVERRIDE"
        assert post({"entities_overrides": {"ghost": {"x": 1}}}).json()["detail"]["code"] == "UNKNOWN_ENTITY"
        arrays = post({"entities_overrides": {julien: {"inventaire": ["torche"]}}})
        assert arrays.status_code == 422 and arrays.json()["detail"]["code"] == "MUTABLE_ARRAY_FORBIDDEN"
        assert client.post("/nodes/ghost/state-override", json={"entities_overrides": {julien: {}}}).status_code == 404
        assert client.get(f"/nodes/{root}/children").json() == []  # aucun nœud créé par les rejets


def test_apply_merge_patch_rfc7396() -> None:
    target = {"a": {"b": 1, "c": 2}, "d": 3}
    assert apply_merge_patch(target, {"a": {"b": None, "e": 4}, "d": None}) == {"a": {"c": 2, "e": 4}}
    assert target == {"a": {"b": 1, "c": 2}, "d": 3}  # non muté
    assert apply_merge_patch({"a": 1}, {"a": {"b": 2}}) == {"a": {"b": 2}}
