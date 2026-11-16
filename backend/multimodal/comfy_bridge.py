"""Asset Factory & « Pause & Forge » (MM-04).

- `ProcessLifecycleManager` : arrêt propre de llama-server (TerminateProcess sous Windows / SIGTERM sous POSIX,
  `await asyncio.wait_for(proc.wait(), 5.0)`, `proc.kill()` en secours), polling pynvml jusqu'à < 1,5 Go de VRAM,
  puis relance et attente de `/health`.
- `ComfyBridge` : client HTTP de ComfyUI headless (txt2img, img2img masqué par région, `POST /free`).
- `AssetForge` : génération des sprites modulaires (buste détouré, calques d'expression sur la tête, calques de tenue
  sur le corps, à graine verrouillée) et des décors d'ambiance.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import re
import logging
import shlex
import signal
import subprocess
import sys
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx
import numpy as np

from backend.config import Settings

logger = logging.getLogger(__name__)

STOP_TIMEOUT_S = 5.0
VRAM_POLL_INTERVAL_S = 0.1
GB = 1024**3  # « 1,5 Go » de la spec lu en Gio (unité affichée « Go » par Windows en français)


# --------------------------------------------------------------------------- #
# Cycle de vie de llama-server
# --------------------------------------------------------------------------- #
class ManagedProcess(Protocol):
    pid: int
    returncode: int | None

    async def wait(self) -> int: ...
    def terminate(self) -> None: ...
    def send_signal(self, sig: int) -> None: ...
    def kill(self) -> None: ...


class _PopenProcess:
    """Repli quand la boucle d'événements ne gère pas les sous-processus (SelectorEventLoop sous Windows)."""

    def __init__(self, popen: subprocess.Popen):
        self._popen = popen
        self.pid = popen.pid

    @property
    def returncode(self) -> int | None:
        return self._popen.poll()

    async def wait(self) -> int:
        return await asyncio.to_thread(self._popen.wait)

    def terminate(self) -> None:
        self._popen.terminate()

    def send_signal(self, sig: int) -> None:
        self._popen.send_signal(sig)

    def kill(self) -> None:
        self._popen.kill()


class _ExternalProcess:
    """llama-server lancé hors du backend (adopté via son port d'écoute) : piloté par psutil."""

    def __init__(self, pid: int):
        import psutil

        self._proc = psutil.Process(pid)
        self.pid = pid
        self.returncode: int | None = None

    async def wait(self) -> int:
        code = await asyncio.to_thread(self._proc.wait)
        self.returncode = code if code is not None else 0
        return self.returncode

    def terminate(self) -> None:
        self._proc.terminate()  # TerminateProcess sous Windows, SIGTERM sous POSIX

    def send_signal(self, sig: int) -> None:
        self._proc.send_signal(sig)

    def kill(self) -> None:
        self._proc.kill()


def _listening_pid(port: int) -> int | None:
    import psutil

    with contextlib.suppress(psutil.Error, OSError):
        for conn in psutil.net_connections(kind="tcp"):
            if conn.status == psutil.CONN_LISTEN and conn.laddr and conn.laddr.port == port and conn.pid:
                return conn.pid
    return None


def _children(pid: int) -> list[Any]:
    import psutil

    with contextlib.suppress(psutil.Error):
        return psutil.Process(pid).children(recursive=True)
    return []


def _reap(children: list[Any]) -> int:
    """Termine les descendants encore vivants (TerminateProcess / SIGTERM, puis kill après 5 s)."""
    import psutil

    alive = [c for c in children if c.is_running()]
    for child in alive:
        with contextlib.suppress(psutil.Error):
            child.terminate()
    _, survivors = psutil.wait_procs(alive, timeout=STOP_TIMEOUT_S)
    for child in survivors:
        with contextlib.suppress(psutil.Error):
            child.kill()
    return len(alive)


def nvml_used_bytes(gpu_index: int = 0) -> int:
    import pynvml

    pynvml.nvmlInit()
    try:
        return int(pynvml.nvmlDeviceGetMemoryInfo(pynvml.nvmlDeviceGetHandleByIndex(gpu_index)).used)
    finally:
        pynvml.nvmlShutdown()


class LifecycleError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


SpawnFn = Callable[[list[str], Path], Awaitable[ManagedProcess]]


async def default_spawn(command: list[str], log_path: Path) -> ManagedProcess:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = open(log_path, "ab")  # noqa: SIM115 — hérité par le processus fils, fermé ici après le lancement
    try:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
        try:
            return await asyncio.create_subprocess_exec(*command, stdout=log, stderr=asyncio.subprocess.STDOUT,
                                                        stdin=asyncio.subprocess.DEVNULL, creationflags=flags)
        except NotImplementedError:
            return _PopenProcess(subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                                  stdin=subprocess.DEVNULL, creationflags=flags))
    finally:
        log.close()


class ProcessLifecycleManager:
    """Possède (ou adopte) le processus llama-server ; l'arrête et le relance autour d'une forge ComfyUI."""

    def __init__(self, settings: Callable[[], Settings], http: httpx.AsyncClient, *,
                 spawn: SpawnFn = default_spawn,
                 vram_probe: Callable[[int], int] = nvml_used_bytes,
                 find_external: Callable[[int], int | None] = _listening_pid,
                 on_ready: Callable[[], None] | None = None):
        self._settings = settings
        self._http = http
        self._spawn = spawn
        self._vram_probe = vram_probe
        self._find_external = find_external
        self._on_ready = on_ready  # ex. oubli du template de chat mis en cache (nouveau processus)
        self.process: ManagedProcess | None = None
        self.owned = False

    # -- commande ---------------------------------------------------------- #
    def command(self) -> list[str]:
        s = self._settings()
        if s.llama_server_exe is None or s.llama_model_path is None:
            raise LifecycleError("LLAMA_RELAUNCH_UNCONFIGURED",
                                 "LLAMA_SERVER_EXE and LLAMA_MODEL_PATH are required to (re)launch llama-server")
        url = urlparse(s.llama_server_url)
        parallel = 2
        command = [str(s.llama_server_exe), "--model", str(s.llama_model_path),
                   "--ctx-size", str(s.context_tokens_per_slot * parallel), "--parallel", str(parallel),
                   "--n-gpu-layers", "99", "--cont-batching", "--cache-type-k", "q8_0", "--cache-type-v", "q8_0",
                   "--host", url.hostname or "127.0.0.1", "--port", str(url.port or 8080)]
        if s.llama_swa_full:
            command.append("--swa-full")
        return command + shlex.split(s.llama_server_extra_args, posix=sys.platform != "win32")

    @property
    def port(self) -> int:
        return urlparse(self._settings().llama_server_url).port or 8080

    def external_pid(self) -> int | None:
        """PID du processus à l'écoute sur le port de llama-server (lancé hors du backend)."""
        return self._find_external(self.port)

    @property
    def relaunchable(self) -> bool:
        try:
            self.command()
        except LifecycleError:
            return False
        return True

    def status(self) -> dict[str, Any]:
        running = self.process is not None and self.process.returncode is None
        return {"pid": self.process.pid if running else None, "owned": self.owned and running,
                "relaunchable": self.relaunchable}

    # -- démarrage --------------------------------------------------------- #
    async def start(self) -> dict[str, Any]:
        command = self.command()
        start = time.perf_counter()
        self.process = await self._spawn(command, self._settings().llama_server_log)
        self.owned = True
        logger.info("llama-server launched (pid %s)", self.process.pid)
        await self.wait_ready()
        if self._on_ready:
            self._on_ready()
        return {"pid": self.process.pid, "ready_ms": _ms(start)}

    async def wait_ready(self) -> None:
        s = self._settings()
        deadline = time.monotonic() + s.llama_ready_timeout_s
        while time.monotonic() < deadline:
            if self.process is not None and self.process.returncode is not None:
                raise LifecycleError("LLAMA_EXITED", f"llama-server exited with code {self.process.returncode}")
            with contextlib.suppress(httpx.HTTPError):
                if (await self._http.get(f"{s.llama_server_url}/health", timeout=2.0)).status_code == 200:
                    return
            await asyncio.sleep(0.25)
        raise LifecycleError("LLAMA_NOT_READY", f"llama-server not healthy after {s.llama_ready_timeout_s:.0f} s")

    # -- arrêt ------------------------------------------------------------- #
    def _target(self) -> ManagedProcess | None:
        if self.process is not None and self.process.returncode is None:
            return self.process
        pid = self.external_pid()
        if pid is None:
            return None
        self.process, self.owned = _ExternalProcess(pid), False
        return self.process

    async def stop(self) -> dict[str, Any]:
        """TerminateProcess (Windows) / SIGTERM (POSIX), 5 s de grâce, puis `kill()`."""
        proc = self._target()
        if proc is None:
            return {"method": "not_running"}
        start = time.perf_counter()
        children = _children(proc.pid)  # lanceurs (ex. python.exe de venv) : le vrai serveur est un fils
        if sys.platform == "win32":
            proc.terminate()  # TerminateProcess
            method = "terminate"
        else:
            proc.send_signal(signal.SIGTERM)
            method = "sigterm"
        try:
            code = await asyncio.wait_for(proc.wait(), timeout=STOP_TIMEOUT_S)
        except asyncio.TimeoutError:
            logger.warning("llama-server (pid %s) ignored %s for %.0f s: kill()", proc.pid, method, STOP_TIMEOUT_S)
            proc.kill()
            code = await proc.wait()
            method += "+kill"
        orphans = await asyncio.to_thread(_reap, children)
        if orphans:
            method += f"+{orphans}child"
        logger.info("llama-server (pid %s) stopped via %s (code %s)", proc.pid, method, code)
        return {"method": method, "pid": proc.pid, "exit_code": code, "stop_ms": _ms(start)}

    async def wait_vram_below(self) -> dict[str, Any]:
        """Polling pynvml toutes les 100 ms jusqu'à VRAM utilisée < seuil (défaut 1,5 Go), au plus 3 s."""
        s = self._settings()
        threshold = int(s.forge_vram_threshold_gb * GB)
        start = time.perf_counter()
        deadline = time.monotonic() + s.forge_vram_timeout_s
        samples = 0
        while True:
            used = await asyncio.to_thread(self._vram_probe, s.forge_gpu_index)
            samples += 1
            if used < threshold:
                return {"released": True, "used_bytes": used, "threshold_bytes": threshold, "samples": samples,
                        "waited_ms": _ms(start)}
            if time.monotonic() >= deadline:
                return {"released": False, "used_bytes": used, "threshold_bytes": threshold, "samples": samples,
                        "waited_ms": _ms(start)}
            await asyncio.sleep(VRAM_POLL_INTERVAL_S)

    async def shutdown(self) -> None:
        """Arrêt du backend : on n'arrête que le processus que l'on a lancé."""
        if self.owned and self.process is not None and self.process.returncode is None:
            with contextlib.suppress(Exception):
                await self.stop()


# --------------------------------------------------------------------------- #
# ComfyUI headless
# --------------------------------------------------------------------------- #
class ComfyUnavailableError(RuntimeError):
    code = "COMFYUI_UNAVAILABLE"


class ComfyGenerationError(RuntimeError):
    code = "COMFYUI_GENERATION_FAILED"


NEGATIVE = ("nsfw, lowres, bad anatomy, bad hands, text, error, missing fingers, extra digit, fewer digits, cropped, "
            "worst quality, low quality, jpeg artifacts, signature, watermark, username, blurry, multiple views")
QUALITY = "masterpiece, best quality, very aesthetic, absurdres"
# Fond de détourage (chroma-key) : un vert uni ne se confond ni avec la peau ni avec des vêtements blancs.
CHROMA = "(simple background:1.2), (green background:1.3)"


AUDIO_CHECKPOINT = re.compile(r"ace[_-]?step|stable[_-]?audio", re.IGNORECASE)
ACE_STEP_STEPS = 50

class ComfyBridge:
    def __init__(self, http: httpx.AsyncClient, settings: Callable[[], Settings]):
        self._http = http
        self._settings = settings
        self.client_id = uuid.uuid4().hex

    @property
    def _url(self) -> str:
        return self._settings().comfyui_url.rstrip("/")

    @property
    def checkpoint(self) -> str:
        return self._settings().comfyui_checkpoint

    async def health(self) -> dict[str, Any]:
        try:
            response = await self._http.get(f"{self._url}/system_stats", timeout=3.0)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ComfyUnavailableError(f"ComfyUI unreachable at {self._url}: {exc.__class__.__name__}") from exc
        system = response.json().get("system", {})
        return {"url": self._url, "version": system.get("comfyui_version")}

    async def free(self) -> bool:
        with contextlib.suppress(httpx.HTTPError):
            response = await self._http.post(f"{self._url}/free", json={"unload_models": True, "free_memory": True},
                                             timeout=10.0)
            return response.status_code == 200
        return False

    async def upload(self, png: bytes, name: str) -> str:
        response = await self._http.post(f"{self._url}/upload/image", files={"image": (name, png, "image/png")},
                                         data={"overwrite": "true", "type": "input"}, timeout=30.0)
        response.raise_for_status()
        body = response.json()
        return f"{body['subfolder']}/{body['name']}" if body.get("subfolder") else body["name"]

    def _base_graph(self, positive: str, negative: str, seed: int, steps: int, cfg: float, denoise: float,
                    latent: list[Any], prefix: str) -> dict[str, Any]:
        return {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": self._settings().comfyui_checkpoint}},
            "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": positive, "clip": ["ckpt", 1]}},
            "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["ckpt", 1]}},
            "sample": {"class_type": "KSampler", "inputs": {
                "model": ["ckpt", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": latent,
                "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler_ancestral", "scheduler": "normal",
                "denoise": denoise}},
            "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
            "save": {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": prefix}},
        }

    async def txt2img(self, positive: str, *, width: int, height: int, seed: int, steps: int = 28,
                      cfg: float = 6.0, negative: str = NEGATIVE, prefix: str = "forge") -> bytes:
        graph = self._base_graph(positive, negative, seed, steps, cfg, 1.0, ["latent", 0], prefix)
        graph["latent"] = {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height,
                                                                         "batch_size": 1}}
        return await self.run(graph)

    async def inpaint(self, image: bytes, mask: bytes, positive: str, *, seed: int, denoise: float,
                      steps: int = 28, cfg: float = 6.0, negative: str = NEGATIVE, prefix: str = "forge") -> bytes:
        """img2img limité à une région (masque blanc = zone régénérée) : le reste de l'image est conservé."""
        source = await self.upload(image, f"{prefix}_src.png")
        region = await self.upload(mask, f"{prefix}_mask.png")
        graph = self._base_graph(positive, negative, seed, steps, cfg, denoise, ["masked", 0], prefix)
        graph |= {
            "load": {"class_type": "LoadImage", "inputs": {"image": source}},
            "mask": {"class_type": "LoadImageMask", "inputs": {"image": region, "channel": "red"}},
            "encode": {"class_type": "VAEEncode", "inputs": {"pixels": ["load", 0], "vae": ["ckpt", 2]}},
            "masked": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["encode", 0], "mask": ["mask", 0]}},
        }
        return await self.run(graph)

    async def audio_checkpoints(self) -> list[str]:
        """Checkpoints audio installés (ACE-Step, Stable Audio), d'après `/object_info/CheckpointLoaderSimple`."""
        try:
            response = await self._http.get(f"{self._url}/object_info/CheckpointLoaderSimple", timeout=10.0)
            response.raise_for_status()
            spec = response.json()["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"]
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            return []
        names = spec[0] if isinstance(spec[0], list) else (spec[1] or {}).get("options", [])
        return [str(n) for n in names if AUDIO_CHECKPOINT.search(str(n))]

    async def audio_checkpoint(self) -> str | None:
        """Modèle audio retenu : `COMFYUI_AUDIO_CHECKPOINT` s'il est installé, sinon le premier détecté ; None sinon."""
        available = await self.audio_checkpoints()
        configured = self._settings().comfyui_audio_checkpoint
        if configured:
            return configured if configured in available else None
        return available[0] if available else None

    async def text_to_music(self, tags: str, *, seconds: float, seed: int, checkpoint: str,
                            prefix: str = "bgm") -> bytes:
        """Boucle instrumentale ACE-Step : texte (tags) -> audio FLAC (graphe du modèle de référence ComfyUI)."""
        graph = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
            "text": {"class_type": "TextEncodeAceStepAudio", "inputs": {
                "clip": ["ckpt", 1], "tags": tags, "lyrics": "[inst]", "lyrics_strength": 0.99}},
            "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["text", 0]}},
            "latent": {"class_type": "EmptyAceStepLatentAudio", "inputs": {"seconds": seconds, "batch_size": 1}},
            "shift": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["ckpt", 0], "shift": 5.0}},
            "sample": {"class_type": "KSampler", "inputs": {
                "model": ["shift", 0], "positive": ["text", 0], "negative": ["neg", 0], "latent_image": ["latent", 0],
                "seed": seed, "steps": ACE_STEP_STEPS, "cfg": 5.0, "sampler_name": "euler", "scheduler": "simple",
                "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
            "save": {"class_type": "SaveAudio", "inputs": {"audio": ["decode", 0], "filename_prefix": f"audio/{prefix}"}},
        }
        return await self.run(graph, output="audio")

    async def run(self, graph: dict[str, Any], output: str = "images") -> bytes:
        try:
            response = await self._http.post(f"{self._url}/prompt", json={"prompt": graph, "client_id": self.client_id},
                                             timeout=30.0)
        except httpx.HTTPError as exc:
            raise ComfyUnavailableError(f"ComfyUI unreachable: {exc.__class__.__name__}") from exc
        if response.status_code != 200:
            raise ComfyGenerationError(f"ComfyUI rejected the workflow ({response.status_code}): {response.text[:300]}")
        prompt_id = response.json()["prompt_id"]
        deadline = time.monotonic() + self._settings().comfyui_timeout_s
        while time.monotonic() < deadline:
            history = (await self._http.get(f"{self._url}/history/{prompt_id}", timeout=10.0)).json()
            entry = history.get(prompt_id)
            if entry:
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    raise ComfyGenerationError(f"ComfyUI execution error: {str(status.get('messages'))[:300]}")
                for produced in entry.get("outputs", {}).values():
                    for image in produced.get(output, []):
                        view = await self._http.get(f"{self._url}/view", params={
                            "filename": image["filename"], "subfolder": image.get("subfolder", ""),
                            "type": image.get("type", "output")}, timeout=30.0)
                        view.raise_for_status()
                        return view.content
                if status.get("completed"):
                    raise ComfyGenerationError(f"ComfyUI finished without {output} output")
            await asyncio.sleep(0.4)
        raise ComfyGenerationError("ComfyUI generation timed out")


# --------------------------------------------------------------------------- #
# Traitement audio (CPU) : boucle continue + encodage OGG Vorbis (M7)
# --------------------------------------------------------------------------- #
def loop_to_ogg(audio: bytes, crossfade_s: float = 1.0, quality: float = 0.4) -> tuple[bytes, float]:
    """Rend une piste bouclable puis l'encode en OGG Vorbis ; renvoie (octets, durée en s).

    La queue (`crossfade_s`) est fondue dans la tête puis retirée : la fin de la boucle enchaîne sur son début sans
    coupure. Encodage par blocs (libsndfile plante sur un unique très grand bloc Vorbis).
    """
    import soundfile as sf

    samples, rate = sf.read(io.BytesIO(audio), dtype="float32", always_2d=True)
    fade = int(min(crossfade_s * rate, len(samples) // 4))
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        head = samples[:fade] * ramp + samples[-fade:] * (1.0 - ramp)
        samples = np.concatenate([head, samples[fade:-fade]])
    out = io.BytesIO()
    with sf.SoundFile(out, "w", rate, samples.shape[1], format="OGG", subtype="VORBIS",
                      compression_level=quality) as handle:
        for start in range(0, len(samples), 8192):
            handle.write(samples[start:start + 8192])
    return out.getvalue(), len(samples) / rate


# --------------------------------------------------------------------------- #
# Traitement d'image (CPU) : détourage, régions tête / corps, calques
# --------------------------------------------------------------------------- #
def _image(png: bytes):
    from PIL import Image

    return Image.open(io.BytesIO(png))


def _png(image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _dominant_color(samples: np.ndarray, step: int = 16) -> np.ndarray:
    """Couleur majoritaire (histogramme quantifié) : robuste aux cheveux ou épaules qui touchent le bord."""
    bins = (samples // step).astype(np.int32)
    keys = bins[:, 0] * 256 * 256 + bins[:, 1] * 256 + bins[:, 2]
    values, counts = np.unique(keys, return_counts=True)
    return np.median(samples[keys == values[np.argmax(counts)]], axis=0)


def cutout_background(png: bytes, tolerance: int = 28, enclave_ratio: float = 0.004, band: int = 2) -> bytes:
    """Détourage d'un buste sur fond uni (CPU).

    - Fond vert saturé (prompt chroma-key) : retiré partout, ses ombres rattachées depuis tous les bords.
    - Fond terne (le modèle n'a pas suivi le chroma) : pixels proches de la couleur dominante, connectés au bord haut
      ou à la moitié haute des côtés.
    - Petites enclaves de fond dans le haut du cadre (prises entre des mèches) également retirées.
    - Liseré : opacité proportionnelle à l'écart au fond sur `band` px, couleur décontaminée du fond (pas de halo).
    """
    from PIL import Image
    from scipy import ndimage

    rgba = _image(png).convert("RGBA")
    pixels = np.asarray(rgba).astype(np.float32)
    height, width = pixels.shape[:2]
    border = np.concatenate([pixels[0], pixels[: height // 2, 0], pixels[: height // 2, -1]])[:, :3]
    background = _dominant_color(border)
    distance = np.abs(pixels[..., :3] - background).max(axis=-1)
    close = distance <= tolerance
    near = distance <= tolerance * 3
    if np.ptp(background) > 60:
        # Fond chroma saturé (vert) : absent du personnage, on peut le retirer partout ; ses ombres (poches entre
        # bras et cadre, derrière la nuque) sont rattachées depuis tous les bords.
        near_labels, _ = ndimage.label(near)
        rim = np.concatenate([near_labels[0], near_labels[-1], near_labels[:, 0], near_labels[:, -1]])
        outside = close | np.isin(near_labels, np.unique(rim[rim > 0]))
        count = 0
    else:
        labels, count = ndimage.label(close)
        # Fond terne : amorce par le haut et la moitié haute des côtés seulement — le bas du cadre coupe le corps,
        # un vêtement clair qui y touche ne doit pas être aspiré avec le fond.
        seeds = np.concatenate([labels[0], labels[: height // 2, 0], labels[: height // 2, -1]])
        outside = np.isin(labels, np.unique(seeds[seeds > 0]))
    if count:
        sizes = ndimage.sum_labels(np.ones_like(labels), labels, index=np.arange(1, count + 1))
        small = np.flatnonzero(sizes < enclave_ratio * height * width) + 1
        enclaves = np.isin(labels, small) & (distance <= tolerance * 0.6)  # fond quasi pur entre les mèches
        enclaves[int(height * 0.45):] = False  # entre les mèches seulement : jamais dans les vêtements
        outside |= enclaves
    # Poches de fond ombrées (derrière la nuque, entre les mèches) : fermeture morphologique limitée aux pixels
    # de teinte proche du fond, puis suppression des îlots opaques minuscules cernés de fond.
    outside |= ndimage.binary_closing(outside, iterations=3) & (distance <= tolerance * 1.5)
    specks, n_specks = ndimage.label(~outside)
    if n_specks > 1:
        speck_sizes = ndimage.sum_labels(np.ones_like(specks), specks, index=np.arange(1, n_specks + 1))
        outside |= np.isin(specks, np.flatnonzero(speck_sizes < 0.0005 * height * width) + 1)
    alpha = np.where(outside, 0.0, 1.0)
    edge = ndimage.binary_dilation(outside, iterations=band) & ~outside
    alpha[edge] = np.clip((distance[edge] - tolerance / 2) / 96.0, 0.0, 1.0)
    rgb = pixels[..., :3]
    a = np.maximum(alpha[..., None], 1e-3)
    rgb = np.where(edge[..., None], np.clip(background + (rgb - background) / a, 0, 255), rgb)
    out = np.dstack([rgb, alpha * 255.0]).astype(np.uint8)
    return _png(Image.fromarray(out, "RGBA"))


@dataclass(frozen=True)
class Regions:
    head: bytes  # masque L (blanc = tête) aux dimensions du sprite
    body: bytes


def sprite_regions(cutout_png: bytes, head_ratio: float = 0.42, feather: int = 24) -> Regions:
    """Tête = haut de la silhouette (buste « upper body ») ; corps = le reste. Bords adoucis pour les raccords."""
    from PIL import Image, ImageFilter

    alpha = np.asarray(_image(cutout_png).convert("RGBA"))[..., 3]
    rows = np.where(alpha.max(axis=1) > 32)[0]
    top, bottom = (int(rows[0]), int(rows[-1])) if rows.size else (0, alpha.shape[0] - 1)
    split = top + int((bottom - top) * head_ratio)
    head = np.zeros(alpha.shape, dtype=np.uint8)
    head[:split] = 255
    blur = ImageFilter.GaussianBlur(feather / 2)
    head_img = Image.fromarray(head).filter(blur)
    body_img = Image.fromarray((255 - head)).filter(blur)
    return Regions(head=_png(head_img), body=_png(body_img))


def layer_from(png: bytes, region_png: bytes, silhouette_png: bytes) -> bytes:
    """Calque superposable : pixels générés, opacité = région (tête ou corps) ∩ silhouette détourée."""
    from PIL import Image

    image = _image(png).convert("RGBA")
    region = np.asarray(_image(region_png).convert("L"), dtype=np.float32) / 255.0
    silhouette = np.asarray(_image(silhouette_png).convert("RGBA"), dtype=np.float32)[..., 3] / 255.0
    alpha = (region * silhouette * 255.0).clip(0, 255).astype(np.uint8)
    image.putalpha(Image.fromarray(alpha))
    return _png(image)


# --------------------------------------------------------------------------- #
# Forge : jobs personnages / décors
# --------------------------------------------------------------------------- #
EXPRESSION_TAGS: dict[str, str] = {
    "neutre": "expressionless, closed mouth, calm",
    "méfiant": "suspicious, narrowed eyes, frown, side glance",
    "agacé": "annoyed, frown, pout",
    "amusé": "smirk, smile, half-closed eyes",
    "surpris": "surprised, open mouth, wide-eyed",
    "tendu": "nervous, worried, sweat, clenched teeth",
    "hostile": "angry, glaring, v-shaped eyebrows, teeth",
}
CHARACTER_SIZE = (832, 1216)
DECOR_SIZE = (1216, 832)


def seed_for(*parts: str) -> int:
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:12], 16)


def slug(text: str) -> str:
    cleaned = "".join(c if c.isalnum() else "_" for c in text.lower()).strip("_")
    return (cleaned[:40] or "x") + "_" + hashlib.sha1(text.encode()).hexdigest()[:6]


@dataclass
class ForgeStep:
    name: str
    status: str = "running"  # running | done | failed | skipped
    detail: dict[str, Any] = field(default_factory=dict)
    started_at: float = field(default_factory=time.time)
    duration_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "status": self.status, "detail": self.detail, "duration_ms": self.duration_ms}


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


@dataclass
class CharacterJob:
    entity_id: str
    name: str
    appearance: str  # description visuelle (tags anglais recommandés pour les modèles SDXL anime)
    expressions: list[str]
    outfits: dict[str, str]  # nom de tenue -> description
    seed: int


@dataclass
class DecorJob:
    cue: str
    prompt: str
    seed: int


@dataclass
class BgmJob:
    """Boucle musicale (M7) : `checkpoint` None = aucun modèle audio ComfyUI, étape ignorée (repli gracieux)."""

    cue: str
    tags: str
    duration_s: float
    tension_range: tuple[float, float]
    seed: int
    checkpoint: str | None


@dataclass
class ForgeJob:
    id: str
    session_id: str
    characters: list[CharacterJob]
    decors: list[DecorJob]
    bgm: BgmJob | None = None
    status: str = "queued"  # queued | running | succeeded | failed
    steps: list[ForgeStep] = field(default_factory=list)
    results: dict[str, Any] = field(default_factory=lambda: {"entities": {}, "decors": {}, "bgm": {}})
    error: dict[str, Any] | None = None
    created_at: float = field(default_factory=time.time)
    finished_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"job_id": self.id, "session_id": self.session_id, "status": self.status,
                "steps": [s.to_dict() for s in self.steps], "results": self.results, "error": self.error,
                "created_at": self.created_at, "finished_at": self.finished_at}


class AssetStore:
    """Assets générés : `{assets_dir}/{session}/{entity|decors}/...png`, servis sous `/assets/files/...`."""

    def __init__(self, root: Path):
        self.root = root

    def write(self, relative: str, data: bytes) -> str:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)
        return relative

    def resolve(self, relative: str) -> Path | None:
        """Chemin servi uniquement s'il reste sous la racine des assets (aucune traversée de répertoire)."""
        root = self.root.resolve()
        path = (root / relative).resolve()
        if root not in path.parents or not path.is_file():
            return None
        return path

    def decors(self, session_id: str) -> dict[str, Any]:
        index = self.root / session_id / "decors" / "index.json"
        return json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}

    def register_decor(self, session_id: str, cue: str, entry: dict[str, Any]) -> None:
        decors = self.decors(session_id) | {cue: entry}
        self.write(f"{session_id}/decors/index.json", json.dumps(decors, ensure_ascii=False, indent=2).encode())


def asset_url(relative: str, version: str) -> str:
    return f"/assets/files/{relative}?v={version}"


class AssetForge:
    """Pause & Forge : arrêt du LLM, VRAM libérée, génération ComfyUI, `POST /free`, relance du LLM."""

    def __init__(self, lifecycle: ProcessLifecycleManager, comfy: ComfyBridge, store: AssetStore,
                 on_character: Callable[[str, dict[str, Any]], None],
                 on_bgm: Callable[[str, dict[str, Any]], None] | None = None):
        self.lifecycle = lifecycle
        self.comfy = comfy
        self.store = store
        self._on_character = on_character  # écrit le manifeste de sprites de l'entité (base de données)
        self._on_bgm = on_bgm  # indexe la boucle forgée (index de session du moteur BGM, M7)
        self.jobs: dict[str, ForgeJob] = {}
        self.current: ForgeJob | None = None

    @property
    def running(self) -> bool:
        return self.current is not None and self.current.status in ("queued", "running")

    def create(self, session_id: str, characters: list[CharacterJob], decors: list[DecorJob],
               bgm: BgmJob | None = None) -> ForgeJob:
        job = ForgeJob(uuid.uuid4().hex[:12], session_id, characters, decors, bgm)
        self.jobs[job.id] = job
        self.current = job
        return job

    async def _step(self, job: ForgeJob, name: str, action: Callable[[], Awaitable[dict[str, Any] | None]]):
        step = ForgeStep(name)
        job.steps.append(step)
        start = time.perf_counter()
        try:
            step.detail = await action() or {}
            step.status = "done"
            return step.detail
        except Exception:
            step.status = "failed"
            raise
        finally:
            step.duration_ms = _ms(start)

    async def run(self, job: ForgeJob) -> ForgeJob:
        """Le statut final n'est publié qu'après la relance du LLM : un client qui voit `succeeded`/`failed`
        peut immédiatement rejouer un tour (verrou relâché dans la foulée, sans point de suspension)."""
        job.status = "running"
        llm_stopped = False
        outcome, error = "succeeded", None
        try:
            await self._step(job, "stop_llm", self.lifecycle.stop)
            llm_stopped = True
            vram = await self._step(job, "wait_vram", self.lifecycle.wait_vram_below)
            if not vram["released"]:
                raise LifecycleError("VRAM_NOT_RELEASED",
                                     f"VRAM still at {vram['used_bytes'] / GB:.2f} Gio after "
                                     f"{vram['waited_ms'] / 1000:.1f} s (threshold {vram['threshold_bytes'] / GB:.1f} Gio)")
            for character in job.characters:
                await self._step(job, f"character:{character.name}", lambda c=character: self._character(job, c))
            for decor in job.decors:
                await self._step(job, f"decor:{decor.cue}", lambda d=decor: self._decor(job, d))
            if job.bgm is not None:
                if job.bgm.checkpoint is None:  # repli gracieux : les autres cibles restent forgées
                    job.steps.append(ForgeStep(f"bgm:{job.bgm.cue}", "skipped", {
                        "reason": "NO_AUDIO_MODEL", "message": "no ACE-Step / Stable Audio checkpoint in ComfyUI"},
                        duration_ms=0.0))
                else:
                    await self._step(job, f"bgm:{job.bgm.cue}", lambda: self._bgm(job, job.bgm))
        except Exception as exc:  # noqa: BLE001 — l'erreur est rapportée dans le job, le LLM est toujours relancé
            logger.exception("forge %s failed", job.id)
            outcome, error = "failed", {"code": getattr(exc, "code", "FORGE_FAILED"), "message": str(exc)}
        finally:
            await self._step(job, "comfy_free", self._free)
            if llm_stopped:
                try:
                    await self._step(job, "relaunch_llm", self.lifecycle.start)
                except Exception as exc:  # noqa: BLE001
                    outcome = "failed"
                    error = error or {"code": getattr(exc, "code", "LLAMA_RELAUNCH_FAILED"), "message": str(exc)}
            job.error, job.finished_at = error, time.time()
            job.status = outcome
        return job

    async def _free(self) -> dict[str, Any]:
        return {"freed": await self.comfy.free()}

    async def _character(self, job: ForgeJob, c: CharacterJob) -> dict[str, Any]:
        width, height = CHARACTER_SIZE
        prefix = f"{job.session_id[:8]}_{c.entity_id[:8]}"
        neutral = EXPRESSION_TAGS["neutre"]
        base_prompt = (f"solo, {c.appearance}, upper body, looking at viewer, {neutral}, "
                       f"{CHROMA}, {QUALITY}")
        raw = await self.comfy.txt2img(base_prompt, width=width, height=height, seed=c.seed, prefix=prefix)
        base = await asyncio.to_thread(cutout_background, raw)
        regions = await asyncio.to_thread(sprite_regions, base)
        source = raw  # source d'inpainting : sortie brute, fond chroma uni
        folder = f"{job.session_id}/{c.entity_id}"
        manifest: dict[str, Any] = {
            "base": asset_url(self.store.write(f"{folder}/base.png", base), job.id),
            "expressions": {}, "outfits": {}, "seed": c.seed, "appearance": c.appearance,
            "generator": {"checkpoint": self.comfy.checkpoint, "job_id": job.id},
        }
        for expression in c.expressions:
            if expression == "neutre":
                image = raw  # la base est neutre : le calque de tête est tiré de la base elle-même
            else:
                tags = EXPRESSION_TAGS.get(expression, expression)
                prompt = (f"solo, {c.appearance}, upper body, looking at viewer, {tags}, "
                          f"{CHROMA}, {QUALITY}")
                image = await self.comfy.inpaint(source, regions.head, prompt, seed=c.seed, denoise=0.6,
                                                 prefix=f"{prefix}_expr")
            layer = await asyncio.to_thread(layer_from, image, regions.head, base)
            path = self.store.write(f"{folder}/expr_{slug(expression)}.png", layer)
            manifest["expressions"][expression] = asset_url(path, job.id)
        for outfit, description in c.outfits.items():
            prompt = (f"solo, {c.appearance}, wearing {description}, upper body, looking at viewer, "
                      f"{CHROMA}, {QUALITY}")
            image = await self.comfy.inpaint(source, regions.body, prompt, seed=c.seed, denoise=0.85,
                                             prefix=f"{prefix}_outfit")
            silhouette = await asyncio.to_thread(cutout_background, image)
            layer = await asyncio.to_thread(layer_from, image, regions.body, silhouette)
            path = self.store.write(f"{folder}/outfit_{slug(outfit)}.png", layer)
            manifest["outfits"][outfit] = asset_url(path, job.id)
        if manifest["outfits"]:
            manifest["default_outfit"] = next(iter(manifest["outfits"]))
        self._on_character(c.entity_id, manifest)
        job.results["entities"][c.entity_id] = manifest
        return {"expressions": list(manifest["expressions"]), "outfits": list(manifest["outfits"])}

    async def _bgm(self, job: ForgeJob, b: BgmJob) -> dict[str, Any]:
        tags = f"{b.tags}, instrumental, seamless loop, no vocals"
        flac = await self.comfy.text_to_music(tags, seconds=b.duration_s, seed=b.seed, checkpoint=b.checkpoint or "",
                                              prefix=f"{job.session_id[:8]}_bgm")
        ogg, duration = await asyncio.to_thread(loop_to_ogg, flac)
        track_id = f"bgm_{slug(b.cue)}"[:80]
        file = f"{track_id}.ogg"
        self.store.write(f"{job.session_id}/bgm/{file}", ogg)
        entry = {"track_id": track_id, "title": b.cue, "file": file, "tags": b.tags,
                 "tension_range": list(b.tension_range), "duration_s": round(duration, 2), "loopable": True,
                 "source": "comfyui_ace_step" if "ace" in (b.checkpoint or "").lower() else "comfyui_audio",
                 "seed": b.seed, "job_id": job.id}
        if self._on_bgm is not None:
            self._on_bgm(job.session_id, entry)
        result = {**entry, "url": f"/assets/files/{job.session_id}/bgm/{file}?v={job.id}", "bytes": len(ogg),
                  "checkpoint": b.checkpoint}
        job.results["bgm"] = result
        return {"track_id": track_id, "duration_s": entry["duration_s"], "bytes": len(ogg)}

    async def _decor(self, job: ForgeJob, d: DecorJob) -> dict[str, Any]:
        width, height = DECOR_SIZE
        prompt = f"scenery, no humans, {d.prompt}, atmospheric, depth of field, {QUALITY}"
        image = await self.comfy.txt2img(prompt, width=width, height=height, seed=d.seed,
                                         prefix=f"{job.session_id[:8]}_decor")
        path = self.store.write(f"{job.session_id}/decors/{slug(d.cue)}.png", image)
        entry = {"url": asset_url(path, job.id), "prompt": d.prompt, "seed": d.seed, "job_id": job.id}
        self.store.register_decor(job.session_id, d.cue, entry)
        job.results["decors"][d.cue] = entry
        return {"url": entry["url"]}
