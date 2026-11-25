"""ORCH-02 — Endpoint Exécution Tour Narratif (POST /turns/execute, SSE)."""

from __future__ import annotations

import json
import shutil
from contextlib import aclosing
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.orchestrator.turn_pipeline import TurnRequest

from .conftest import REPO_ROOT, drain_sidecar, sidecar_reply

ALLOWED_EVENTS = {"turn_started", "stage_cue", "text_chunk", "sfx_cue", "critic_verdict",
                  "correction_applied", "tts_release", "tts_withheld", "turn_committed", "error",
                  "sfx"}  # M9 : bruitage résolu (EXT-01)

GODMODING = [
    '{"type": "narration", "text": "Tu cèdes et tu lui tends ta bourse."}\n',
]
FIXED = [
    '{"type": "stage", "char": "Julien", "emotion": "méfiant", "pos": "left"}\n',
    '{"type": "dialogue", "char": "Julien", "emotion": "méfiant", "text": "La clé ? Jamais."}\n',
]
PASS = {"pass": True, "violations": [], "fix_directive": None}
REJECT = {"pass": False, "violations": ["Godmoding: le Narrateur fait agir le joueur."],
          "fix_directive": "Ne décris que les actions et répliques de Julien."}


class ScriptedLlama:
    """llama-server simulé : /completion en stream (Narrateur) ou complet (Critic), /tokenize."""

    def __init__(self, narrations: list[list[str]], verdicts: list[dict | str] | None = None):
        self.narrations = list(narrations)
        self.verdicts = list(verdicts or [])
        self.narrator_prompts: list[str] = []
        self.critic_prompts: list[str] = []
        self.sidecar_prompts: list[str] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if request.url.host != "llama.test":
            return httpx.Response(503, text="cloud disabled in tests")
        if (reply := sidecar_reply(body)) is not None:
            self.sidecar_prompts.append(body["prompt"])
            return reply
        if body.get("stream"):
            self.narrator_prompts.append(body["prompt"])
            pieces = self.narrations.pop(0)
            frames = [{"content": p, "stop": False} for p in pieces]
            frames.append({"content": "", "stop": True, "tokens_predicted": 40, "tokens_evaluated": 900,
                           "stopped_eos": True})
            payload = "".join(f"data: {json.dumps(f)}\n\n" for f in frames)
            return httpx.Response(200, content=payload.encode(), headers={"content-type": "text/event-stream"})
        self.critic_prompts.append(body["prompt"])
        assert "grammar" in body  # le Critic est contraint par critic_verdict.gbnf
        verdict = self.verdicts.pop(0)
        content = verdict if isinstance(verdict, str) else json.dumps(verdict)
        return httpx.Response(200, json={"content": content, "tokens_predicted": 30, "tokens_evaluated": 950,
                                         "stopped_eos": True})


def parse_sse(raw: str) -> list[tuple[str, dict]]:
    events = []
    for frame in raw.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
        events.append((fields["event"], json.loads(fields["data"])))
    return events


@pytest.fixture
def grammars(config_env: Path) -> None:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)


def start(config_env: Path, fake: ScriptedLlama) -> tuple[TestClient, dict]:
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    boot = client.post("/sessions", json={
        "title": "La Clé Ruinée",
        "entities": [{"name": "Julien", "invariants": {"core_traits": ["Rusé"]},
                      "initial_state": {"location": "Boutique"}}],
    }).json()
    return client, boot


def execute(client: TestClient, **payload) -> list[tuple[str, dict]]:
    response = client.post("/turns/execute", json=payload)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return parse_sse(response.text)


def test_optimistic_streaming_with_critic_retry(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([GODMODING, FIXED], [REJECT, PASS])
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        events = execute(client, parent_node_id=root, user_input="Je lui demande la clé.")
        names = [name for name, _ in events]
        assert names == [
            "turn_started",
            "text_chunk",            # brouillon 0 streamé immédiatement (optimiste)
            "critic_verdict",        # rejet
            "correction_applied",    # notification UI + réécriture
            "stage_cue", "text_chunk",
            "critic_verdict",        # validation
            "tts_release",           # TTS débloqué seulement après pass == true (MOD-D1)
            "turn_committed",
        ]
        data = dict(events[0][1])
        assert data["critic_enabled"] is True and data["node_type"] == "turn"
        assert events[1][1]["attempt"] == 0 and "bourse" in events[1][1]["text"]
        assert events[2][1] == {"attempt": 0, "status": "fail", **REJECT}
        assert events[3][1]["notice"] == "Correction de cohérence appliquée"
        assert events[3][1]["discarded_attempt"] == 0
        assert events[5][1] == {"kind": "dialogue", "char": "Julien", "emotion": "méfiant",
                                "text": "La clé ? Jamais.", "attempt": 1}
        assert events[6][1]["pass"] is True

        # La ré-inférence porte la directive corrective en queue, avec des Blocs 1-4 inchangés.
        first, second = fake.narrator_prompts
        assert "Ne décris que les actions et répliques de Julien." in second
        assert "Ne décris que" not in first
        cut = first.index("### [BLOC 5")
        assert second[:cut] == first[:cut]
        assert fake.critic_prompts[0][:cut] == first[:cut]  # Critic : même préfixe (Prefix Cache)

        node = events[-1][1]["node"]
        assert node["sidecar_status"] == "pending"  # écrit immédiatement, état calculé par le Sidecar
        drain_sidecar(client)
        detail = client.get(f"/nodes/{node['node_id']}").json()
        assert detail["node"]["assistant_output"] == "Julien : « La clé ? Jamais. »"
        assert detail["node"]["sidecar_status"] == "committed"
        xray = detail["node"]["xray_metadata"]
        (draft,) = xray["drafts_rejected"]
        assert draft | {"provider_profile": None, "latency_ms": None, "prompt_tokens": None, "events": None} == {
            "attempt": 0, "text": "Tu cèdes et tu lui tends ta bourse.",
            "violations": REJECT["violations"], "fix_directive": REJECT["fix_directive"],
            "provider_profile": None, "latency_ms": None, "prompt_tokens": None, "events": None,
        }
        assert [a["status"] for a in xray["critic"]["audits"]] == ["fail", "pass"]
        assert xray["prompt"]["role"] == "NARRATOR" and xray["prompt"]["tokens_exact"] is True
        assert [b["index"] for b in xray["prompt"]["blocks"]] == [1, 2, 3, 4, 5, 6, 7]
        assert detail["state"]["world_state"] == boot["root_state"]["world_state"]  # patch vide du Sidecar simulé
    finally:
        client.__exit__(None, None, None)


def test_npc_initiative_null_input(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([['{"type": "narration", "text": "Julien verrouille la porte derrière toi."}\n']], [PASS])
    client, boot = start(config_env, fake)
    try:
        events = execute(client, parent_node_id=boot["root_node"]["node_id"], user_input=None)
        assert events[0] == ("turn_started", {**events[0][1], "node_type": "npc_initiative"})
        node = events[-1][1]["node"]
        assert events[-1][0] == "turn_committed"
        assert node["node_type"] == "npc_initiative" and node["user_raw_input"] is None
        assert node["assistant_output"] == "Julien verrouille la porte derrière toi."
        prompt = fake.narrator_prompts[0]
        assert prompt.endswith("### [BLOC 7 — INPUT DU TOUR]\n\n\n")  # Bloc 7 vide
        assert "Joueur :" not in prompt.split("### [BLOC 7")[1]
    finally:
        client.__exit__(None, None, None)


def test_sse_emits_typed_events_without_raw_json_leaks(config_env: Path, grammars: None) -> None:
    raw = (
        "```jsonl\n"
        '{"type": "stage", "char": "Julien", "emotion": "tendu", "outfit": "tablier", "pos": "center"}\n'
        '{"type": "narration", "text": "Les étagères grincent {doucement}."}\n'
        '{"type": "sfx", "cue": "footsteps_stone", "vol": 1.7}\n'
        '{"type": "dialogue", "char": "Julien", "emotion": "hostile", "text": "Dehors."}'
        '{"type": "narration", "text": "Il désigne la porte."}\n'
        "```\n"
        '{"type": "narration", "text": "Fin tronqu'
    )
    # Découpage arbitraire, y compris au milieu des clés et des chaînes JSON.
    pieces = [raw[i:i + 7] for i in range(0, len(raw), 7)]
    fake = ScriptedLlama([pieces], [PASS])
    client, boot = start(config_env, fake)
    try:
        events = execute(client, parent_node_id=boot["root_node"]["node_id"], user_input="Je fouille.")
        assert {name for name, _ in events} <= ALLOWED_EVENTS
        content = [(n, d) for n, d in events if n in {"stage_cue", "text_chunk", "sfx_cue"}]
        assert [n for n, _ in content] == ["stage_cue", "text_chunk", "sfx_cue", "text_chunk", "text_chunk",
                                           "text_chunk"]
        assert content[0][1] == {"char": "Julien", "emotion": "tendu", "outfit": "tablier", "pos": "center",
                                 "attempt": 0}
        assert content[2][1] == {"cue": "footsteps_stone", "vol": 1.0, "attempt": 0}  # volume borné
        texts = [d["text"] for n, d in content if n == "text_chunk"]
        assert texts == ["Les étagères grincent {doucement}.", "Dehors.", "Il désigne la porte.", "Fin tronqu"]
        for name, data in events:
            if name == "text_chunk":
                assert '"type"' not in data["text"] and '{"' not in data["text"] and "```" not in data["text"]
        committed = events[-1][1]["node"]
        assert "{" not in committed["assistant_output"].replace("{doucement}", "")
        assert "```" not in committed["assistant_output"]
    finally:
        client.__exit__(None, None, None)


def test_empty_response_rolls_back(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([["```jsonl\n", "```\n"]])
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        events = execute(client, parent_node_id=root, user_input="…")
        assert events[-1] == ("error", {"code": "EMPTY_RESPONSE", "message": "narrator returned no narrative text"})
        assert client.get(f"/nodes/{root}/children").json() == []  # aucun nœud fragmentaire persisté
    finally:
        client.__exit__(None, None, None)


async def test_client_disconnect_rolls_back(config_env: Path, grammars: None) -> None:
    fake = ScriptedLlama([GODMODING + FIXED, FIXED], [PASS, PASS])
    app = create_app(env_file=config_env, transport=httpx.MockTransport(fake))
    async with app.router.lifespan_context(app):
        db, pipeline = app.state.db, app.state.turn_pipeline
        root = db.create_session(_session_payload(), {"modules": {}}).root_node.node_id

        # 1) Déconnexion pendant le streaming : le générateur est fermé avant la fin.
        async with aclosing(pipeline.run(TurnRequest(parent_node_id=root, user_input="x"))) as events:
            async for event in events:
                if event.event == "text_chunk":
                    break
        assert db.get_children(root) == []
        assert not pipeline.locks.get(db.get_node(root).session_id).locked()  # verrou libéré

        # 2) Déconnexion détectée juste avant le commit.
        async def gone() -> bool:
            return True

        names = [e.event async for e in pipeline.run(TurnRequest(parent_node_id=root, user_input="x"),
                                                     is_disconnected=gone)]
        assert "turn_committed" not in names and db.get_children(root) == []


def test_turn_concurrency_and_state_guards(config_env: Path, grammars: None) -> None:
    client, boot = start(config_env, ScriptedLlama([]))
    root = boot["root_node"]["node_id"]
    try:
        pipeline = client.app.state.turn_pipeline
        lock = pipeline.locks.get(boot["session"]["id"])
        client.portal.call(lock.acquire)
        try:
            response = client.post("/turns/execute", json={"parent_node_id": root, "user_input": "x"})
            assert response.status_code == 409 and response.json()["detail"]["code"] == "TURN_IN_PROGRESS"
        finally:
            lock.release()

        db = client.app.state.db
        from backend.models.dag import NodeCreate
        pending = db.create_node(NodeCreate(session_id=boot["session"]["id"], parent_id=root,
                                            user_raw_input="y", assistant_output="z"))
        response = client.post("/turns/execute", json={"parent_node_id": pending.node_id, "user_input": "x"})
        assert response.status_code == 409 and response.json()["detail"]["code"] == "SIDECAR_PENDING"
        assert client.post("/turns/execute", json={"parent_node_id": "ghost"}).status_code == 404
    finally:
        client.__exit__(None, None, None)


def test_critic_unavailable_or_exhausted_keeps_last_draft(config_env: Path, grammars: None) -> None:
    # Verdict illisible => audit « invalid_verdict », le tour est tout de même validé.
    fake = ScriptedLlama([FIXED], ["pas du JSON"])
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        events = execute(client, parent_node_id=root, user_input="x")
        assert events[-3] == ("critic_verdict", {"attempt": 0, "status": "invalid_verdict"})
        assert events[-2][0] == "tts_release" and events[-2][1]["reason"] == "critic_invalid_verdict"
        assert events[-1][0] == "turn_committed"
    finally:
        client.__exit__(None, None, None)

    # Rejets répétés au-delà de max_retries (2) : dernière version retenue + avertissement X-Ray.
    fake = ScriptedLlama([GODMODING, GODMODING, FIXED], [REJECT, REJECT, REJECT])
    client, boot = start(config_env, fake)
    try:
        events = execute(client, parent_node_id=boot["root_node"]["node_id"], user_input="x")
        assert [n for n, _ in events].count("correction_applied") == 2
        assert "tts_release" not in [n for n, _ in events]  # jamais de TTS sur une version rejetée
        assert events[-2][0] == "tts_withheld" and events[-2][1]["reason"] == "critic_rejected"
        committed = events[-1][1]
        assert committed["warnings"] and committed["warnings"][0].startswith("CRITIC_MAX_RETRIES_EXCEEDED")
        assert committed["node"]["assistant_output"] == "Julien : « La clé ? Jamais. »"
    finally:
        client.__exit__(None, None, None)


def _session_payload():
    from backend.models.dag import SessionCreate
    return SessionCreate(title="T", entities=[{"name": "Julien"}])
