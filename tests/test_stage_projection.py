"""Régression MM-03 révélée par Playwright : la lignée allégée doit conserver les indications scéniques.

Le Stage reconstruit la distribution des personnages à partir des `stage_cue` de toute la lignée
(`GET /nodes/{id}/lineage`). La projection allégée vidait tout `xray_metadata` : hors tour en cours, la scène était
toujours vide dans le vrai navigateur (les tests Vitest fournissaient des lignées complètes).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.main import create_app

from .conftest import REPO_ROOT, drain_sidecar, sidecar_reply

LINES = [
    {"type": "stage", "char": "Julien", "action": "enter", "emotion": "méfiant", "pos": "left"},
    {"type": "dialogue", "char": "Julien", "emotion": "méfiant", "text": "Encore vous ?"},
    {"type": "narration", "text": "La pluie redouble."},
]


def fake(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    if request.url.path == "/tokenize":
        return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
    reply = sidecar_reply(body)
    if reply is not None:
        return reply
    if body.get("stream"):
        content = "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in LINES)
        frames = [{"content": content, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
        return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                              headers={"content-type": "text/event-stream"})
    return httpx.Response(200, json={"content": json.dumps({"pass": True, "violations": [], "fix_directive": None}),
                                     "stopped_eos": True})


def test_lineage_projection_keeps_stage_cues_only(config_env: Path) -> None:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    with TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake))) as client:
        root = client.post("/sessions", json={"title": "Projection", "entities": [{"name": "Julien"}]}).json()
        response = client.post("/turns/execute", json={"parent_node_id": root["root_node"]["node_id"],
                                                       "user_input": "J'entre."})
        frame = next(f for f in response.text.split("\n\n") if "event: turn_committed" in f)
        node_id = json.loads(frame.split("data: ", 1)[1])["node"]["node_id"]
        drain_sidecar(client)

        lineage = client.get(f"/nodes/{node_id}/lineage").json()
        assert [n["node_id"] for n in lineage] == [root["root_node"]["node_id"], node_id]
        assert lineage[0]["xray_metadata"] == {}  # racine : aucune indication scénique
        assert lineage[1]["xray_metadata"] == {"events": [{"event": "stage_cue", "data": {
            "char": "Julien", "emotion": "méfiant", "pos": "left", "action": "enter"}}]}
        # Projection allégée : ni prompt, ni audit, ni texte ; le détail complet reste sur GET /nodes/{id}.
        full = client.get(f"/nodes/{node_id}").json()["node"]["xray_metadata"]
        assert {"prompt", "narrator", "critic"} <= set(full)
        children = client.get(f"/nodes/{root['root_node']['node_id']}/children").json()
        assert children[0]["xray_metadata"] == {}
