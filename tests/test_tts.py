"""MM-02 — Moteur TTS local CPU (Kokoro-82M ONNX) : 0 VRAM, voix par personnage, contrôle du verdict Critic."""

from __future__ import annotations

import io
import os
import time
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.models.dag import NodeCreate
from backend.multimodal.tts_engine import (
    CHARACTER_VOICE_POOL,
    KokoroSynthesizer,
    TtsEngine,
    VoiceMapper,
    clean_for_tts,
)

from .conftest import REPO_ROOT
from .test_memory_store import _gpu_context_pids

KOKORO_MODEL = REPO_ROOT / "models" / "tts" / "kokoro-v1.0.onnx"
KOKORO_VOICES = REPO_ROOT / "models" / "tts" / "voices-v1.0.bin"


@pytest.mark.skipif(not KOKORO_MODEL.is_file(), reason="modèle Kokoro absent (models/tts) — test opt-in")
def test_tts_cpu_inference_zero_vram(tmp_path: Path) -> None:
    synthesizer = KokoroSynthesizer(KOKORO_MODEL, KOKORO_VOICES)
    assert synthesizer.providers == ["CPUExecutionProvider"]  # session créée par nous : aucun provider GPU
    engine = TtsEngine(synthesizer, tmp_path, lang="fr-fr")

    start = time.perf_counter()
    segment = engine.synthesize("« La boutique sent la cire et la poussière… » murmure-t-il.", "ff_siwis")
    elapsed = time.perf_counter() - start
    assert segment is not None and not segment.cached
    assert segment.text == "La boutique sent la cire et la poussière... murmure-t-il."
    with wave.open(str(engine.cache_path(segment.key))) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (24_000, 1, 2)
        frames = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    assert segment.duration_s > 1.0 and np.abs(frames).max() > 1000  # vrai signal vocal, pas du silence
    assert elapsed < 30  # CPU seul : quelques secondes au plus

    again = engine.synthesize("« La boutique sent la cire et la poussière… » murmure-t-il.", "ff_siwis")
    assert again.cached and again.key == segment.key

    gpu_pids = _gpu_context_pids()
    if gpu_pids is not None:
        assert os.getpid() not in gpu_pids, "Kokoro inference opened a GPU context (VRAM used)"


class FakeSynthesizer:
    """Synthétiseur déterministe : 0,1 s de signal par caractère, trace des appels."""

    providers = ["CPUExecutionProvider"]
    sample_rate = 24_000

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def voices(self) -> list[str]:
        return ["ff_siwis", *CHARACTER_VOICE_POOL]

    def render(self, text: str, voice: str, speed: float, lang: str) -> np.ndarray:
        self.calls.append((voice, text))
        return np.full(len(text) * 2400, 0.2, dtype=np.float32)


EVENTS = [
    {"event": "stage_cue", "data": {"char": "Julien", "emotion": "méfiant"}},
    {"event": "text_chunk", "data": {"kind": "narration", "text": "La pluie *bat* les volets."}},
    {"event": "text_chunk", "data": {"kind": "dialogue", "char": "Julien", "emotion": "tendu", "text": "« Entrez… »"}},
    {"event": "text_chunk", "data": {"kind": "dialogue", "char": "Capitaine Valer", "text": "Halte !"}},
    {"event": "text_chunk", "data": {"kind": "dialogue", "char": "mira", "text": "Je suis là."}},
    {"event": "text_chunk", "data": {"kind": "dialogue", "char": "Inconnu", "text": "Qui va là ?"}},
]


def _app_with_fake_tts(config_env: Path) -> tuple[TestClient, FakeSynthesizer]:
    client = TestClient(create_app(env_file=config_env))
    client.__enter__()
    fake = FakeSynthesizer()
    client.app.state.tts = TtsEngine(fake, config_env.parent / "tts_cache", lang="fr-fr")
    return client, fake


def test_tts_voice_mapping_per_character(config_env: Path) -> None:
    client, fake = _app_with_fake_tts(config_env)
    try:
        boot = client.post("/sessions", json={"title": "Voix", "entities": [
            {"name": "Julien"},
            {"name": "Capitaine Valer", "invariants": {"voice": {"id": "bm_george", "speed": 0.9}}},
            {"name": "Mira"},
            {"name": "Voix fantôme", "invariants": {"voice": "voix_inexistante"}},
        ]}).json()
        db = client.app.state.db
        sid, root, state = boot["session"]["id"], boot["root_node"]["node_id"], boot["root_state"]

        def node(xray: dict, output: str = "x") -> str:
            created, _ = db.create_node_with_state(
                NodeCreate(session_id=sid, parent_id=root, user_raw_input="x", assistant_output=output, xray_metadata=xray),
                state["world_state"], state["npc_agendas"])
            return created.node_id

        released = node({"events": EVENTS, "critic": {"final_status": "pass", "tts": "released"}})
        body = client.post(f"/audio/nodes/{released}/synthesize").json()
        voices = [(s["char"], s["voice"], s["voice_source"]) for s in body["segments"]]
        assert voices == [
            (None, "ff_siwis", "narrator"),                    # narration : voix du narrateur
            ("Julien", CHARACTER_VOICE_POOL[0], "auto"),        # attribution automatique stable
            ("Capitaine Valer", "bm_george", "explicit"),       # invariants.voice
            ("mira", CHARACTER_VOICE_POOL[1], "auto"),          # résolution insensible à la casse
            ("Inconnu", "ff_siwis", "narrator"),                # personnage hors distribution : narrateur
        ]
        assert len({v for c, v, _ in voices if c in ("Julien", "Capitaine Valer", "mira")}) == 3  # voix uniques
        assert body["voices"]["voix fantôme"] not in ("voix_inexistante", "ff_siwis")  # voix invalide => auto
        assert [s["text"] for s in body["segments"]][:2] == ["La pluie bat les volets.", "Entrez..."]  # nettoyé
        assert body["segments"][0]["duration_s"] == pytest.approx(len("La pluie bat les volets.") * 0.1)
        # Rendu à la demande : seul le premier segment est synthétisé avant la réponse, les autres à leur GET.
        assert len(fake.calls) == 1 and [s["duration_s"] for s in body["segments"][1:]] == [None] * 4
        assert [s["cached"] for s in body["segments"]] == [False] * 5
        for s in body["segments"]:
            wav = client.get(s["url"])
            assert wav.status_code == 200 and wav.headers["content-type"] == "audio/wav"
            with wave.open(io.BytesIO(wav.content)) as w:
                assert w.getframerate() == 24_000
        assert len(fake.calls) == 5  # chaque segment rendu une seule fois (le 1er venait du cache)
        assert client.get(f"/audio/nodes/{released}/segments/99.wav").status_code == 404

        # Même nœud rejoué : voix identiques, tout vient du cache WAV.
        calls = len(fake.calls)
        again = client.post(f"/audio/nodes/{released}/synthesize").json()
        assert [s["voice"] for s in again["segments"]] == [v for _, v, _ in voices]
        assert all(s["cached"] for s in again["segments"]) and len(fake.calls) == calls

        # Jamais de synthèse sur une version rejetée par le Critic (tts_withheld) ni sur une variante rejetée.
        withheld = node({"events": EVENTS, "critic": {"final_status": "fail", "tts": "withheld"}})
        refused = client.post(f"/audio/nodes/{withheld}/synthesize")
        assert refused.status_code == 409 and refused.json()["detail"]["code"] == "TTS_WITHHELD"
        roll = node({"events": EVENTS, "multi_roll": {"index": 0}, "critic": {"audits": [{"status": "fail"}]}})
        assert client.post(f"/audio/nodes/{roll}/synthesize").status_code == 409
        assert client.get(f"/audio/nodes/{withheld}/segments/0.wav").status_code == 409  # aussi à la demande

        # Nœud édité (sans événements) : segments reconstitués depuis assistant_output.
        edited = node({"edited_from": released}, output="Le vent tombe.\nJulien : « Partez. »")
        segments = client.post(f"/audio/nodes/{edited}/synthesize").json()["segments"]
        assert [(s["kind"], s["char"], s["voice"]) for s in segments] == [
            ("narration", None, "ff_siwis"), ("dialogue", "Julien", CHARACTER_VOICE_POOL[0])]

        assert client.get("/audio/cache/not-a-key.wav").status_code == 400
        assert client.get(f"/audio/cache/{'0' * 32}.wav").status_code == 404
        client.app.state.tts = None  # modèle Kokoro absent
        assert client.post(f"/audio/nodes/{released}/synthesize").json()["detail"]["code"] == "TTS_UNAVAILABLE"
    finally:
        client.__exit__(None, None, None)


def test_tts_text_cleaning() -> None:
    assert clean_for_tts('{"type": "dialogue", "text": "x"} <stage>Julien</stage> **Halte** — vite…') == \
        "Julien Halte, vite..."
    assert clean_for_tts("[ROLE: NARRATOR] « Bonjour » , dit-il .") == "Bonjour, dit-il."
    assert clean_for_tts("```") == ""
    mapper = VoiceMapper([], "ff_siwis")
    assert mapper.for_segment({"kind": "dialogue", "char": None, "text": "x"}).voice == "ff_siwis"
