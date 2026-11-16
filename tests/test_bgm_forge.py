"""M7 (v1.2.0-bgm) — BGM-04 : forge musicale ComfyUI (ACE-Step) dans Pause & Forge, repli et export de campagne."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf

from .test_bgm import HashEmbedder
from .test_pause_and_forge import FakeComfy, forge_app, wait_job

ACE = "ace_step_v1_3.5b.safetensors"
BGM_REQUEST = {"cue": "Boutique de Julien, nuit", "prompt_tags": "melancholic piano, soft rain, nocturnal shop",
               "duration_s": 6, "tension_range": [0.0, 0.45]}


def flac_tone(seconds: float = 6.0, rate: int = 44100) -> bytes:
    t = np.linspace(0, seconds, int(rate * seconds), endpoint=False)
    wave = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    out = io.BytesIO()
    sf.write(out, np.stack([wave, wave], axis=1), rate, format="FLAC")
    return out.getvalue()


class AudioComfy(FakeComfy):
    """ComfyUI simulé avec checkpoints listés par /object_info et sortie audio (SaveAudio -> FLAC)."""

    def __init__(self, audio_models: list[str]) -> None:
        super().__init__()
        self.models = ["animagine-xl-3.1.safetensors", *audio_models]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/object_info/CheckpointLoaderSimple":
            return httpx.Response(200, json={"CheckpointLoaderSimple": {"input": {"required": {
                "ckpt_name": [self.models, {"tooltip": "checkpoint"}]}}}})
        if path.startswith("/history/"):
            pid = path.rsplit("/", 1)[1]
            graph = self.graphs[int(pid[1:]) - 1]
            if graph.get("decode", {}).get("class_type") == "VAEDecodeAudio":
                return httpx.Response(200, json={pid: {"status": {"status_str": "success", "completed": True},
                                                       "outputs": {"save": {"audio": [{
                                                           "filename": f"{pid}.flac", "subfolder": "audio",
                                                           "type": "output"}]}}}})
        if path == "/view" and request.url.params["filename"].endswith(".flac"):
            return httpx.Response(200, content=flac_tone())
        return super().__call__(request)


def test_forge_bgm_workflow_and_fallback_when_no_audio_model(config_env: Path) -> None:
    comfy = AudioComfy(audio_models=[])
    client, lifecycle, boot = forge_app(config_env, comfy)
    try:
        sid = boot["session"]["id"]
        # 1. Aucun modèle audio : musique seule refusée AVANT d'arrêter le LLM.
        refused = client.post("/system/pause-and-forge", json={"session_id": sid, "bgm": BGM_REQUEST})
        assert refused.status_code == 422 and refused.json()["detail"]["code"] == "AUDIO_MODEL_UNAVAILABLE"
        assert lifecycle.calls == [] and comfy.graphs == []
        assert client.get("/system/forge-status").json()["audio_checkpoint"] is None

        # 2. Forge combinée sans modèle audio : le décor est forgé, l'étape musicale est ignorée avec sa raison.
        combined = client.post("/system/pause-and-forge", json={
            "session_id": sid, "decors": [{"cue": "Ruelle", "prompt": "narrow alley"}], "bgm": BGM_REQUEST})
        assert combined.status_code == 202, combined.text
        job = wait_job(client, combined.json()["job_id"])
        assert job["status"] == "succeeded"
        steps = {s["name"]: s for s in job["steps"]}
        assert steps["decor:Ruelle"]["status"] == "done"
        assert steps["bgm:Boutique de Julien, nuit"]["status"] == "skipped"
        assert steps["bgm:Boutique de Julien, nuit"]["detail"]["reason"] == "NO_AUDIO_MODEL"
        assert job["results"]["bgm"] == {}

        # 3. ACE-Step installé : détecté via /object_info, graphe audio, boucle OGG indexée immédiatement.
        comfy.models.append(ACE)
        lifecycle.calls.clear()
        assert client.get("/system/forge-status").json()["audio_checkpoint"] == ACE
        accepted = client.post("/system/pause-and-forge", json={"session_id": sid, "bgm": BGM_REQUEST})
        assert accepted.status_code == 202, accepted.text
        job = wait_job(client, accepted.json()["job_id"])
        assert job["status"] == "succeeded", job
        assert [s["name"] for s in job["steps"]] == ["stop_llm", "wait_vram", "bgm:Boutique de Julien, nuit",
                                                     "comfy_free", "relaunch_llm"]
        assert lifecycle.calls == ["stop", "vram", "start"]  # LLM arrêté puis relancé, /free entre les deux

        graph = comfy.graphs[-1]
        assert graph["ckpt"]["inputs"]["ckpt_name"] == ACE
        assert {n["class_type"] for n in graph.values()} >= {
            "TextEncodeAceStepAudio", "ConditioningZeroOut", "EmptyAceStepLatentAudio", "ModelSamplingSD3",
            "KSampler", "VAEDecodeAudio", "SaveAudio"}
        assert graph["text"]["inputs"]["lyrics"] == "[inst]"
        assert graph["text"]["inputs"]["tags"].startswith("melancholic piano, soft rain, nocturnal shop")
        assert "instrumental" in graph["text"]["inputs"]["tags"]
        assert graph["latent"]["inputs"]["seconds"] == 6

        result = job["results"]["bgm"]
        assert result["track_id"].startswith("bgm_boutique_de_julien") and result["file"].endswith(".ogg")
        ogg = config_env.parent / "assets" / sid / "bgm" / result["file"]
        assert ogg.read_bytes()[:4] == b"OggS"
        samples, rate = sf.read(ogg)
        assert rate == 44100 and abs(len(samples) / rate - 5.0) < 0.05  # 6 s - 1 s fondu queue -> tête
        assert result["duration_s"] == 5.0 and result["source"] == "comfyui_ace_step"

        # Index de session à jour et piste immédiatement disponible pour le moteur BGM.
        index = json.loads((ogg.parent / "index.json").read_text(encoding="utf-8"))["tracks"]
        assert [t["track_id"] for t in index] == [result["track_id"]] and index[0]["tension_range"] == [0.0, 0.45]
        catalog = client.get(f"/sessions/{sid}/bgm").json()["tracks"]
        assert catalog[0]["track_id"] == result["track_id"] and catalog[0]["scope"] == "session"
        served = client.get(catalog[0]["url"])
        assert served.status_code == 200 and served.headers["content-type"] == "audio/ogg"
        client.app.state.bgm.embedder = HashEmbedder()
        picked = client.app.state.bgm.resolve_bgm(sid, "Boutique de Julien, nuit, soft rain piano", 0.2)
        assert picked["track_id"] == result["track_id"]

        # 4. Interrupteurs : musique refusée si F-BGM coupé ; F-Visuals coupé ne bloque pas une forge musicale.
        client.patch("/config/modules", json={"modules": {"module_f_bgm": {"enabled": False}}})
        off = client.post("/system/pause-and-forge", json={"session_id": sid, "bgm": BGM_REQUEST})
        assert off.status_code == 503 and off.json()["detail"]["code"] == "BGM_DISABLED"
        client.patch("/config/modules", json={"reset": True, "modules": {"module_f_visuals": {"enabled": False}}})
        only_music = client.post("/system/pause-and-forge", json={"session_id": sid, "bgm": BGM_REQUEST})
        assert only_music.status_code == 202
        wait_job(client, only_music.json()["job_id"])
        assert client.post("/system/pause-and-forge", json={"session_id": sid}).status_code == 422  # cible vide
    finally:
        client.__exit__(None, None, None)


def test_campaign_export_reimport_includes_bgm_assets(config_env: Path) -> None:
    comfy = AudioComfy(audio_models=[ACE])
    client, _, boot = forge_app(config_env, comfy)
    try:
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        job = wait_job(client, client.post("/system/pause-and-forge",
                                           json={"session_id": sid, "bgm": BGM_REQUEST}).json()["job_id"])
        track = job["results"]["bgm"]
        original = (config_env.parent / "assets" / sid / "bgm" / track["file"]).read_bytes()

        archive = client.get(f"/sessions/{sid}/export")
        assert archive.status_code == 200
        with zipfile.ZipFile(io.BytesIO(archive.content)) as zf:
            manifest = json.loads(zf.read("manifest.json"))
            assert zf.read(f"assets/bgm/{track['file']}") == original
            assert f"assets/bgm/{track['file']}" in manifest["files"] and "assets/bgm/index.json" in manifest["files"]
            assert len(manifest["files"][f"assets/bgm/{track['file']}"]["sha256"]) == 64

        imported = client.post("/sessions/import", content=archive.content,
                               headers={"content-type": "application/zip"}).json()
        new_sid = imported["session"]["id"]
        assert new_sid != sid and imported["counts"]["assets"] >= 2
        catalog = client.get(f"/sessions/{new_sid}/bgm").json()["tracks"]
        assert [t["track_id"] for t in catalog if t["scope"] == "session"] == [track["track_id"]]
        assert catalog[0]["url"].startswith(f"/assets/files/{new_sid}/bgm/{track['file']}")
        assert client.get(catalog[0]["url"]).content == original
        # Les deux sessions restent indépendantes (pistes et index séparés).
        assert client.get(f"/sessions/{sid}/bgm").json()["tracks"][0]["url"].startswith(f"/assets/files/{sid}/")
        assert root not in imported["id_map"].values() and imported["id_map"][root] != root
    finally:
        client.__exit__(None, None, None)
