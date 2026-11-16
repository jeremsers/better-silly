"""MOD-E1 — Sidecar asynchrone : World State Updater (JSON Merge Patch) & Directeur de Tension."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.main import create_app
from backend.models.contracts import WorldUpdate
from backend.models.dag import NodeCreate
from backend.modules.world_updater import apply_world_update
from backend.orchestrator.merge_patch import apply_merge_patch, effective_world_state

from .conftest import EMPTY_WORLD_UPDATE, NO_STAGNATION, REPO_ROOT, drain_sidecar

NARRATION = "Julien glisse la clé rouillée sur le comptoir."
PASS = {"pass": True, "violations": [], "fix_directive": None}


class SidecarLlama:
    """llama-server simulé : Narrateur (stream), Critic, World Updater et Directeur de Tension."""

    def __init__(self, update: dict | None = None, raw_update: str | None = None, updater_status: int = 200,
                 pacing: dict | None = None, gate: asyncio.Event | None = None):
        self.update, self.raw_update, self.updater_status = update, raw_update, updater_status
        self.pacing_reply, self.gate = pacing, gate
        self.narrator: list[str] = []
        self.updater: list[dict] = []
        self.pacing: list[dict] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if request.url.host != "llama.test":
            return httpx.Response(503, text="cloud disabled in tests")
        prompt = body["prompt"]
        if "[ROLE: WORLD_UPDATER]" in prompt:
            self.updater.append(body)
            if self.gate is not None:
                await self.gate.wait()
            if self.updater_status != 200:
                return httpx.Response(self.updater_status, text="slot 1 unavailable")
            content = self.raw_update if self.raw_update is not None else json.dumps(self.update or EMPTY_WORLD_UPDATE)
            return httpx.Response(200, json={"content": content, "tokens_predicted": 60, "stopped_eos": True})
        if "[ROLE: PACING]" in prompt:
            self.pacing.append(body)
            return httpx.Response(200, json={"content": json.dumps(self.pacing_reply or NO_STAGNATION),
                                             "stopped_eos": True})
        if body.get("stream"):
            self.narrator.append(prompt)
            frames = [{"content": json.dumps({"type": "narration", "text": NARRATION}) + "\n", "stop": False},
                      {"content": "", "stop": True, "tokens_predicted": 20, "stopped_eos": True}]
            return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                                  headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"content": json.dumps(PASS), "stopped_eos": True})


class FakeMemory:
    def __init__(self) -> None:
        self.added: list[tuple] = []

    def add_memory(self, session_id: str, node_id: str, text: str, importance: float, **metadata) -> str:
        self.added.append((session_id, node_id, text, importance))  # M8 : témoins / projections en mots-clés
        return f"mem-{len(self.added)}"

    def search_memories(self, session_id, ancestor_ids, query, top_k=5):
        return []


ENTITY = {
    "name": "Julien",
    "initial_state": {"location": "Boutique", "emotional_vector": {"peur": 0.4, "colere": 0.1},
                      "inventaire": {"torche": {"qty": 1}}},
    "initial_agendas": {"agenda_trahison_julien": {"objective": "Livrer le joueur", "progress": 0.5,
                                                   "threshold": 0.7}},
}


def start(config_env: Path, fake: SidecarLlama, extra_env: str = "") -> tuple[TestClient, dict]:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    if extra_env:
        config_env.write_text(config_env.read_text(encoding="utf-8") + extra_env, encoding="utf-8")
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    boot = client.post("/sessions", json={"title": "Sidecar", "entities": [ENTITY]}).json()
    return client, boot


def play(client: TestClient, parent: str, text: str | None = "Je demande la clé.") -> dict:
    response = client.post("/turns/execute", json={"parent_node_id": parent, "user_input": text})
    assert response.status_code == 200, response.text
    events = [json.loads(f.split("data: ", 1)[1]) for f in response.text.strip().split("\n\n")
              if "event: turn_committed" in f]
    return events[0]["node"]


def test_sidecar_json_merge_patch_rfc7396(config_env: Path) -> None:
    jid_placeholder = "__JID__"
    update = {
        "state_merge_patch": {
            "entities": {jid_placeholder: {"location": "Taverne", "emotional_vector": {"peur": 0.85},
                                           "inventaire": {"torche": None, "cle_ruinee": {"qty": 1}}}},
            "scene": {"meteo": "orage"},
        },
        "agenda_deltas": [{"agenda_id": "agenda_trahison_julien", "progress_delta": 0.25},
                          {"agenda_id": "agenda_fantome", "progress_delta": 0.1}],
        "scene_changed": True, "new_scene_cue": "taverne_nuit",
        "episodic_summary": "Julien a cédé la clé rouillée au joueur.", "importance": 0.8,
    }
    fake = SidecarLlama()
    client, boot = start(config_env, fake)
    try:
        jid, sid = boot["entities"][0]["id"], boot["session"]["id"]
        fake.update = json.loads(json.dumps(update).replace(jid_placeholder, jid))
        memory = FakeMemory()
        client.app.state.sidecar._memory = memory
        # Surcharges X-Ray préalables : location (sera touchée par le patch) et colere (non touchée).
        override = client.post(f"/nodes/{boot['root_node']['node_id']}/state-override", json={
            "entities_overrides": {jid: {"location": "Cave", "emotional_vector": {"colere": 0.9}}}}).json()
        parent_state = override["state"]

        node = play(client, override["node"]["node_id"])
        drain_sidecar(client)
        detail = client.get(f"/nodes/{node['node_id']}").json()
        world, meta = detail["state"]["world_state"], detail["state"]["sidecar_metadata"]

        # RFC 7396 : fusion profonde, `null` supprime, ajout de clés et de sous-objets.
        expected = apply_merge_patch(parent_state["world_state"], fake.update["state_merge_patch"])
        expected["entities_overrides"] = {jid: {"emotional_vector": {"colere": 0.9}}}
        assert world == expected
        julien = world["entities"][jid]
        assert julien["location"] == "Taverne" and julien["emotional_vector"] == {"peur": 0.85, "colere": 0.1}
        assert julien["inventaire"] == {"cle_ruinee": {"qty": 1}}  # torche supprimée
        assert world["scene"] == {"meteo": "orage"}
        # La surcharge touchée par le récit est libérée ; l'autre reste prioritaire dans l'état effectif.
        assert meta["overrides_released"] == [[jid, "location"]]
        effective = effective_world_state(world)["entities"][jid]
        assert effective["location"] == "Taverne" and effective["emotional_vector"]["colere"] == 0.9

        # Agendas : jauge bornée, seuil déclenché, agenda inconnu signalé.
        agenda = detail["state"]["npc_agendas"][jid]["agenda_trahison_julien"]
        assert agenda["progress"] == 0.75 and agenda["triggered"] is True
        assert meta["agendas"] == [
            {"agenda_id": "agenda_trahison_julien", "entity_id": jid, "before": 0.5, "after": 0.75, "triggered": True},
            {"agenda_id": "agenda_fantome", "status": "unknown_agenda", "delta": 0.1},
        ]
        # Indexation épisodique LanceDB (CPU) rattachée au nœud.
        assert memory.added == [(sid, node["node_id"], "Julien a cédé la clé rouillée au joueur.", 0.8)]
        assert meta["memory"] == {"status": "indexed", "memory_id": "mem-1", "importance": 0.8}
        assert meta["world_updater"]["scene_changed"] is True and meta["world_updater"]["new_scene_cue"] == "taverne_nuit"
        assert meta["pacing"]["metrics"]["turns_since_scene_change"] == 0  # changement de scène
    finally:
        client.__exit__(None, None, None)

    # Fonction pure : n'altère pas ses entrées.
    world = {"entities": {"j": {"a": 1}}, "entities_overrides": {"j": {"a": 5}}}
    applied = apply_world_update(world, {}, WorldUpdate(state_merge_patch={"entities": {"j": {"a": 2}}}))
    assert world == {"entities": {"j": {"a": 1}}, "entities_overrides": {"j": {"a": 5}}}
    assert applied.world_state == {"entities": {"j": {"a": 2}}, "entities_overrides": {}}
    assert applied.magnitude == 1


def test_sidecar_status_transition_to_committed(config_env: Path) -> None:
    gate = asyncio.Event()
    fake = SidecarLlama(gate=gate)
    client, boot = start(config_env, fake)
    try:
        root, sid = boot["root_node"]["node_id"], boot["session"]["id"]
        other = client.post(f"/nodes/{root}/fork", json={"branch_label": "Autre"}).json()["node"]["node_id"]

        node = play(client, root)
        assert node["sidecar_status"] == "pending"  # texte écrit immédiatement
        detail = client.get(f"/nodes/{node['node_id']}").json()
        assert detail["state"] is None
        tree = {n["node_id"]: n for n in client.get(f"/sessions/{sid}/tree").json()["nodes"]}
        assert tree[node["node_id"]]["actions_locked"] is True

        # Pendant le Sidecar : verrou de session (aucune collision) et verrou du nœud.
        busy = client.post("/turns/execute", json={"parent_node_id": other, "user_input": "x"})
        assert busy.status_code == 409 and busy.json()["detail"]["code"] == "SIDECAR_RUNNING"
        roll = client.post("/turns/multi-roll", json={"parent_node_id": other, "user_input": "x"})
        assert roll.status_code == 409 and roll.json()["detail"]["code"] == "SIDECAR_RUNNING"
        locked = client.post("/turns/execute", json={"parent_node_id": node["node_id"], "user_input": "x"})
        assert locked.json()["detail"]["code"] == "SIDECAR_PENDING"

        client.portal.call(gate.set)
        drain_sidecar(client)
        detail = client.get(f"/nodes/{node['node_id']}").json()
        assert detail["node"]["sidecar_status"] == "committed"
        state = detail["state"]
        assert state is not None and state["sidecar_metadata"]["status"] == "committed"
        assert state["sidecar_metadata"]["world_updater"]["provider_profile"] == "local_llama_server_slot_1"
        assert client.get(f"/sessions/{sid}/tree").json()["has_pending"] is False

        # Slot 1, grammaire GBNF, préfixe Blocs 1-4 identique au Narrateur, brouillon au Bloc 7 uniquement.
        (updater,) = fake.updater
        assert updater["id_slot"] == 1 and "patch-value" in updater["grammar"] and updater["cache_prompt"] is True
        cut = fake.narrator[0].index("### [BLOC 5")
        assert updater["prompt"][:cut] == fake.narrator[0][:cut]
        assert updater["prompt"].index(NARRATION) > updater["prompt"].index("### [BLOC 7")
        (pacing,) = fake.pacing  # scène immobile + patch vide => Directeur de Tension consulté
        assert pacing["id_slot"] == 1 and pacing["prompt"][:cut] == fake.narrator[0][:cut]
        assert pacing["prompt"].index(NARRATION) > pacing["prompt"].index("### [BLOC 7")
        assert "Métriques de rythme" in pacing["prompt"].split("### [BLOC 5")[1]
    finally:
        client.__exit__(None, None, None)


def test_pacing_directive_injected_in_next_turn(config_env: Path) -> None:
    fake = SidecarLlama(pacing={"stagnation": True, "npc_initiative": True, "directive": "Une cloche sonne au loin."})
    client, boot = start(config_env, fake)
    try:
        first = play(client, boot["root_node"]["node_id"])
        drain_sidecar(client)
        pacing = client.get(f"/nodes/{first['node_id']}").json()["state"]["sidecar_metadata"]["pacing"]
        assert pacing["source"] == "llm" and pacing["directive"] == "Une cloche sonne au loin."
        assert pacing["metrics"]["stagnating"] is True and pacing["npc_initiative"] is True

        play(client, first["node_id"])
        block5 = fake.narrator[1].split("### [BLOC 5")[1].split("### [BLOC 6")[0]
        assert "Directeur de Tension : Une cloche sonne au loin." in block5
        assert "Directeur de Tension" not in fake.narrator[1].split("### [BLOC 5")[0]  # préfixe intact
    finally:
        drain_sidecar(client)
        client.__exit__(None, None, None)


def test_merge_patch_rejects_mutable_arrays(config_env: Path) -> None:
    with pytest.raises(ValidationError, match=r"never arrays.*state_merge_patch\.entities\.j\.inventaire"):
        WorldUpdate.model_validate({"state_merge_patch": {"entities": {"j": {"inventaire": ["torche"]}}}})
    with pytest.raises(ValidationError, match="reserved"):
        WorldUpdate.model_validate({"state_merge_patch": {"entities_overrides": {"j": {"a": 1}}}})
    WorldUpdate.model_validate({"state_merge_patch": {}, "agenda_deltas": [{"agenda_id": "a", "progress_delta": 0.1}]})

    # La grammaire GBNF rend les tableaux inexprimables dans le patch.
    grammar = (REPO_ROOT / "grammars" / "json_merge_patch.gbnf").read_text(encoding="utf-8")
    rules = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$", grammar, re.M))
    for rule in ("patch-object", "patch-member", "patch-value"):
        assert '"["' not in rules[rule] and "array" not in rules[rule], rule
    assert rules["patch-value"].split("|")[0].strip() == "patch-object"

    # Un provider sans GBNF qui renverrait un tableau : rejet, nœud en échec avec l'état T-1 cloné.
    fake = SidecarLlama(raw_update=json.dumps({**EMPTY_WORLD_UPDATE,
                                               "state_merge_patch": {"inventaire": {"sac": ["torche", "corde"]}}}))
    client, boot = start(config_env, fake)
    try:
        node = play(client, boot["root_node"]["node_id"])
        drain_sidecar(client)
        detail = client.get(f"/nodes/{node['node_id']}").json()
        assert detail["node"]["sidecar_status"] == "failed"
        error = detail["state"]["sidecar_metadata"]["error"]
        assert error["code"] == "INVALID_PATCH"
        assert error["details"][0]["loc"] == ["state_merge_patch"]
        assert "inventaire.sac" in error["details"][0]["msg"]
        assert detail["state"]["world_state"] == boot["root_state"]["world_state"]
    finally:
        client.__exit__(None, None, None)


@pytest.mark.parametrize("scenario", ["timeout", "provider_error", "invalid_json"])
def test_sidecar_failed_clones_parent_state_in_node_states(config_env: Path, scenario: str) -> None:
    gate = asyncio.Event() if scenario == "timeout" else None  # jamais libéré : le Sidecar dépasse son délai
    fake = SidecarLlama(gate=gate, updater_status=503 if scenario == "provider_error" else 200,
                        raw_update="Désolé, je ne peux pas." if scenario == "invalid_json" else None)
    client, boot = start(config_env, fake, extra_env="SIDECAR_TIMEOUT_S=0.5\n" if scenario == "timeout" else "")
    try:
        root = boot["root_node"]["node_id"]
        override = client.post(f"/nodes/{root}/state-override", json={
            "entities_overrides": {boot["entities"][0]["id"]: {"location": "Cave"}}}).json()
        parent = override["node"]["node_id"]
        node = play(client, parent)
        drain_sidecar(client)

        detail = client.get(f"/nodes/{node['node_id']}").json()
        assert detail["node"]["sidecar_status"] == "failed"
        state = detail["state"]
        assert state is not None  # invariant 1:1 : jamais de NULL dans node_states
        assert state["world_state"] == override["state"]["world_state"]  # état T-1 cloné à l'identique
        assert state["npc_agendas"] == override["state"]["npc_agendas"]
        expected_code = {"timeout": "TIMEOUT", "provider_error": "HTTP_5XX", "invalid_json": "INVALID_PATCH"}[scenario]
        assert state["sidecar_metadata"]["status"] == "failed"
        assert state["sidecar_metadata"]["error"]["code"] == expected_code
        # Un nœud `failed` n'est plus verrouillé : le joueur peut poursuivre.
        tree = {n["node_id"]: n for n in client.get(f"/sessions/{boot['session']['id']}/tree").json()["nodes"]}
        assert tree[node["node_id"]]["actions_locked"] is False
        if gate is not None:
            client.portal.call(gate.set)
        assert client.post(f"/nodes/{node['node_id']}/fork", json={"branch_label": "Reprise"}).status_code == 201
    finally:
        client.__exit__(None, None, None)


def test_sidecar_recovers_pending_nodes_at_startup_and_carry_over_without_updater(config_env: Path) -> None:
    fake = SidecarLlama()
    client, boot = start(config_env, fake)
    root, sid = boot["root_node"]["node_id"], boot["session"]["id"]
    db = client.app.state.db
    orphan = db.create_node(NodeCreate(session_id=sid, parent_id=root, user_raw_input="x", assistant_output=NARRATION))
    client.__exit__(None, None, None)  # arrêt « brutal » : nœud resté pending

    with TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake))) as restarted:
        drain_sidecar(restarted)
        assert restarted.get(f"/nodes/{orphan.node_id}").json()["node"]["sidecar_status"] == "committed"

    matrix_path = config_env.parent / "routing_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    del matrix["modules"]["module_e_world_updater"]
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    with TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake))) as no_updater:
        node = play(no_updater, root)
        drain_sidecar(no_updater)
        state = no_updater.get(f"/nodes/{node['node_id']}").json()["state"]
        assert state["sidecar_metadata"]["mode"] == "carry_over"
        assert state["world_state"] == boot["root_state"]["world_state"]


def test_agenda_deltas_accept_entity_qualified_ids() -> None:
    """Forme observée sur gemma-4 réel : l'agenda est qualifié par l'identifiant de l'entité."""
    agendas = {"e1": {"vendre": {"progress": 0.3}}, "e2": {"vendre": {"progress": 0.5}}}
    applied = apply_world_update({"entities": {}}, agendas, WorldUpdate(state_merge_patch={}, agenda_deltas=[
        {"agenda_id": "e1:vendre", "progress_delta": -0.1},
        {"agenda_id": "e2.vendre", "progress_delta": 0.2},
        {"agenda_id": "e9/vendre", "progress_delta": 0.1},  # entité inconnue : non résolu
    ]))
    assert applied.npc_agendas == {"e1": {"vendre": {"progress": 0.2}}, "e2": {"vendre": {"progress": 0.7}}}
    assert applied.agendas[-1] == {"agenda_id": "e9/vendre", "status": "unknown_agenda", "delta": 0.1}


def test_scene_cue_carried_across_lineage(config_env: Path) -> None:
    """MM-03 : le décor courant (dernier `new_scene_cue`) est reporté de nœud en nœud, y compris sur un échec."""
    fake = SidecarLlama(update={**EMPTY_WORLD_UPDATE, "scene_changed": True, "new_scene_cue": "Ruelle sous la pluie"})
    client, boot = start(config_env, fake)
    try:
        meta = lambda node: client.get(f"/nodes/{node['node_id']}").json()["state"]["sidecar_metadata"]  # noqa: E731
        first = play(client, boot["root_node"]["node_id"])
        drain_sidecar(client)
        assert meta(first)["scene"] == {"cue": "Ruelle sous la pluie", "node_id": first["node_id"]}

        fake.update = EMPTY_WORLD_UPDATE  # pas de changement de scène : décor hérité
        second = play(client, first["node_id"])
        drain_sidecar(client)
        assert meta(second)["scene"] == meta(first)["scene"]

        fake.updater_status = 503  # Sidecar en échec : clone de T-1, décor de T-1 conservé
        third = play(client, second["node_id"])
        drain_sidecar(client)
        assert meta(third)["status"] == "failed" and meta(third)["scene"]["cue"] == "Ruelle sous la pluie"
    finally:
        drain_sidecar(client)
        client.__exit__(None, None, None)
