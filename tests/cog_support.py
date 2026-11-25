"""Support partagé des tests M8 (COG-01 → COG-03) : embedder contrôlé et llama-server scripté."""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import unicodedata
from collections.abc import Sequence
from pathlib import Path

import httpx
import numpy as np
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.memory.memory_store import EMBEDDING_DIM, MemoryStore

from .conftest import NO_STAGNATION, REPO_ROOT

PASS = {"pass": True, "violations": [], "fix_directive": None}
EMPTY_UPDATE = {"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": False, "new_scene_cue": None,
                "episodic_summary": None, "importance": 0.1}


def _word_vector(word: str) -> np.ndarray:
    seed = int.from_bytes(hashlib.md5(word.encode("utf-8")).digest()[:8], "little")
    return np.random.default_rng(seed).standard_normal(EMBEDDING_DIM).astype(np.float32)


def _unit(vector: np.ndarray) -> np.ndarray:
    return (vector / max(float(np.linalg.norm(vector)), 1e-12)).astype(np.float32)


def axis(index: int) -> np.ndarray:
    vector = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    vector[index] = 1.0
    return vector


def at_cosine(cos: float, base: int = 0, other: int = 1) -> np.ndarray:
    """Vecteur unitaire dont le cosinus avec `axis(base)` vaut exactement `cos`."""
    return _unit(cos * axis(base) + math.sqrt(max(0.0, 1.0 - cos * cos)) * axis(other))


class ControlledEmbedder:
    """Embedder déterministe (CPU) : vecteur imposé pour un texte exact, sinon moyenne de vecteurs de mots.

    Deux textes sans mot commun ont un cosinus voisin de 0 ; les mots partagés rapprochent les textes.
    """

    dim = EMBEDDING_DIM

    def __init__(self) -> None:
        self.fixed: dict[str, np.ndarray] = {}
        self.calls: list[list[str]] = []

    def set(self, text: str, vector: np.ndarray) -> None:
        self.fixed[text] = _unit(np.asarray(vector, dtype=np.float32))

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        self.calls.append(list(texts))
        return np.stack([self._vector(t) for t in texts])

    def _vector(self, text: str) -> np.ndarray:
        if text in self.fixed:
            return self.fixed[text]
        folded = unicodedata.normalize("NFKD", text.lower())
        words = re.findall(r"[a-z]{3,}", "".join(c for c in folded if not unicodedata.combining(c)))
        if not words:
            return _unit(_word_vector("<vide>"))
        return _unit(np.sum([_word_vector(w) for w in words], axis=0))


def store(tmp_path: Path, embedder: ControlledEmbedder | None = None) -> MemoryStore:
    return MemoryStore(tmp_path / "lancedb", embedder or ControlledEmbedder())


# --------------------------------------------------------------------------- #
# llama-server scripté
# --------------------------------------------------------------------------- #
def narration(text: str) -> dict:
    return {"type": "narration", "text": text}


def dialogue(char: str, text: str, emotion: str = "neutre") -> dict:
    return {"type": "dialogue", "char": char, "emotion": emotion, "text": text}


def stage(char: str, action: str = "enter", emotion: str = "neutre") -> dict:
    return {"type": "stage", "char": char, "action": action, "emotion": emotion}


class CogLlama:
    """Narrateur (stream JSONL) scripté tour par tour, Critic `pass`, World Updater rejouant une file de réponses."""

    def __init__(self) -> None:
        self.turns: list[list[dict]] = []      # lignes JSONL du Narrateur, une liste par tour
        self.updates: list[dict] = []          # réponses du World Updater, une par tour
        self.narrator_prompts: list[str] = []
        self.updater_prompts: list[str] = []
        self.forges: list[dict | str] = []      # réponses de l'Architecte du forgeur (EXT-02), une par appel
        self.forge_prompts: list[dict] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        if request.url.host != "llama.test":
            return httpx.Response(503, text="cloud disabled in tests")
        prompt = body["prompt"]
        if "[ROLE: FORGE_ARCHITECT]" in prompt:
            self.forge_prompts.append(body)
            reply = self.forges.pop(0) if self.forges else "{}"
            content = reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False)
            return httpx.Response(200, json={"content": content, "tokens_predicted": 300, "stopped_eos": True})
        if "[ROLE: WORLD_UPDATER]" in prompt:
            self.updater_prompts.append(prompt)
            update = self.updates.pop(0) if self.updates else EMPTY_UPDATE
            return httpx.Response(200, json={"content": json.dumps(update), "tokens_predicted": 60,
                                             "stopped_eos": True})
        if "[ROLE: PACING]" in prompt:
            return httpx.Response(200, json={"content": json.dumps(NO_STAGNATION), "stopped_eos": True})
        if body.get("stream"):
            self.narrator_prompts.append(prompt)
            lines = self.turns.pop(0) if self.turns else [narration("La scène se poursuit.")]
            frames = [{"content": "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines),
                       "stop": False},
                      {"content": "", "stop": True, "tokens_predicted": 20, "stopped_eos": True}]
            return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                                  headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"content": json.dumps(PASS), "stopped_eos": True})


ENTITIES = [
    {"name": "Julien", "initial_state": {"location": "Boutique"}},
    {"name": "Mara", "initial_state": {"location": "Rue"}},
]


def start_app(config_env: Path, fake: CogLlama, memory: MemoryStore | None = None,
              extra_env: str = "") -> tuple[TestClient, dict]:
    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    if extra_env:
        config_env.write_text(config_env.read_text(encoding="utf-8") + extra_env, encoding="utf-8")
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    if memory is not None:  # bge-m3 remplacé par l'embedder contrôlé (CPU)
        client.app.state.memory = memory
        client.app.state.sidecar._memory = memory
        client.app.state.prompt_builder._memory = memory
    boot = client.post("/sessions", json={"title": "Cognition", "entities": ENTITIES}).json()
    return client, boot


def play(client: TestClient, parent: str, text: str) -> dict:
    response = client.post("/turns/execute", json={"parent_node_id": parent, "user_input": text})
    assert response.status_code == 200, response.text
    for frame in response.text.strip().split("\n\n"):
        if "event: turn_committed" in frame:
            return json.loads(frame.split("data: ", 1)[1])["node"]
    raise AssertionError(f"no turn_committed in {response.text[:500]}")
