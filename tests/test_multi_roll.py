"""DAG-03 — Multi-Roll Parallèle (POST /turns/multi-roll)."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.models.dag import NodeCreate
from backend.orchestrator.turn_pipeline import roll_temperatures

from .conftest import REPO_ROOT, sidecar_reply

PASS = {"pass": True, "violations": [], "fix_directive": None}


class RollLlama:
    """llama-server simulé. Chaque requête Narrateur attend que les `expected` requêtes soient en vol :
    un envoi séquentiel resterait bloqué (TimeoutError) — preuve d'un dispatch réellement parallèle."""

    def __init__(self, expected: int, fail: set[float] = frozenset(), empty: set[float] = frozenset()):
        self.expected, self.fail, self.empty = expected, set(fail), set(empty)
        self.narrator: list[dict] = []
        self.critic: list[dict] = []
        self.cloud: list[dict] = []
        self.sidecar: list[dict] = []
        self.in_flight = self.peak = 0
        self._all_arrived: asyncio.Event | None = None

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if request.url.host != "llama.test":
            self.cloud.append(body)
            return httpx.Response(503, text="cloud fallback unavailable")
        if (reply := sidecar_reply(body)) is not None:
            self.sidecar.append(body)
            return reply
        if "[ROLE: NARRATOR]" not in body["prompt"]:
            self.critic.append(body)
            return httpx.Response(200, json={"content": json.dumps(PASS), "tokens_predicted": 20, "stopped_eos": True})

        self._all_arrived = self._all_arrived or asyncio.Event()
        self.narrator.append(body)
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        if len(self.narrator) >= self.expected:
            self._all_arrived.set()
        try:
            await asyncio.wait_for(self._all_arrived.wait(), timeout=2.0)
        finally:
            self.in_flight -= 1
        temperature = body["temperature"]
        if temperature in self.fail:
            return httpx.Response(500, text="slot crashed")
        content = "" if temperature in self.empty else json.dumps(
            {"type": "narration", "text": f"Variante à T={temperature}."}) + "\n"
        return httpx.Response(200, json={"content": content, "tokens_predicted": 30, "tokens_evaluated": 800,
                                         "stopped_eos": True})


def start(config_env: Path, fake: RollLlama, matrix: dict | None = None) -> tuple[TestClient, dict]:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    if matrix is not None:
        (config_env.parent / "routing_matrix.json").write_text(json.dumps(matrix), encoding="utf-8")
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    boot = client.post("/sessions", json={"title": "Rolls", "entities": [{"name": "Julien"}]}).json()
    return client, boot


def test_multi_roll_creates_m_sibling_nodes(config_env: Path) -> None:
    fake = RollLlama(expected=2)
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        # M = 2 par défaut en local (--parallel 2).
        response = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": "J'entre."})
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["m"] == 2 and body["failures"] == []
        nodes = [r["node"] for r in body["nodes"]]
        assert len(nodes) == 2 and len({n["node_id"] for n in nodes}) == 2
        assert {n["parent_id"] for n in nodes} == {root}  # frères
        assert all(n["node_type"] == "turn" and n["user_raw_input"] == "J'entre." for n in nodes)
        assert [n["assistant_output"] for n in nodes] == ["Variante à T=0.85.", "Variante à T=1.05."]
        assert [r["critic"]["status"] for r in body["nodes"]] == ["pass", "pass"]
        children = client.get(f"/nodes/{root}/children").json()
        assert sorted(c["node_id"] for c in children) == sorted(n["node_id"] for n in nodes)
        xray = client.get(f"/nodes/{nodes[1]['node_id']}").json()["node"]["xray_metadata"]["multi_roll"]
        assert xray == {"group_id": body["group_id"], "index": 1, "m": 2, "temperature": 1.05,
                        "dispatch": "dynamic_slot"}
    finally:
        client.__exit__(None, None, None)

    # Panne partielle : 1 roll sur 3 échoue => les M-1 = 2 nœuds valides sont renvoyés.
    temps = roll_temperatures(0.85, 3)
    fake = RollLlama(expected=3, fail={temps[1]})
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        body = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": "x", "m": 3}).json()
        assert [r["index"] for r in body["nodes"]] == [0, 2]
        assert body["failures"] == [{"index": 1, "temperature": temps[1],
                                     # primaire local en 500 puis fallback Cloud en 503 : dernière erreur
                                     "error": {"code": "HTTP_5XX", "message": "cloud fallback unavailable",
                                               "status_code": 503}}]
        assert len(client.get(f"/nodes/{root}/children").json()) == 2

        # Initiative PNJ en Multi-Roll.
        fake.narrator.clear()
        fake.expected = 2
        fake._all_arrived = None
        fake.fail = set()
        npc = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": None}).json()
        assert {r["node"]["node_type"] for r in npc["nodes"]} == {"npc_initiative"}
    finally:
        client.__exit__(None, None, None)

    # Échec total : 502, aucun nœud persisté.
    fake = RollLlama(expected=2, empty=set(roll_temperatures(0.85, 2)))
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        response = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": "x"})
        assert response.status_code == 502
        detail = response.json()["detail"]
        assert detail["code"] == "ALL_ROLLS_FAILED" and len(detail["failures"]) == 2
        assert {f["error"]["code"] for f in detail["failures"]} == {"EMPTY_RESPONSE"}
        assert client.get(f"/nodes/{root}/children").json() == []
    finally:
        client.__exit__(None, None, None)


def test_multi_roll_omits_fixed_slot_for_parallel_dispatch(config_env: Path) -> None:
    fake = RollLlama(expected=3)
    client, boot = start(config_env, fake)
    try:
        body = client.post("/turns/multi-roll",
                           json={"parent_node_id": boot["root_node"]["node_id"], "user_input": "x", "m": 3}).json()
        assert body["dispatch"] == {"id_slot": None, "temperatures": [0.85, 1.05, 0.65]}
        assert len(fake.narrator) == 3
        assert all("id_slot" not in b for b in fake.narrator)  # répartition dynamique sur les Slots 0 et 1
        assert sorted(b["temperature"] for b in fake.narrator) == [0.65, 0.85, 1.05]
        assert fake.peak == 3  # les 3 générations étaient en vol simultanément
        assert len({b["prompt"] for b in fake.narrator}) == 1  # prompt identique => Prefix Cache partagé
        assert all(b["cache_prompt"] is True for b in fake.narrator)
        # Le Critic, lui, reste sur son slot fixe et sous grammaire GBNF.
        assert len(fake.critic) == 3 and all(b["id_slot"] == 0 and "grammar" in b for b in fake.critic)
    finally:
        client.__exit__(None, None, None)


def test_multi_roll_defaults_to_three_on_cloud(config_env: Path) -> None:
    async def cloud(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":  # décompte de tokens (llama-server local)
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        cloud.bodies.append(body)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"type": "narration", "text": f"Cloud T={body['temperature']}"})}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5}})
    cloud.bodies = []  # type: ignore[attr-defined]

    matrix = {"modules": {"module_c_narrator": {"primary": {"type": "cloud_api", "provider": "openrouter",
                                                            "model": "m", "temperature": 0.7}}}}
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    (config_env.parent / "routing_matrix.json").write_text(json.dumps(matrix), encoding="utf-8")
    with TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(cloud))) as client:
        root = client.post("/sessions", json={"title": "C"}).json()["root_node"]["node_id"]
        body = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": "x"}).json()
        assert body["m"] == 3 and len(body["nodes"]) == 3
        assert sorted(b["temperature"] for b in cloud.bodies) == [0.5, 0.7, 0.9]


def test_multi_roll_locks(config_env: Path) -> None:
    client, boot = start(config_env, RollLlama(expected=2))
    try:
        db = client.app.state.db
        root = boot["root_node"]["node_id"]
        pending = db.create_node(NodeCreate(session_id=boot["session"]["id"], parent_id=root,
                                            user_raw_input="y", assistant_output="z"))
        response = client.post("/turns/multi-roll", json={"parent_node_id": pending.node_id, "user_input": "x"})
        assert response.status_code == 409 and response.json()["detail"]["code"] == "SIDECAR_PENDING"

        lock = client.app.state.turn_pipeline.locks.get(boot["session"]["id"])
        client.portal.call(lock.acquire)
        try:
            response = client.post("/turns/multi-roll", json={"parent_node_id": root, "user_input": "x"})
            assert response.status_code == 409 and response.json()["detail"]["code"] == "TURN_IN_PROGRESS"
        finally:
            lock.release()
        assert client.post("/turns/multi-roll", json={"parent_node_id": root, "m": 9}).status_code == 422
    finally:
        client.__exit__(None, None, None)
