"""M7 (v1.2.0-bgm) — moteur BGM adaptatif : résolution sémantique CPU, hystérésis, endpoints."""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.memory.memory_store import EMBEDDING_DIM, OnnxEmbedder
from backend.multimodal.bgm_engine import BgmEngine, tension_alignment, tension_tier

from .test_memory_store import REAL_BGE_M3_DIR, _gpu_context_pids

LIBRARY = [
    {"track_id": "pluie", "title": "Boutique sous la pluie", "file": "pluie.ogg", "tension_range": [0.0, 0.45],
     "tags": "melancholic piano, soft rain ambience, nocturnal shop, calm mystery, instrumental loop"},
    {"track_id": "combat", "title": "Fracas des lames", "file": "combat.ogg", "tension_range": [0.7, 1.0],
     "tags": "epic battle drums, brass stabs, intense sword fight, climax, instrumental"},
    {"track_id": "taverne", "title": "Taverne du Port", "file": "taverne.wav", "tension_range": [0.0, 0.5],
     "tags": "lively tavern fiddle, festive crowd, warm hearth, cheerful folk"},
    {"track_id": "egouts", "title": "Égouts", "file": "egouts.mp3", "tension_range": [0.35, 0.8],
     "tags": "dark ambient drones, dripping water, underground tunnels, eerie tension"},
]


class HashEmbedder:
    """Embedder déterministe (sac de mots haché) : tests sans modèle."""

    dim = EMBEDDING_DIM

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        self.calls += 1
        out = np.zeros((len(texts), EMBEDDING_DIM), dtype=np.float32)
        for i, text in enumerate(texts):
            for word in text.lower().replace(",", " ").replace(".", " ").split():
                out[i, int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIM] += 1.0
        return out


def tone(path: Path, seconds: float = 0.5, freq: float = 220.0) -> None:
    """Fichier audio réel (sinusoïde stéréo) ; .mp3 : octets factices (décodage non requis côté backend)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".mp3":
        path.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00" + bytes(512))
        return
    t = np.linspace(0, seconds, int(44100 * seconds), endpoint=False)
    wave = (0.2 * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    sf.write(path, np.stack([wave, wave], axis=1), 44100,
             format="OGG" if path.suffix == ".ogg" else "WAV", subtype="VORBIS" if path.suffix == ".ogg" else "PCM_16")


def library(directory: Path, entries: list[dict]) -> None:
    for entry in entries:
        tone(directory / entry["file"])
    (directory / "index.json").write_text(json.dumps({"tracks": entries}), encoding="utf-8")


# --------------------------------------------------------------------------- #
# DoD
# --------------------------------------------------------------------------- #
@pytest.mark.skipif(not (REAL_BGE_M3_DIR / "model.onnx").is_file(), reason="bge-m3 réel absent (models/bge-m3-onnx)")
def test_bgm_semantic_matching_cpu_zero_vram(tmp_path: Path) -> None:
    embedder = OnnxEmbedder(REAL_BGE_M3_DIR)
    assert embedder.providers == ["CPUExecutionProvider"]
    engine = BgmEngine(tmp_path, embedder)
    library(tmp_path / "bgm" / "global", LIBRARY)
    library(tmp_path / "s1" / "bgm", [{"track_id": "boutique_julien", "title": "Boutique de Julien",
                                      "file": "boutique.ogg", "tension_range": [0.0, 0.5],
                                      "tags": "ticking clock, creaky wooden shop, lantern light, quiet suspicion"}])

    # Requêtes de scène en français, tags en anglais : bge-m3 multilingue sur CPU.
    picks = {
        ("Les égouts sous la ville", 0.5): "egouts",
        ("Taverne du Port, soir de fête", 0.1): "taverne",
        ("Embuscade dans la ruelle, combat à l'épée", 0.9): "combat",
        ("Boutique sous la pluie, nuit", 0.2): "pluie",
    }
    for (scene, tension), expected in picks.items():
        result = engine.resolve_bgm(None, scene, tension)  # bibliothèque globale seule
        assert result is not None and result["track_id"] == expected, (scene, result)
        assert result["scope"] == "global" and result["url"].startswith(f"/assets/bgm/{result['track_id']}")
        assert result["tier"] == tension_tier(tension) and result["loop"] is True

    # Bibliothèque de session fusionnée (prioritaire) : la boutique de Julien remonte pour sa propre scène.
    shop = engine.resolve_bgm("s1", "Boutique de Julien, horloge et lanterne", 0.2)
    assert shop["track_id"] == "boutique_julien" and shop["scope"] == "session"
    assert shop["url"].startswith("/assets/files/s1/bgm/boutique.ogg?v=")

    # Seuil : sans scène, ou sous le seuil de similarité, silence (aucune erreur).
    assert engine.resolve_bgm("s1", "", 0.2) is None
    strict = BgmEngine(tmp_path, embedder, lambda: type("S", (), {"bgm_min_similarity": 0.95})())
    assert strict.resolve_bgm(None, "Bureau du percepteur, comptabilité", 0.2) is None

    # Cache : les pistes ne sont embarquées qu'une fois ; une résolution ne coûte que la requête (CPU).
    started = time.perf_counter()
    for _ in range(5):
        engine.resolve_bgm(None, "Taverne du Port, soir de fête", 0.1)
    per_call_ms = (time.perf_counter() - started) * 200
    assert per_call_ms < 250, per_call_ms

    # Zéro VRAM : aucun contexte GPU ouvert par ce processus (NVML).
    gpu_pids = _gpu_context_pids()
    if gpu_pids is not None:
        assert os.getpid() not in gpu_pids, "BGM matching opened a GPU context (VRAM used)"


def test_bgm_hysteresis_avoids_thrashing(tmp_path: Path) -> None:
    embedder = HashEmbedder()
    engine = BgmEngine(tmp_path, embedder)
    library(tmp_path / "bgm" / "global", [
        {"track_id": "nuit_a", "title": "Nuit A", "file": "a.ogg", "tags": "rainy night shop piano",
         "tension_range": [0.0, 0.4]},
        {"track_id": "nuit_b", "title": "Nuit B", "file": "b.ogg", "tags": "rainy night shop piano strings",
         "tension_range": [0.0, 0.4]},
        {"track_id": "combat", "title": "Combat", "file": "c.ogg", "tags": "battle drums fight",
         "tension_range": [0.7, 1.0]},
    ])
    scene = "rainy night shop piano strings"
    best = engine.resolve_bgm(None, scene, 0.1)
    assert best["track_id"] == "nuit_b" and best["reason"] == "initial"
    a_score = next(s for s in [engine.resolve_bgm(None, "rainy night shop piano", 0.1)] if s)["track_id"]
    assert a_score == "nuit_a"

    # Même scène, même palier, écart < 0,08 : la piste courante est conservée (pas de yoyo entre deux répliques).
    current = {**best, "track_id": "nuit_a", "tier": "calm"}
    kept = engine.resolve_bgm(None, scene, 0.15, previous=current)
    assert kept["track_id"] == "nuit_a" and kept["reason"] == "hysteresis"
    # Micro-variations de tension dans le même palier : toujours la même piste, sur 10 tours.
    for tension in (0.05, 0.12, 0.2, 0.28, 0.33, 0.1, 0.0, 0.31, 0.25, 0.18):
        kept = engine.resolve_bgm(None, scene, tension, previous=kept)
        assert kept["track_id"] == "nuit_a"

    # Changement de scène : la meilleure candidate s'impose.
    switched = engine.resolve_bgm(None, scene, 0.15, previous=current, scene_changed=True)
    assert switched["track_id"] == "nuit_b" and switched["reason"] == "scene_change"
    # Franchissement de palier (calm -> climax) : nouvelle résolution, la musique de combat l'emporte.
    battle = engine.resolve_bgm(None, "rainy night shop battle drums fight", 0.9, previous=current)
    assert battle["track_id"] == "combat" and battle["reason"] == "tension_tier" and battle["tier"] == "climax"
    # Écart supérieur à l'hystérésis : bascule malgré la même scène et le même palier.
    loose = BgmEngine(tmp_path, embedder, lambda: type("S", (), {"bgm_hysteresis": 0.0, "bgm_min_similarity": 0.0})())
    assert loose.resolve_bgm(None, scene, 0.15, previous=current)["track_id"] == "nuit_b"


# --------------------------------------------------------------------------- #
# Tests complémentaires
# --------------------------------------------------------------------------- #
def test_bgm_manifest_validation_cache_and_scoring(tmp_path: Path) -> None:
    embedder = HashEmbedder()
    engine = BgmEngine(tmp_path, embedder)
    global_dir = tmp_path / "bgm" / "global"
    library(global_dir, [{"track_id": "ok", "title": "Ok", "file": "ok.ogg", "tags": "calm"}])
    raw = json.loads((global_dir / "index.json").read_text(encoding="utf-8"))
    raw["tracks"] += [
        {"track_id": "absent", "title": "Absent", "file": "absent.ogg"},  # fichier manquant
        {"track_id": "evil", "title": "Evil", "file": "../../secret.ogg"},  # traversée
        {"track_id": "txt", "title": "Txt", "file": "notes.txt"},  # format non audio
        {"track_id": "Bad Id", "title": "x", "file": "ok.ogg"},
        {"track_id": "ok", "title": "Doublon", "file": "ok.ogg"},
        {"track_id": "range", "title": "Range", "file": "ok.ogg", "tension_range": [0.8, 0.2]},
    ]
    (global_dir / "index.json").write_text(json.dumps(raw), encoding="utf-8")
    assert [t.meta.track_id for t in engine.catalog(None)] == ["ok"]

    engine.resolve_bgm(None, "calm", 0.1)
    calls = embedder.calls
    engine.resolve_bgm(None, "calm", 0.1)
    assert embedder.calls == calls + 1  # seule la requête est embarquée (pistes en cache)
    library(global_dir, [{"track_id": "ok", "title": "Ok", "file": "ok.ogg", "tags": "calm"},
                         {"track_id": "deux", "title": "Deux", "file": "deux.wav", "tags": "storm"}])
    os.utime(global_dir / "index.json", ns=(time.time_ns(), time.time_ns() + 10**9))
    assert {t.meta.track_id for t in engine.catalog(None)} == {"ok", "deux"}  # manifeste modifié : rechargé

    (global_dir / "index.json").write_text("{ broken", encoding="utf-8")
    os.utime(global_dir / "index.json", ns=(time.time_ns(), time.time_ns() + 2 * 10**9))
    assert engine.catalog(None) == [] and engine.resolve_bgm(None, "calm", 0.1) is None
    assert BgmEngine(tmp_path / "vide", None).resolve_bgm(None, "calm", 0.1) is None  # sans bge-m3 : silence

    assert tension_tier(0.0) == "calm" and tension_tier(0.35) == "tense" and tension_tier(0.7) == "climax"
    assert tension_alignment(0.2, (0.0, 0.45)) == 1.0
    assert tension_alignment(0.95, (0.0, 0.45)) == pytest.approx(0.0)
    assert tension_alignment(0.7, (0.0, 0.45)) == pytest.approx(0.5)


def test_bgm_endpoints_catalog_active_and_traversal(config_env: Path) -> None:
    assets = config_env.parent / "assets"
    library(assets / "bgm" / "global", LIBRARY[:2])
    with TestClient(create_app(env_file=config_env)) as client:
        client.app.state.bgm.embedder = HashEmbedder()
        boot = client.post("/sessions", json={"title": "BGM", "entities": [{"name": "Julien"}]}).json()
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        library(assets / sid / "bgm", [{"track_id": "theme_julien", "title": "Thème de Julien", "file": "j.ogg",
                                        "tags": "ticking clock shop"}])
        body = client.get(f"/sessions/{sid}/bgm", params={"node_id": root}).json()
        assert body["enabled"] is True and body["matching"] is True
        assert [t["track_id"] for t in body["tracks"]] == ["theme_julien", "pluie", "combat"]
        assert body["tracks"][0]["scope"] == "session" and body["active"] is None  # racine : pas de scène

        global_file = client.get(body["tracks"][1]["url"])
        assert global_file.status_code == 200 and global_file.headers["content-type"] == "audio/ogg"
        assert global_file.content[:4] == b"OggS"
        assert client.get(body["tracks"][0]["url"]).content[:4] == b"OggS"  # piste de session via /assets/files
        for bad in ("../../.env", "..%2F..%2F.env", "inexistant.ogg", "index.json"):
            assert client.get(f"/assets/bgm/{bad}").status_code == 404
        assert client.get("/sessions/inconnue/bgm").status_code == 404


# --------------------------------------------------------------------------- #
# BGM-02 — Sidecar, SSE `bgm_cue`, Quick-Load, interrupteur
# --------------------------------------------------------------------------- #
SCENES = {"pluie": "rainy night shop piano", "combat": "battle drums fight"}


class SceneLlama:
    """llama-server simulé : le World Updater change de scène selon l'action du joueur (Bloc 7)."""

    def __init__(self) -> None:
        self.updater_prompts: list[str] = []

    def __call__(self, request):
        import httpx

        body = json.loads(request.content)
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"tokens": [0] * len(body["content"].split())})
        prompt = body["prompt"]
        if "[ROLE: WORLD_UPDATER]" in prompt:
            self.updater_prompts.append(prompt)
            block7 = prompt.rsplit("[BLOC 7", 1)[-1]
            key = next((k for k in SCENES if k in block7), None)
            update = {"state_merge_patch": ({f"choc_{i}": {"v": i} for i in range(6)} if key == "combat" else {}),
                      "agenda_deltas": [], "scene_changed": key is not None,
                      "new_scene_cue": SCENES.get(key), "episodic_summary": None, "importance": 0.1}
            return httpx.Response(200, json={"content": json.dumps(update), "stopped_eos": True})
        if "[ROLE: PACING]" in prompt:
            reply = {"stagnation": False, "npc_initiative": False, "directive": None}
            return httpx.Response(200, json={"content": json.dumps(reply), "stopped_eos": True})
        if "[ROLE: CRITIC]" in prompt:
            reply = {"pass": True, "violations": [], "fix_directive": None}
            return httpx.Response(200, json={"content": json.dumps(reply), "stopped_eos": True})
        line = json.dumps({"type": "narration", "text": "La scène se poursuit."}) + "\n"
        frames = [{"content": line, "stop": False}, {"content": "", "stop": True, "stopped_eos": True}]
        return httpx.Response(200, content="".join(f"data: {json.dumps(f)}\n\n" for f in frames).encode(),
                              headers={"content-type": "text/event-stream"})


def bgm_client(config_env: Path):
    import shutil

    import httpx

    from .conftest import REPO_ROOT

    shutil.copytree(REPO_ROOT / "grammars", config_env.parent / "grammars", dirs_exist_ok=True)
    library(config_env.parent / "assets" / "bgm" / "global", [
        {"track_id": "nuit", "title": "Nuit pluvieuse", "file": "nuit.ogg", "tags": "rainy night shop piano",
         "tension_range": [0.0, 0.45]},
        {"track_id": "combat", "title": "Combat", "file": "combat.ogg", "tags": "battle drums fight",
         "tension_range": [0.7, 1.0]},
    ])
    fake = SceneLlama()
    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(fake)))
    client.__enter__()
    client.app.state.llama_fake = fake
    client.app.state.bgm.embedder = HashEmbedder()
    boot = client.post("/sessions", json={"title": "BGM", "entities": [{"name": "Julien"}]}).json()
    return client, boot


def turn(client: TestClient, parent: str, text: str) -> tuple[list[str], dict[str, dict], str]:
    response = client.post("/turns/execute", json={"parent_node_id": parent, "user_input": text})
    assert response.status_code == 200, response.text
    names, payloads = [], {}
    for frame in response.text.strip().split("\n\n"):
        name = next(line[7:] for line in frame.splitlines() if line.startswith("event: "))
        names.append(name)
        payloads[name] = json.loads(frame.split("data: ", 1)[1])
    return names, payloads, payloads["turn_committed"]["node"]["node_id"]


def test_sidecar_emits_bgm_cue_on_scene_change(config_env: Path) -> None:
    from backend.models.dag import NodeCreate

    client, boot = bgm_client(config_env)
    try:
        root, sid = boot["root_node"]["node_id"], boot["session"]["id"]
        # Tour 1 : nouvelle scène -> le Sidecar résout la piste ; `bgm_cue` suit `turn_committed`.
        names, events, t1 = turn(client, root, "pluie")
        # M9 : `choices` (mode « Flemme ») peut clore le flux après la musique.
        assert [n for n in names if n != "choices"][-2:] == ["turn_committed", "bgm_cue"]
        cue = events["bgm_cue"]
        assert cue["track_id"] == "nuit" and cue["loop"] is True and cue["fade_ms"] == 2500
        assert cue["url"].startswith("/assets/bgm/nuit.ogg") and cue["reason"] == "initial" and cue["node_id"] == t1
        view = client.get(f"/nodes/{t1}").json()
        assert view["state"]["sidecar_metadata"]["bgm"]["track_id"] == "nuit"  # persisté avec l'état
        assert view["bgm"]["track_id"] == "nuit"

        # Tour 2 : même scène -> même piste, aucun `bgm_cue` (pas de relance musicale entre deux répliques).
        names, _, t2 = turn(client, t1, "calme")
        assert "bgm_cue" not in names
        assert client.get(f"/nodes/{t2}").json()["bgm"]["track_id"] == "nuit"

        # Tour 3 : changement de scène et montée en tension -> nouvelle piste.
        names, events, t3 = turn(client, t2, "combat")
        assert events["bgm_cue"]["track_id"] == "combat" and events["bgm_cue"]["reason"] == "scene_change"
        assert events["bgm_cue"]["tension_score"] >= 0.7
        metrics = client.get(f"/nodes/{t3}").json()["state"]["sidecar_metadata"]["pacing"]["metrics"]
        assert metrics["tension_score"] >= 0.7

        # Le World Updater connaît le décor courant : à établir au 1er tour, rappelé ensuite (essai réel M7).
        prompts = client.app.state.llama_fake.updater_prompts
        assert "Aucun décor n'est encore établi" in prompts[0]
        assert "Décor courant : « rainy night shop piano »" in prompts[1]

        # Quick-Load : revenir sur T1 (ou sur un fork depuis T1) rend la musique de ce nœud.
        assert client.get(f"/nodes/{t1}").json()["bgm"]["track_id"] == "nuit"
        anchor = client.post(f"/nodes/{t1}/fork", json={"branch_label": "Variante"}).json()["node"]["node_id"]
        assert client.get(f"/nodes/{anchor}").json()["bgm"]["track_id"] == "nuit"
        assert client.get(f"/sessions/{sid}/bgm", params={"node_id": t3}).json()["active"]["track_id"] == "combat"

        # Nœud sans résolution persistée (créé hors module) : résolution à la volée depuis la scène.
        db = client.app.state.db
        legacy, _ = db.create_node_with_state(
            NodeCreate(session_id=sid, parent_id=t3, user_raw_input="x", assistant_output="y"),
            {"entities": {}}, {}, {"scene": {"cue": "rainy night shop piano", "node_id": t1}})
        assert client.get(f"/nodes/{legacy.node_id}").json()["bgm"]["track_id"] == "nuit"
    finally:
        client.__exit__(None, None, None)


def test_bgm_respects_module_toggle_and_pure_mode(config_env: Path) -> None:
    client, boot = bgm_client(config_env)
    try:
        root, sid = boot["root_node"]["node_id"], boot["session"]["id"]
        panel = {m["module_id"]: m for m in client.get("/config/modules").json()["modules"]}
        assert panel["module_f_bgm"]["optional"] is True and panel["module_f_bgm"]["label"] == "F — BGM"

        # Module coupé à chaud : ni résolution, ni `bgm_cue` ; le flux se ferme sur `turn_committed`.
        client.patch("/config/modules", json={"modules": {"module_f_bgm": {"enabled": False}}})
        names, _, t1 = turn(client, root, "pluie")
        assert [n for n in names if n != "choices"][-1] == "turn_committed" and "bgm_cue" not in names
        assert "bgm" not in client.get(f"/nodes/{t1}").json()["state"]["sidecar_metadata"]
        assert client.get(f"/nodes/{t1}").json()["bgm"] is None
        body = client.get(f"/sessions/{sid}/bgm", params={"node_id": t1}).json()
        assert body["enabled"] is False and body["active"] is None

        # Mode pur (tous les optionnels coupés, BGM compris) : tour direct, aucune musique.
        optional = [m for m, info in panel.items() if info["optional"]]
        assert "module_f_bgm" in optional
        pure = client.patch("/config/modules", json={"modules": {m: {"enabled": False} for m in optional}}).json()
        assert pure["pure_mode"] is True
        names, _, t2 = turn(client, t1, "combat")
        assert [n for n in names if n != "choices"][-1] == "turn_committed" and "bgm_cue" not in names
        assert client.get(f"/nodes/{t2}").json()["bgm"] is None

        # Réactivation à chaud : la musique reprend au changement de scène suivant.
        client.patch("/config/modules", json={"reset": True})
        names, events, t3 = turn(client, t2, "pluie")
        assert events["bgm_cue"]["track_id"] == "nuit"
        assert client.get(f"/nodes/{t3}").json()["bgm"]["track_id"] == "nuit"
        # Quick-Load vers un nœud joué module coupé : résolution à la volée, maintenant que le module est actif.
        assert client.get(f"/nodes/{t1}").json()["bgm"]["track_id"] == "nuit"
    finally:
        client.__exit__(None, None, None)
