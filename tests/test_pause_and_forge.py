"""MM-04 — ProcessLifecycleManager (arrêt propre / relance de llama-server) et « Pause & Forge » (ComfyUI)."""

from __future__ import annotations

import asyncio
import io
import json
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import httpx
import psutil
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.config import Settings
from backend.main import create_app
from backend.models.dag import NodeCreate
from backend.multimodal import comfy_bridge
from backend.multimodal.comfy_bridge import (
    GB,
    ProcessLifecycleManager,
    cutout_background,
    default_spawn,
    layer_from,
    sprite_regions,
)

FAKE_LLAMA = textwrap.dedent("""
    import sys
    from http.server import BaseHTTPRequestHandler, HTTPServer

    port = int(sys.argv[sys.argv.index("--port") + 1])

    class Health(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path == "/health" else 404)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def log_message(self, *args):
            pass

    HTTPServer(("127.0.0.1", port), Health).serve_forever()
""")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) == 0


class StubbornProcess:
    """Processus qui ignore TerminateProcess / SIGTERM : seul `kill()` le termine."""

    pid = 4_194_305  # PID inexistant (multiples de 4 sous Windows) : aucun descendant

    def __init__(self) -> None:
        self.returncode: int | None = None
        self.calls: list[str] = []
        self._killed = asyncio.Event()

    async def wait(self) -> int:
        await self._killed.wait()
        return self.returncode

    def terminate(self) -> None:
        self.calls.append("terminate")

    def send_signal(self, sig: int) -> None:
        self.calls.append(f"signal:{sig}")

    def kill(self) -> None:
        self.calls.append("kill")
        self.returncode = -9
        self._killed.set()


def test_process_lifecycle_manager_sigterm_and_relaunch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = tmp_path / "fake_llama_server.py"
    script.write_text(FAKE_LLAMA, encoding="utf-8")
    port = free_port()
    settings = Settings(_env_file=None, llama_server_url=f"http://127.0.0.1:{port}",
                        llama_server_exe=Path("llama-server.exe"), llama_model_path=Path("models/gemma.gguf"),
                        llama_server_log=tmp_path / "llama.log", llama_ready_timeout_s=20,
                        forge_vram_timeout_s=3.0)
    commands: list[list[str]] = []

    async def spawn(command: list[str], log: Path):  # vrai sous-processus asyncio, exécutable remplacé
        commands.append(command)
        return await default_spawn([sys.executable, str(script), *command[1:]], log)

    vram = iter([14.2 * GB, 9.0 * GB, 3.1 * GB, 1.2 * GB])
    ready_calls: list[int] = []

    async def scenario() -> None:
        async with httpx.AsyncClient() as http:
            manager = ProcessLifecycleManager(lambda: settings, http, spawn=spawn,
                                              vram_probe=lambda gpu: int(next(vram)),
                                              find_external=lambda p: None, on_ready=lambda: ready_calls.append(1))
            # Commande conforme aux invariants : 2 slots, 24 576 tokens, KV q8_0, pas de --swa-full par défaut.
            command = manager.command()
            joined = " ".join(command)
            assert "--parallel 2" in joined and "--ctx-size 24576" in joined and f"--port {port}" in joined
            assert "--cache-type-k q8_0 --cache-type-v q8_0" in joined and "--swa-full" not in command

            first = await manager.start()
            assert port_open(port) and manager.status()["owned"] and ready_calls == [1]

            # Arrêt propre : TerminateProcess (Windows) / SIGTERM (POSIX), sortie dans le délai de grâce de 5 s.
            stopped = await manager.stop()
            # (+Nchild : le python.exe de venv est un lanceur, le serveur réel est son fils — arbre arrêté.)
            assert stopped["method"].startswith("terminate" if sys.platform == "win32" else "sigterm")
            assert stopped["pid"] == first["pid"] and stopped["stop_ms"] < 5000
            assert manager.process.returncode is not None and not port_open(port)
            assert manager.status()["pid"] is None

            # Polling pynvml toutes les 100 ms jusqu'à < 1,5 Go.
            released = await manager.wait_vram_below()
            assert released["released"] and released["samples"] == 4 and released["used_bytes"] == int(1.2 * GB)
            assert 250 <= released["waited_ms"] < 1500

            # Relance automatique + /health 200 ; le template de chat mis en cache est oublié (nouveau processus).
            second = await manager.start()
            assert second["pid"] != first["pid"] and port_open(port) and ready_calls == [1, 1]
            assert commands[0] == commands[1]
            await manager.shutdown()  # arrêt du backend : on stoppe le processus que l'on possède
            assert not port_open(port)

            # Processus récalcitrant : `kill()` après le délai de grâce.
            monkeypatch.setattr(comfy_bridge, "STOP_TIMEOUT_S", 0.2)
            stubborn = StubbornProcess()
            manager.process = stubborn
            result = await manager.stop()
            assert result["method"].endswith("+kill") and stubborn.calls[-1] == "kill" and result["exit_code"] == -9

            # VRAM jamais libérée : échec après le délai (3 s par défaut, réduit ici).
            settings.forge_vram_timeout_s = 0.35
            stuck = ProcessLifecycleManager(lambda: settings, http, vram_probe=lambda gpu: int(14 * GB),
                                            find_external=lambda p: None)
            blocked = await stuck.wait_vram_below()
            assert not blocked["released"] and 3 <= blocked["samples"] <= 6

    asyncio.run(scenario())


def test_lifecycle_adopts_external_llama_server(tmp_path: Path) -> None:
    """llama-server lancé hors du backend : retrouvé par son port puis arrêté (psutil → TerminateProcess)."""
    script = tmp_path / "fake_llama_server.py"
    script.write_text(FAKE_LLAMA, encoding="utf-8")
    port = free_port()
    external = subprocess.Popen([sys.executable, str(script), "--port", str(port)])
    try:
        deadline = time.monotonic() + 10
        while not port_open(port) and time.monotonic() < deadline:
            time.sleep(0.05)
        settings = Settings(_env_file=None, llama_server_url=f"http://127.0.0.1:{port}")

        async def scenario() -> dict:
            async with httpx.AsyncClient() as http:
                manager = ProcessLifecycleManager(lambda: settings, http)  # recherche réelle par port (psutil)
                listening = manager.external_pid()  # le serveur lui-même (fils du lanceur de venv le cas échéant)
                assert listening in {external.pid, *(c.pid for c in psutil.Process(external.pid).children())}
                assert not manager.relaunchable
                return await manager.stop()

        result = asyncio.run(scenario())
        assert external.wait(timeout=5) is not None  # le lanceur se termine avec son fils
        assert not port_open(port)
    finally:
        if external.poll() is None:
            external.kill()


# --------------------------------------------------------------------------- #
# API : /system/pause-and-forge
# --------------------------------------------------------------------------- #
def sprite_png(color: tuple[int, int, int], size=(832, 1216), background=(255, 255, 255)) -> bytes:
    """Faux rendu ComfyUI : personnage (ellipses) sur fond blanc uni."""
    from PIL import ImageDraw

    image = Image.new("RGB", size, background)
    draw = ImageDraw.Draw(image)
    w, h = size
    draw.ellipse((w * 0.35, h * 0.08, w * 0.65, h * 0.38), fill=color)  # tête
    draw.ellipse((w * 0.2, h * 0.36, w * 0.8, h * 1.2), fill=(40, 40, 90))  # buste
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class FakeComfy:
    def __init__(self, available: bool = True) -> None:
        self.available = available
        self.graphs: list[dict] = []
        self.uploads: list[str] = []
        self.freed = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not self.available:
            raise httpx.ConnectError("connection refused", request=request)
        path = request.url.path
        if path == "/system_stats":
            return httpx.Response(200, json={"system": {"comfyui_version": "0.45.0"}})
        if path == "/upload/image":
            name = f"upload_{len(self.uploads)}.png"
            self.uploads.append(name)
            return httpx.Response(200, json={"name": name, "subfolder": "", "type": "input"})
        if path == "/prompt":
            self.graphs.append(json.loads(request.content)["prompt"])
            return httpx.Response(200, json={"prompt_id": f"p{len(self.graphs)}"})
        if path.startswith("/history/"):
            pid = path.rsplit("/", 1)[1]
            return httpx.Response(200, json={pid: {"status": {"status_str": "success", "completed": True},
                                                   "outputs": {"save": {"images": [{"filename": f"{pid}.png"}]}}}})
        if path == "/view":
            index = int(request.url.params["filename"][1:-4])
            return httpx.Response(200, content=sprite_png((200, 60 + 20 * (index % 8), 60)))
        if path == "/free":
            self.freed += 1
            return httpx.Response(200, json={})
        return httpx.Response(404)


class FakeLifecycle:
    """ProcessLifecycleManager simulé : enregistre l'ordre des appels."""

    def __init__(self, vram_released: bool = True) -> None:
        self.calls: list[str] = []
        self.vram_released = vram_released
        self.relaunchable = True
        self.forge = None
        self.status_during_relaunch: list[str] = []

    async def stop(self):
        self.calls.append("stop")
        return {"method": "terminate", "pid": 1}

    async def wait_vram_below(self):
        self.calls.append("vram")
        used = int((1.1 if self.vram_released else 9.0) * GB)
        return {"released": self.vram_released, "used_bytes": used, "threshold_bytes": int(1.5 * GB),
                "samples": 3, "waited_ms": 210.0}

    async def start(self):
        self.calls.append("start")
        self.status_during_relaunch.append(self.forge.current.status)
        return {"pid": 2, "ready_ms": 10.0}

    def status(self):
        return {"pid": 2, "owned": True, "relaunchable": True}


def forge_app(config_env: Path, comfy: FakeComfy, narrator_gate: asyncio.Event | None = None):
    config_env.write_text(config_env.read_text(encoding="utf-8")
                          + f"\nCOMFYUI_URL=http://comfy.test:8188\nASSETS_DIR={config_env.parent / 'assets'}\n",
                          encoding="utf-8")

    async def transport(request: httpx.Request) -> httpx.Response:
        if request.url.host == "comfy.test":
            return comfy(request)
        return httpx.Response(503, text="llama unavailable in this test")

    client = TestClient(create_app(env_file=config_env, transport=httpx.MockTransport(transport)))
    client.__enter__()
    lifecycle = FakeLifecycle()
    client.app.state.forge.lifecycle = lifecycle
    lifecycle.forge = client.app.state.forge
    boot = client.post("/sessions", json={"title": "Forge", "entities": [
        {"name": "Julien", "invariants": {"appearance": "1boy, middle-aged merchant, brown hair, apron"}},
        {"name": "Mira"}]}).json()
    return client, lifecycle, boot


def wait_job(client: TestClient, job_id: str) -> dict:
    for _ in range(200):
        job = client.get(f"/system/forge/{job_id}").json()
        if job["status"] in ("succeeded", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("forge job did not finish")


def test_pause_and_forge_returns_409_when_sidecar_pending(config_env: Path) -> None:
    comfy = FakeComfy()
    client, lifecycle, boot = forge_app(config_env, comfy)
    try:
        db = client.app.state.db
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        julien = boot["entities"][0]["id"]
        pending = db.create_node(NodeCreate(session_id=sid, parent_id=root, user_raw_input="x",
                                            assistant_output="Le Sidecar écrit encore."))
        request = {"session_id": sid, "characters": [{"entity_id": julien, "expressions": ["neutre"]}]}

        refused = client.post("/system/pause-and-forge", json=request)
        assert refused.status_code == 409
        assert refused.json()["detail"]["code"] == "SIDECAR_PENDING"
        assert refused.json()["detail"]["node_ids"] == [pending.node_id]
        # Rien n'a été touché : LLM ni arrêté ni relancé, ComfyUI jamais sollicité.
        assert lifecycle.calls == [] and comfy.graphs == [] and client.get("/system/forge").json()["job"] is None
    finally:
        client.__exit__(None, None, None)


def test_pause_and_forge_end_to_end_with_fake_comfyui(config_env: Path) -> None:
    comfy = FakeComfy()
    client, lifecycle, boot = forge_app(config_env, comfy)
    try:
        sid, root = boot["session"]["id"], boot["root_node"]["node_id"]
        julien, mira = boot["entities"][0]["id"], boot["entities"][1]["id"]

        # Sans description visuelle : 422 explicite.
        missing = client.post("/system/pause-and-forge", json={"session_id": sid, "characters": [{"entity_id": mira}]})
        assert missing.status_code == 422 and missing.json()["detail"]["code"] == "APPEARANCE_REQUIRED"

        accepted = client.post("/system/pause-and-forge", json={
            "session_id": sid,
            "characters": [{"entity_id": julien, "expressions": ["neutre", "méfiant", "hostile"],
                            "outfits": {"manteau": "long dark coat"}}],
            "decors": [{"cue": "Boutique de Julien, crépuscule", "prompt": "old shop interior, dusk"}]})
        assert accepted.status_code == 202, accepted.text
        job = wait_job(client, accepted.json()["job_id"])
        assert job["status"] == "succeeded", job
        assert [s["name"] for s in job["steps"]] == ["stop_llm", "wait_vram", "character:Julien",
                                                     "decor:Boutique de Julien, crépuscule", "comfy_free",
                                                     "relaunch_llm"]
        assert lifecycle.calls == ["stop", "vram", "start"] and comfy.freed == 1
        # Statut final publié seulement après la relance : jamais « terminé » avec le LLM encore à l'arrêt.
        assert lifecycle.status_during_relaunch == ["running"]

        # Graine verrouillée, buste txt2img puis calques par inpainting masqué (tête / corps).
        kinds = [("latent" in g and "EmptyLatentImage") or g["mask"]["class_type"] for g in comfy.graphs]
        assert kinds == ["EmptyLatentImage", "LoadImageMask", "LoadImageMask", "LoadImageMask", "EmptyLatentImage"]
        seeds = {g["sample"]["inputs"]["seed"] for g in comfy.graphs[:4]}
        assert len(seeds) == 1
        assert "green background" in comfy.graphs[0]["pos"]["inputs"]["text"]  # chroma-key de détourage
        assert "suspicious" in comfy.graphs[1]["pos"]["inputs"]["text"]
        assert comfy.graphs[4]["latent"]["inputs"]["width"] == 1216  # décor paysage

        # Manifeste écrit sur l'entité, assets servis (PNG RGBA détouré), décor indexé par son cue.
        entity = next(e for e in client.get(f"/sessions/{sid}/entities").json() if e["id"] == julien)
        manifest = entity["sprite_manifest"]
        assert set(manifest["expressions"]) == {"neutre", "méfiant", "hostile"}
        assert manifest["default_outfit"] == "manteau"
        base = client.get(manifest["base"])
        assert base.status_code == 200 and base.headers["content-type"] == "image/png"
        with Image.open(io.BytesIO(base.content)) as image:
            alpha = np.asarray(image.convert("RGBA"))[..., 3]
            assert image.mode == "RGBA" and alpha[0, 0] == 0 and alpha[400, 416] == 255  # fond retiré, tête opaque
        decors = client.get(f"/sessions/{sid}/decors").json()["decors"]
        assert client.get(decors["Boutique de Julien, crépuscule"]["url"]).status_code == 200
        assert client.get("/assets/files/../../config_env.txt").status_code == 404  # aucune traversée
        assert client.get("/system/forge-status").json()["comfyui"]["available"] is True

        # ComfyUI injoignable : 503 clair, le LLM n'est jamais arrêté, le récit continue.
        comfy.available = False
        down = client.post("/system/pause-and-forge", json={"session_id": sid, "decors": [{"cue": "Ruelle"}]})
        assert down.status_code == 503 and down.json()["detail"]["code"] == "COMFYUI_UNAVAILABLE"
        assert lifecycle.calls == ["stop", "vram", "start"]
        assert client.get("/system/forge-status").json()["comfyui"]["available"] is False

        # VRAM non libérée : aucune génération, mais /free et relance du LLM quand même.
        comfy.available, lifecycle.vram_released = True, False
        before = len(comfy.graphs)
        job = wait_job(client, client.post("/system/pause-and-forge", json={
            "session_id": sid, "decors": [{"cue": "Ruelle"}]}).json()["job_id"])
        assert job["status"] == "failed" and job["error"]["code"] == "VRAM_NOT_RELEASED"
        assert len(comfy.graphs) == before and comfy.freed == 2 and lifecycle.calls[-1] == "start"
        assert lifecycle.status_during_relaunch == ["running", "running"]

        # Pendant une forge : tours refusés (409 FORGE_RUNNING), LLM arrêté.
        forge = client.app.state.forge
        forge.current.status = "running"
        busy = client.post("/turns/execute", json={"parent_node_id": root, "user_input": "x"})
        assert busy.status_code == 409 and busy.json()["detail"]["code"] == "FORGE_RUNNING"
        again = client.post("/system/pause-and-forge", json={"session_id": sid, "decors": [{"cue": "x"}]})
        assert again.status_code == 409 and again.json()["detail"]["code"] == "FORGE_RUNNING"
        forge.current.status = "failed"
    finally:
        client.__exit__(None, None, None)


def test_sprite_layers_cutout_and_regions() -> None:
    raw = sprite_png((200, 80, 60))
    cut = cutout_background(raw)
    alpha = np.asarray(Image.open(io.BytesIO(cut)).convert("RGBA"))[..., 3]
    assert alpha[0, 0] == 0 and alpha[5, 830] == 0 and alpha[1100, 416] == 255
    regions = sprite_regions(cut)
    head = np.asarray(Image.open(io.BytesIO(regions.head)).convert("L"))
    assert head[200, 416] == 255 and head[1000, 416] == 0  # tête en haut de la silhouette, corps en bas
    layer = np.asarray(Image.open(io.BytesIO(layer_from(raw, regions.head, cut))).convert("RGBA"))[..., 3]
    assert layer[200, 416] == 255 and layer[1000, 416] == 0 and layer[0, 0] == 0  # calque de tête seul

    # Fond chroma vert saturé : retiré partout, y compris une poche enclavée et une ombre de fond.
    from PIL import ImageDraw

    green = Image.open(io.BytesIO(sprite_png((200, 80, 60), background=(40, 200, 70))))
    draw = ImageDraw.Draw(green)
    draw.rectangle((380, 700, 450, 760), fill=(40, 200, 70))  # poche de fond cernée par le buste
    draw.rectangle((0, 1150, 60, 1215), fill=(30, 150, 50))  # ombre du fond dans un coin bas
    buffer = io.BytesIO()
    green.save(buffer, format="PNG")
    alpha = np.asarray(Image.open(io.BytesIO(cutout_background(buffer.getvalue()))).convert("RGBA"))[..., 3]
    assert alpha[730, 415] == 0 and alpha[1200, 20] == 0 and alpha[0, 0] == 0
    assert alpha[200, 416] == 255 and alpha[1000, 250] == 255
