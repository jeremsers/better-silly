"""EXT-02 — Forgeur d'entités interne : Architecte + Critic de forge (Pydantic) + réparation, application atomique."""

from __future__ import annotations

import re
from pathlib import Path

from backend.models.dag import EntityCreate, NodeCreate, find_list_paths
from backend.modules.entity_forger import criticize, normalize_key, to_entity_creates

from .cog_support import CogLlama, start_app
from .conftest import REPO_ROOT

NPC_JULIEN = {"name": "Julien", "appearance": "Marchand voûté au manteau élimé", "traits": ["Cupide", "Méfiant"],
              "initial_state": {"Humeur actuelle": "nerveuse", "inventaire": {"cle_rouillee": {"qty": 1}}},
              "hidden_agendas": [{"id": "Vendre La Clé", "objective": "Vendre la clé au plus offrant", "threshold": 0.7}]}
NPC_MARA = {"name": "Mara", "appearance": "Contrebandière à la cape sombre", "traits": ["Audacieuse", "Secrète"],
            "initial_state": {"location": "Ruelle des Tanneurs"},
            "hidden_agendas": [{"id": "empoisonner_julien", "objective": "Empoisonner Julien", "threshold": 0.8}]}
PACKAGE = {"world_state": {"ville": {"nom": "Port-Brume", "meteo": "pluie"}}, "entities": [NPC_JULIEN, NPC_MARA],
           "opening_scene": "La pluie bat les pavés de Port-Brume quand la cloche de la boutique de Julien tinte."}


def test_entity_forge_grammar_forbids_arrays_in_states() -> None:
    grammar = (REPO_ROOT / "grammars" / "entity_forge.gbnf").read_text(encoding="utf-8")
    rules = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$", grammar, re.M))
    assert grammar.lstrip().startswith("#") and "root" in rules
    for rule in ("state-object", "state-member", "state-value"):
        assert '"["' not in rules[rule], rule
    assert rules["state-value"].split("|")[0].strip() == "state-object"
    # Défaut révélé par l'essai réel M9 : un échappement altéré (`\/`) rendait la grammaire illisible pour llama.cpp.
    # La règle des caractères JSON est strictement celle des grammaires validées sur llama-server.
    reference = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$",
                                (REPO_ROOT / "grammars" / "json_merge_patch.gbnf").read_text(encoding="utf-8"), re.M))
    assert rules["char"] == reference["char"]
    assert '["\\\\/bfnrt]' in rules["char"]


def test_critic_normalizes_keys_and_converts_to_contract_4() -> None:
    package, errors = criticize(PACKAGE, num_npcs=2)
    assert errors == [] and package is not None
    entities = to_entity_creates(package)
    assert all(isinstance(e, EntityCreate) for e in entities)  # Contrat 4 inchangé
    julien = entities[0]
    assert julien.initial_state == {"humeur_actuelle": "nerveuse", "inventaire": {"cle_rouillee": {"qty": 1}}}
    assert list(julien.initial_agendas) == ["vendre_la_cle"]
    assert julien.invariants == {"appearance": "Marchand voûté au manteau élimé", "core_traits": ["Cupide", "Méfiant"]}
    assert all(find_list_paths(e.initial_state, "initial_state") == [] for e in entities)
    assert normalize_key("  Point de Vue / Été ") == "point_de_vue_ete"


def test_critic_rejects_arrays_missing_agendas_count_and_duplicates() -> None:
    bad = {**PACKAGE, "entities": [{**NPC_JULIEN, "initial_state": {"inventaire": ["torche", "corde"]}},
                                   {**NPC_MARA, "name": "julien", "hidden_agendas": []}]}
    package, errors = criticize(bad, num_npcs=3)
    assert package is None
    keys = {e["key"] for e in errors}
    assert "entities.0.initial_state.inventaire" in keys
    assert any(k.startswith("entities.1.hidden_agendas") for k in keys)
    _, errors = criticize(PACKAGE, num_npcs=3)
    assert errors == [{"key": "entities", "message": "3 PNJ attendus, 2 reçus"}]
    _, errors = criticize({**PACKAGE, "entities": [NPC_JULIEN, {**NPC_MARA, "name": "JULIEN"}]}, num_npcs=2)
    assert errors == [{"key": "entities.name", "message": "nom en double : julien"}]


def test_forge_endpoint_generates_a_valid_pack_without_writing(config_env: Path) -> None:
    """Gate 3 : un pack valide, conforme au Contrat 4, sans tableau mutable dans `initial_state`."""
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        fake.forges.append(f"```json\n{__import__('json').dumps(PACKAGE)}\n```")
        response = client.post("/entities/forge", json={"session_id": boot["session"]["id"], "pitch": "Port pluvieux",
                                                         "num_npcs": 2, "tone": "noir"})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["applied"] is None and [a["status"] for a in body["attempts"]] == ["accepted"]
        assert [e["name"] for e in body["entities"]] == ["Julien", "Mara"]
        for entity in body["entities"]:
            EntityCreate.model_validate(entity)
            assert find_list_paths(entity["initial_state"], "initial_state") == []
        prompt = fake.forge_prompts[0]
        assert prompt["grammar"].startswith("#") and "state-object" in prompt["grammar"]  # GBNF du slot 0
        assert "Port pluvieux" in prompt["prompt"] and "exactement 2" in prompt["prompt"]
        assert len(client.get(f"/sessions/{boot['session']['id']}/entities").json()) == 2  # rien d'écrit
    finally:
        client.__exit__(None, None, None)


def test_forge_repairs_once_then_fails_cleanly(config_env: Path) -> None:
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        sid = boot["session"]["id"]
        broken = {**PACKAGE, "entities": [{**NPC_JULIEN, "initial_state": {"inventaire": ["torche"]}}, NPC_MARA]}
        fake.forges += [broken, PACKAGE]
        repaired = client.post("/entities/forge", json={"session_id": sid, "pitch": "Port", "num_npcs": 2}).json()
        assert [a["status"] for a in repaired["attempts"]] == ["rejected", "accepted"]
        repair_prompt = fake.forge_prompts[1]["prompt"]
        assert "entities.0.initial_state.inventaire" in repair_prompt and "rejetée par le Critic" in repair_prompt

        fake.forges += [broken, broken]
        failed = client.post("/entities/forge", json={"session_id": sid, "pitch": "Port", "num_npcs": 2,
                                                       "apply_immediately": True})
        assert failed.status_code == 422
        detail = failed.json()["detail"]
        assert detail["code"] == "FORGE_INVALID" and detail["errors"][0]["key"] == "entities.0.initial_state.inventaire"
        assert len(detail["attempts"]) == 2  # Architecte + 1 réparation (max_retries = 1)
        assert len(client.get(f"/sessions/{sid}/entities").json()) == 2  # rien d'écrit
    finally:
        client.__exit__(None, None, None)


def test_forge_applies_atomically_in_one_state_override_node(config_env: Path) -> None:
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        fake.forges.append({**PACKAGE, "entities": [{**NPC_JULIEN, "name": "Aldric"}, {**NPC_MARA, "name": "Sélène"}]})
        body = client.post("/entities/forge", json={"session_id": sid, "pitch": "Port", "num_npcs": 2,
                                                     "apply_immediately": True}).json()
        applied = body["applied"]
        node, state = applied["node"], applied["state"]
        assert node["parent_id"] == root and node["node_type"] == "state_override" and node["sidecar_status"] == "committed"
        ids = [e["id"] for e in applied["entities"]]
        assert all(state["world_state"]["entities"][i]["name"] in ("Aldric", "Sélène") for i in ids)
        assert set(ids) <= set(state["npc_agendas"])
        assert node["xray_metadata"]["entity_forge"]["opening_scene"].startswith("La pluie")
        names = {e["name"] for e in client.get(f"/sessions/{sid}/entities").json()}
        assert {"Aldric", "Sélène"} <= names

        # Pack édité dans l'UI : revalidé par le Critic sans appel LLM, puis appliqué.
        calls = len(fake.forge_prompts)
        edited = {**PACKAGE, "entities": [{**NPC_MARA, "name": "Orsa"}]}
        again = client.post("/entities/forge", json={"session_id": sid, "package": edited, "apply_immediately": True,
                                                      "node_id": node["node_id"]}).json()
        assert len(fake.forge_prompts) == calls and again["applied"]["node"]["parent_id"] == node["node_id"]
    finally:
        client.__exit__(None, None, None)


def test_forge_refuses_a_pending_node_with_409(config_env: Path) -> None:
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        db = client.app.state.db
        pending = db.create_node(NodeCreate(session_id=boot["session"]["id"], parent_id=boot["root_node"]["node_id"],
                                            user_raw_input="x", assistant_output="y"))  # Sidecar `pending`
        response = client.post("/entities/forge", json={"session_id": boot["session"]["id"], "pitch": "Port",
                                                         "apply_immediately": True, "node_id": pending.node_id})
        assert response.status_code == 409 and response.json()["detail"]["code"] == "SIDECAR_PENDING"
        assert fake.forge_prompts == []  # refus avant tout appel LLM
    finally:
        client.__exit__(None, None, None)
