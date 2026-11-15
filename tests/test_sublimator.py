"""MOD-B1 — Sublimateur de Prompt (intention préservée, double persistance, contournement si désactivé)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.modules.sublimator import clean_prose, intent_coverage

from .conftest import REPO_ROOT, drain_sidecar, sidecar_reply

RAW = "Je lui demande la clé en menaçant de brûler son magasin"
PROSE = ("Voici la version sublimée : « Penché sur le comptoir, je lui demande la clé d'une voix sourde, "
         "menaçant de brûler son magasin s'il refuse. »")
CLEAN = ("Penché sur le comptoir, je lui demande la clé d'une voix sourde, menaçant de brûler son magasin "
         "s'il refuse.")


class SublimatorLlama:
    def __init__(self, prose: str = PROSE):
        self.prose = prose
        self.sublimator: list[dict] = []
        self.narrator: list[str] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if (reply := sidecar_reply(body)) is not None:
            return reply
        prompt = body["prompt"]
        if "[ROLE: SUBLIMATOR]" in prompt:
            self.sublimator.append(body)
            return httpx.Response(200, json={"content": self.prose, "tokens_predicted": 40, "stopped_eos": True})
        if body.get("stream"):
            self.narrator.append(prompt)
            line = json.dumps({"type": "dialogue", "char": "Julien", "text": "Vous n'oseriez pas."}) + "\n"
            frames = [{"content": line, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
            return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                                  headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"content": json.dumps({"pass": True, "violations": [], "fix_directive": None}),
                                         "stopped_eos": True})


def start(config_env: Path, fake: SublimatorLlama) -> tuple[TestClient, dict]:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    boot = client.post("/sessions", json={"title": "Sublime", "entities": [{"name": "Julien"}]}).json()
    return client, boot


def committed_node(response: httpx.Response) -> dict:
    frame = next(f for f in response.text.split("\n\n") if "event: turn_committed" in f)
    return json.loads(frame.split("data: ", 1)[1])["node"]


def test_sublimator_preserves_user_intent_and_stores_both_texts(config_env: Path) -> None:
    fake = SublimatorLlama()
    client, boot = start(config_env, fake)
    root = boot["root_node"]["node_id"]
    try:
        # 1) Prévisualisation : prose nettoyée, intention préservée (tous les termes porteurs retrouvés).
        preview = client.post("/modules/sublimate", json={"parent_node_id": root, "user_input": RAW}).json()
        assert preview["enabled"] is True and preview["raw_input"] == RAW
        assert preview["sublimated_text"] == CLEAN
        assert preview["intent_coverage"] == 1.0 and preview["intent_warning"] is False
        assert preview["metrics"]["provider_profile"] == "local_llama_server_slot_0"
        (call,) = fake.sublimator
        assert call["id_slot"] == 0 and "grammar" not in call
        block7 = call["prompt"].split("### [BLOC 7")[1]
        assert f"Joueur : {RAW}" in block7 and call["prompt"].count(RAW) == 1  # saisie brute au Bloc 7 uniquement

        # 2) Tour envoyé avec les deux textes : le Narrateur reçoit la prose, les deux sont persistés.
        response = client.post("/turns/execute", json={"parent_node_id": root, "user_input": RAW,
                                                       "user_sublimated_text": CLEAN})
        node = committed_node(response)
        assert node["user_raw_input"] == RAW and node["user_sublimated_text"] == CLEAN
        narrator = fake.narrator[0]
        assert f"Joueur : {CLEAN}" in narrator.split("### [BLOC 7")[1] and RAW not in narrator
        # Même préfixe que la sublimation (Prefix Cache réchauffé sur le Slot 0).
        cut = narrator.index("### [BLOC 5")
        assert call["prompt"][:cut] == narrator[:cut]
        drain_sidecar(client)
        # L'historique des tours suivants retient la version sublimée.
        client.post("/turns/execute", json={"parent_node_id": node["node_id"], "user_input": "Je recule."})
        assert f"Joueur : {CLEAN}" in fake.narrator[1].split("### [BLOC 4")[1].split("### [BLOC 5")[0]
        drain_sidecar(client)

        # 3) Dérive d'intention : avertissement (non bloquant) et termes manquants listés.
        fake.prose = "Je contemple la pluie sur les toits de la ville."
        drift = client.post("/modules/sublimate", json={"parent_node_id": root, "user_input": RAW}).json()
        assert drift["intent_warning"] is True and drift["intent_coverage"] == 0.0
        assert drift["missing_terms"] == ["deman", "menac", "brule", "magas"]
    finally:
        client.__exit__(None, None, None)

    # 4) Module B désactivé : contournement direct, user_sublimated_text reste nul.
    matrix_path = config_env.parent / "routing_matrix.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    del matrix["modules"]["module_b_sublimator"]
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    fake = SublimatorLlama()
    client, boot = start(config_env, fake)
    try:
        root = boot["root_node"]["node_id"]
        bypass = client.post("/modules/sublimate", json={"parent_node_id": root, "user_input": RAW}).json()
        assert bypass["enabled"] is False and bypass["sublimated_text"] is None and fake.sublimator == []
        node = committed_node(client.post("/turns/execute", json={
            "parent_node_id": root, "user_input": RAW, "user_sublimated_text": CLEAN}))
        assert node["user_raw_input"] == RAW and node["user_sublimated_text"] is None
        assert f"Joueur : {RAW}" in fake.narrator[0].split("### [BLOC 7")[1]
        drain_sidecar(client)
    finally:
        client.__exit__(None, None, None)


def test_sublimator_helpers() -> None:
    assert clean_prose('```text\n"Je frappe à la porte."\n```') == "Je frappe à la porte."
    assert intent_coverage("Je menace Julien", "Menaçante, ma voix glace Julien.") == (1.0, [])
    assert intent_coverage("ok", "Peu importe.") == (1.0, [])  # aucun terme porteur : rien à vérifier
