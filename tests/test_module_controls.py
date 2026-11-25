"""MVP-01 — Panneau de contrôle modulaire global : interrupteurs à chaud, bascule de routage, disjoncteur."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import ConfigManager, ModuleControl
from backend.connectors.cloud_openai import CloudOpenAIConnector
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.main import create_app
from backend.models.contracts import ModuleRequest
from backend.router.provider_router import ProviderRouter, StreamResult

from .conftest import EMPTY_WORLD_UPDATE, NO_STAGNATION, REPO_ROOT, drain_sidecar

NARRATION = "Julien essuie le comptoir sans lever les yeux."
PASS = {"pass": True, "violations": [], "fix_directive": None}
OPTIONAL = ["module_b_sublimator", "module_c_pacing", "module_d_critic", "module_e_world_updater",
            "module_f_tts", "module_f_visuals", "module_f_bgm", "module_f_sfx"]
ENTITY = {"name": "Julien", "initial_state": {"location": "Boutique", "inventaire": {"torche": {"qty": 1}}},
          "initial_agendas": {"vendre": {"objective": "Vendre la clé", "progress": 0.2, "threshold": 0.8}}}


class RoleLlama:
    """llama-server simulé qui compte les appels par rôle."""

    def __init__(self, update: dict | None = None) -> None:
        self.update = update or EMPTY_WORLD_UPDATE
        self.calls: list[str] = []

    def count(self, role: str) -> int:
        return self.calls.count(role)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if request.url.host != "llama.test":
            return httpx.Response(503, text="cloud disabled in tests")
        prompt = body["prompt"]
        for role, reply in (("WORLD_UPDATER", self.update), ("PACING", NO_STAGNATION), ("CRITIC", PASS)):
            if f"[ROLE: {role}]" in prompt:
                self.calls.append(role)
                return httpx.Response(200, json={"content": json.dumps(reply), "stopped_eos": True})
        if "[ROLE: SUBLIMATOR]" in prompt:
            self.calls.append("SUBLIMATOR")
            return httpx.Response(200, json={"content": "Je pose la main sur le comptoir.", "stopped_eos": True})
        self.calls.append("NARRATOR")
        line = json.dumps({"type": "narration", "text": NARRATION}) + "\n"
        if not body.get("stream"):
            return httpx.Response(200, json={"content": line, "stopped_eos": True})
        frames = [{"content": line, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
        return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                              headers={"content-type": "text/event-stream"})


def start(config_env: Path, fake: RoleLlama) -> tuple[TestClient, dict]:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    return client, client.post("/sessions", json={"title": "Panneau", "entities": [ENTITY]}).json()


def turn(client: TestClient, parent: str, **extra) -> tuple[list[tuple[str, dict]], dict]:
    response = client.post("/turns/execute", json={"parent_node_id": parent, "user_input": "Je salue.", **extra})
    assert response.status_code == 200, response.text
    events = []
    for frame in response.text.strip().split("\n\n"):
        name = next(line[7:] for line in frame.splitlines() if line.startswith("event: "))
        events.append((name, json.loads(frame.split("data: ", 1)[1])))
    committed = [data for name, data in events if name == "turn_committed"]
    assert committed, events
    return events, committed[0]["node"]


def modules_by_id(body: dict) -> dict[str, dict]:
    return {m["module_id"]: m for m in body["modules"]}


# --------------------------------------------------------------------------- #
# DoD
# --------------------------------------------------------------------------- #
def test_hot_toggle_all_modules_off_runs_cleanly(config_env: Path) -> None:
    fake = RoleLlama(update={**EMPTY_WORLD_UPDATE, "scene_changed": True, "new_scene_cue": "Boutique, crépuscule",
                             "state_merge_patch": {"meteo": {"pluie": True}}})
    client, boot = start(config_env, fake)
    try:
        root, sid = boot["root_node"]["node_id"], boot["session"]["id"]
        # Tour 1, tous modules actifs : Critic + Sidecar (World Updater, Directeur de Tension).
        events, first = turn(client, root)
        assert first["sidecar_status"] == "pending"
        drain_sidecar(client)
        assert fake.count("CRITIC") == 1 and fake.count("WORLD_UPDATER") == 1
        first_state = client.get(f"/nodes/{first['node_id']}").json()["state"]
        assert first_state["sidecar_metadata"]["scene"]["cue"] == "Boutique, crépuscule"

        # Bascule à chaud : tous les modules optionnels coupés, sans redémarrage.
        body = client.patch("/config/modules", json={"modules": {m: {"enabled": False} for m in OPTIONAL}}).json()
        assert body["pure_mode"] is True
        assert all(not modules_by_id(body)[m]["enabled"] for m in OPTIONAL)
        assert modules_by_id(body)["module_c_narrator"]["enabled"] is True
        controls = json.loads((config_env.parent / "module_controls.json").read_text(encoding="utf-8"))
        assert set(controls["modules"]) == set(OPTIONAL)  # persistées hors de la matrice versionnée
        assert client.post("/config/reload").status_code == 200  # hot-reload de la matrice : bascules conservées
        assert client.get("/config/modules").json()["pure_mode"] is True
        assert "module_d_critic" not in client.get("/health").json()["modules_enabled"]

        # Sublimateur coupé : contournement, aucun appel LLM.
        calls_before = len(fake.calls)
        sub = client.post("/modules/sublimate", json={"parent_node_id": first["node_id"], "user_input": "salut"})
        assert sub.json()["enabled"] is False

        # Tour en mode pur : Narrateur seul, nœud `committed` d'emblée, état T-1 reporté (scène comprise).
        parent_before = client.get(f"/nodes/{first['node_id']}").json()
        events, pure = turn(client, first["node_id"], user_sublimated_text="Je salue d'un signe de tête.")
        names = [name for name, _ in events]
        assert fake.calls[calls_before:] == ["NARRATOR"]
        assert "critic_verdict" not in names and "error" not in names
        assert dict(events)["turn_started"]["critic_enabled"] is False
        assert dict(events)["tts_release"]["reason"] == "critic_disabled"
        assert pure["sidecar_status"] == "committed" and pure["user_sublimated_text"] is None
        assert client.app.state.sidecar._tasks == set()  # aucun Sidecar planifié
        pure_view = client.get(f"/nodes/{pure['node_id']}").json()
        assert pure_view["state"]["world_state"] == first_state["world_state"]
        assert pure_view["state"]["npc_agendas"] == first_state["npc_agendas"]
        assert pure_view["state"]["sidecar_metadata"]["mode"] == "carry_over"
        assert pure_view["state"]["sidecar_metadata"]["scene"] == first_state["sidecar_metadata"]["scene"]
        assert client.get(f"/nodes/{first['node_id']}").json() == parent_before  # DAG immuable
        lineage = [n["node_id"] for n in client.get(f"/nodes/{pure['node_id']}/lineage").json()]
        assert lineage == [root, first["node_id"], pure["node_id"]]

        # Fork et Multi-Roll immédiatement disponibles (aucun Sidecar pendant).
        fork = client.post(f"/nodes/{pure['node_id']}/fork", json={"branch_label": "Pur"})
        assert fork.status_code == 201
        assert fork.json()["state"]["sidecar_metadata"]["scene"]["cue"] == "Boutique, crépuscule"
        rolls = client.post("/turns/multi-roll", json={"parent_node_id": pure["node_id"], "user_input": "Et alors ?"})
        assert rolls.status_code == 201
        assert {n["node"]["sidecar_status"] for n in rolls.json()["nodes"]} == {"committed"}
        assert fake.count("CRITIC") == 1  # aucun audit en mode pur

        # Modules multimédias coupés : refus clair, le récit continue.
        audio = client.post(f"/audio/nodes/{pure['node_id']}/synthesize")
        assert audio.status_code == 503 and audio.json()["detail"]["code"] == "TTS_DISABLED"
        forge = client.post("/system/pause-and-forge", json={"session_id": sid, "decors": [{"cue": "Ruelle"}]})
        assert forge.status_code == 503 and forge.json()["detail"]["code"] == "VISUALS_DISABLED"

        # Retour à chaud à la configuration versionnée : Critic et Sidecar reprennent.
        body = client.patch("/config/modules", json={"reset": True}).json()
        assert body["pure_mode"] is False and not any(m["overridden"] for m in body["modules"])
        _, again = turn(client, pure["node_id"])
        assert again["sidecar_status"] == "pending"
        drain_sidecar(client)
        assert fake.count("CRITIC") == 2 and fake.count("WORLD_UPDATER") == 2
        assert client.get(f"/nodes/{again['node_id']}").json()["node"]["sidecar_status"] == "committed"
    finally:
        client.__exit__(None, None, None)


# --------------------------------------------------------------------------- #
# Tests complémentaires
# --------------------------------------------------------------------------- #
def test_module_routing_hot_switch_local_cloud_manual(config_env: Path) -> None:
    fake = RoleLlama()
    client, boot = start(config_env, fake)
    try:
        body = client.get("/config/modules").json()
        modules = modules_by_id(body)
        assert list(modules)[:3] == ["module_a_forge", "module_b_sublimator", "module_c_narrator"]
        assert modules["module_a_forge"]["available_modes"] == ["local", "cloud", "manual"]
        assert modules["module_d_critic"]["available_modes"] == ["local", "cloud"]
        assert modules["module_f_tts"]["available_modes"] == ["local"]
        assert modules["module_f_tts"]["runtime"] == {"engine_loaded": False}
        assert body["pure_mode"] is False and body["breakers"] == {}

        # Narrateur -> Cloud : le profil Cloud de la matrice passe en primaire, le slot local devient le fallback.
        narrator = modules_by_id(client.patch("/config/modules", json={
            "modules": {"module_c_narrator": {"mode": "cloud"}}}).json())["module_c_narrator"]
        assert narrator["mode"] == "cloud" and narrator["primary"]["provider"] == "openrouter"
        assert narrator["primary"]["api_key_configured"] is True
        assert narrator["fallback"]["profile_id"] == "local_llama_server_slot_0"
        # Cloud indisponible (503 simulé) : bascule transparente vers le slot local.
        _, node = turn(client, boot["root_node"]["node_id"])
        drain_sidecar(client)
        xray = client.get(f"/nodes/{node['node_id']}").json()["node"]["xray_metadata"]["narrator"]
        assert xray["provider_profile"] == "local_llama_server_slot_0" and xray["fallback_used"] is True

        # Critic -> Cloud explicite (provider/modèle choisis) : profil synthétisé, repli local conservé.
        critic = modules_by_id(client.patch("/config/modules", json={"modules": {"module_d_critic": {
            "cloud": {"provider": "anthropic", "model": "claude-sonnet-5-5"}}}}).json())["module_d_critic"]
        assert critic["mode"] == "cloud" and critic["primary"]["model"] == "claude-sonnet-5-5"
        assert critic["primary"]["api_key_configured"] is False
        assert critic["fallback"]["gbnf_grammar"] == "critic_verdict.gbnf"
        # Retour en local : surcharge effacée (identique à la matrice versionnée).
        critic = modules_by_id(client.patch("/config/modules", json={
            "modules": {"module_d_critic": {"mode": "local"}}}).json())["module_d_critic"]
        assert critic["mode"] == "local" and critic["overridden"] is False and critic["fallback"] is None
        # Forgeur : Manuel (export SOTA) <-> Local.
        forge = modules_by_id(client.patch("/config/modules", json={
            "modules": {"module_a_forge": {"mode": "local"}}}).json())["module_a_forge"]
        assert forge["primary"]["type"] == "local_llama_server" and forge["fallback"] is None

        errors = [
            ({"module_c_narrator": {"enabled": False}}, 422, "MODULE_NOT_TOGGLEABLE"),
            ({"module_z_unknown": {"enabled": False}}, 404, "UNKNOWN_MODULE"),
            ({"module_d_critic": {"mode": "manual"}}, 422, "MODE_NOT_AVAILABLE"),
            ({"module_f_tts": {"mode": "cloud"}}, 422, "MODE_NOT_AVAILABLE"),
            ({"module_d_critic": {"mode": "local", "cloud": {"provider": "openai", "model": "x"}}}, 422,
             "CLOUD_CHOICE_REQUIRES_CLOUD_MODE"),
        ]
        version = client.get("/config/modules").json()["config_version"]
        for patch, status, code in errors:
            response = client.patch("/config/modules", json={"modules": patch})
            assert response.status_code == status and response.json()["detail"]["code"] == code, patch
        assert client.get("/config/modules").json()["config_version"] == version  # rejet atomique
        assert client.patch("/config/modules", json={"bogus": 1}).status_code == 422
    finally:
        client.__exit__(None, None, None)

    # Persistance : un nouveau processus relit les surcharges ; un fichier corrompu est ignoré sans planter.
    manager = ConfigManager(env_file=config_env)
    assert manager.routing_matrix.modules["module_c_narrator"].primary.type == "cloud_api"
    assert "+" in manager.version
    (config_env.parent / "module_controls.json").write_text("{not json", encoding="utf-8")
    manager = ConfigManager(env_file=config_env)
    assert manager.routing_matrix.modules["module_c_narrator"].primary.type == "local_llama_server"
    assert "+" not in manager.version
    # Une surcharge devenue invalide après modification de la matrice est ignorée (journalisée).
    manager.patch_modules({"module_d_critic": ModuleControl(enabled=False)})
    matrix_path = config_env.parent / "routing_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    del matrix["modules"]["module_d_critic"]
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    manager.reload()
    assert "module_d_critic" not in manager.routing_matrix.modules


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.mark.parametrize("streaming", [False, True])
def test_router_circuit_breaker_skips_dead_endpoint(config_env: Path, streaming: bool) -> None:
    """Serveur local arrêté : un seul échec de connexion payé, puis bascule immédiate jusqu'à l'échéance."""
    state = {"llama_up": False, "llama_calls": 0, "cloud_calls": 0, "llama_status": 200}

    def transport(request: httpx.Request) -> httpx.Response:
        if request.url.host == "llama.test":
            state["llama_calls"] += 1
            if not state["llama_up"]:
                raise httpx.ConnectError("connection refused", request=request)
            if state["llama_status"] != 200:
                return httpx.Response(state["llama_status"], text="loading model")
            text = "local"
        else:
            state["cloud_calls"] += 1
            text = "cloud"
        if streaming:
            frames = [{"choices": [{"delta": {"content": text}}]}] if request.url.host != "llama.test" else \
                [{"content": text, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
            payload = "".join(f"data: {json.dumps(f)}\n\n" for f in frames) + "data: [DONE]\n\n"
            return httpx.Response(200, content=payload.encode(), headers={"content-type": "text/event-stream"})
        if request.url.host == "llama.test":
            return httpx.Response(200, json={"content": text, "stopped_eos": True})
        return httpx.Response(200, json={"choices": [{"message": {"content": text}, "finish_reason": "stop"}]})

    async def scenario() -> None:
        manager = ConfigManager(env_file=config_env, settings_overrides={"router_breaker_cooldown_s": 15.0})
        clock = Clock()
        async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
            settings = lambda: manager.settings  # noqa: E731
            router = ProviderRouter(manager, LlamaCppConnector(http, settings), CloudOpenAIConnector(http, settings),
                                    clock=clock)

            async def call(module_id: str = "module_c_narrator"):
                request = ModuleRequest(prompt="Bonjour", output_format="text")
                if not streaming:
                    return await router.dispatch(module_id, request)
                result = None
                async for item in router.stream_dispatch(module_id, request):
                    if isinstance(item, StreamResult):
                        result = item.envelope
                return result

            first = await call()
            assert first.status == "success" and first.data["text"] == "cloud" and first.fallback_used
            assert first.attempts[0].error["code"] == "UNAVAILABLE" and state["llama_calls"] == 1
            assert router.breakers.state()["local_llama_server"]["state"] == "open"

            # Disjoncteur ouvert : le slot local est sauté sans appel réseau (0 ms), y compris pour les autres slots.
            second = await call()
            assert second.attempts[0].error["code"] == "CIRCUIT_OPEN" and second.attempts[0].latency_ms == 0
            assert state["llama_calls"] == 1 and second.data["text"] == "cloud"
            critic = await call("module_d_critic")  # aucun fallback : erreur immédiate
            assert critic.status == "error" and critic.data["error"]["code"] == "CIRCUIT_OPEN"
            assert state["llama_calls"] == 1

            # Échéance : un appel d'essai (semi-ouvert). Serveur toujours arrêté => rouvert.
            clock.now += 16
            assert router.breakers.state()["local_llama_server"]["state"] == "half_open"
            await call()
            assert state["llama_calls"] == 2 and router.breakers.state()["local_llama_server"]["failures"] == 2
            # Serveur joignable mais en erreur applicative (503 au chargement) : l'endpoint répond => fermé.
            clock.now += 16
            state.update(llama_up=True, llama_status=503)
            await call()
            assert router.breakers.state() == {}
            # Serveur relancé : réponse locale.
            state["llama_status"] = 200
            ok = await call()
            assert ok.data["text"] == "local" and not ok.fallback_used

            # Réarmement explicite (relance du llama-server par le ProcessLifecycleManager).
            state["llama_up"] = False
            await call()
            assert "local_llama_server" in router.breakers.state()
            router.breakers.reset("local_llama_server")
            state["llama_up"] = True
            assert (await call()).data["text"] == "local"

            # Module coupé : enveloppe d'erreur immédiate, aucun appel.
            manager.patch_modules({"module_d_critic": ModuleControl(enabled=False)})
            calls = state["llama_calls"]
            disabled = await call("module_d_critic")
            assert disabled.data["error"]["code"] == "MODULE_DISABLED" and state["llama_calls"] == calls

    asyncio.run(scenario())


def test_toggle_endpoints_report_breaker_and_reset(config_env: Path) -> None:
    fake = RoleLlama()
    client, _ = start(config_env, fake)
    try:
        router = client.app.state.router
        from backend.connectors.base import ConnectorError
        router.breakers.failure("local_llama_server", ConnectorError("UNAVAILABLE", "refused", connect_failure=True))
        narrator = modules_by_id(client.get("/config/modules").json())["module_c_narrator"]
        assert narrator["breaker"]["state"] == "open" and narrator["breaker"]["failures"] == 1
        assert client.post("/config/breakers/reset").json()["breakers"] == {}
        # TTS coupé puis rallumé à chaud : le moteur absent est signalé distinctement.
        client.patch("/config/modules", json={"modules": {"module_f_tts": {"enabled": False}}})
        client.patch("/config/modules", json={"modules": {"module_f_tts": {"enabled": True}}})
        assert client.get("/config/modules").json()["modules"][-2]["overridden"] is False
    finally:
        client.__exit__(None, None, None)
