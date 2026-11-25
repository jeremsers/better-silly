"""Point d'entrée FastAPI — `uvicorn backend.main:app`."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend import __version__
from backend.api import assets, audio, backup, civilization, config as config_api, dag_tools, entities, modules, nodes, sessions, turns
from backend.config import ConfigError, ConfigManager, Settings
from backend.connectors.cloud_openai import CloudOpenAIConnector
from backend.connectors.llama_cpp import LlamaCppConnector
from backend.database import (
    Database,
    DatabaseError,
    EntityArchivedError,
    InvalidStateTransitionError,
    NotFoundError,
)
from backend.memory.memory_store import MemoryStore, OnnxEmbedder
from backend.modules.sidecar import SidecarRunner
from backend.models.dag import EntityUpdate
from backend.multimodal.bgm_engine import BgmEngine
from backend.multimodal.sfx_engine import SfxEngine
from backend.multimodal.comfy_bridge import AssetForge, AssetStore, ComfyBridge, ProcessLifecycleManager
from backend.multimodal.tts_engine import KokoroSynthesizer, TtsEngine
from backend.modules.sublimator import Sublimator
from backend.modules.entity_forger import EntityForger
from backend.orchestrator.prompt_builder import PromptBudgetError, PromptBuilder
from backend.orchestrator.tokens import LlamaServerTokenCounter
from backend.orchestrator.turn_pipeline import TurnLocks, TurnPipeline
from backend.router.provider_router import ProviderRouter

logger = logging.getLogger("orchestrator")


async def _watch_config(manager: ConfigManager) -> None:
    """Hot-reload passif : surveille routing_matrix.json et .env (mtime)."""
    while True:
        interval = manager.settings.config_watch_interval_s
        await asyncio.sleep(interval if interval > 0 else 5.0)
        if interval <= 0:
            continue
        with contextlib.suppress(ConfigError):  # déjà journalisé ; config précédente conservée
            manager.reload_if_changed()


def _init_memory(settings: Settings) -> MemoryStore | None:
    """Mémoire RAG (bge-m3 CPU). Absente => RAG désactivé, le reste du moteur fonctionne."""
    model_dir = settings.bge_m3_model_dir
    if not (model_dir / "model.onnx").is_file():
        logger.warning("bge-m3 ONNX model not found in %s — RAG memory disabled", model_dir)
        return None
    return MemoryStore(settings.lancedb_path, OnnxEmbedder(model_dir))


def _init_tts(manager: ConfigManager) -> TtsEngine | None:
    """TTS CPU (Kokoro). Modèle absent => TTS indisponible, le récit continue.

    Le moteur est chargé même si `module_f_tts` est coupé : l'interrupteur (MVP-01) se rallume à chaud.
    """
    settings = manager.settings
    if "module_f_tts" not in manager.routing_matrix.modules:
        logger.warning("module_f_tts absent from routing matrix — TTS disabled")
        return None
    if not (settings.tts_model_path.is_file() and settings.tts_voices_path.is_file()):
        logger.warning("Kokoro model not found (%s) — TTS disabled", settings.tts_model_path)
        return None
    synthesizer = KokoroSynthesizer(settings.tts_model_path, settings.tts_voices_path, settings.tts_threads)
    return TtsEngine(synthesizer, settings.tts_cache_dir, settings.tts_lang)


async def _autostart_llama(lifecycle: ProcessLifecycleManager) -> None:
    """Démarrage piloté par le backend ; un serveur déjà à l'écoute sur le port est adopté tel quel."""
    if lifecycle.status()["pid"] is None and lifecycle.external_pid() is not None:
        logger.info("llama-server already listening on port %s: adopted, not relaunched", lifecycle.port)
        return
    try:
        info = await lifecycle.start()
        logger.info("llama-server ready (pid %s) in %.1f s", info["pid"], info["ready_ms"] / 1000)
    except Exception as exc:  # noqa: BLE001 — le backend démarre quand même (repli Cloud possible)
        logger.error("llama-server autostart failed: %s", exc)


def create_app(config_manager: ConfigManager | None = None, env_file: Path | str | None = ".env",
               transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    """`transport` permet d'injecter un transport HTTP simulé (tests) pour llama-server et le Cloud."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        manager = config_manager or ConfigManager(env_file=env_file)
        logging.basicConfig(level=manager.settings.log_level.upper())
        app.state.config = manager
        app.state.db = Database(manager.settings.database_path).initialize()
        app.state.memory = _init_memory(manager.settings)
        app.state.tts = _init_tts(manager)
        # M7 : résolution BGM sur l'instance bge-m3 CPU du RAG (0 Mo VRAM) ; sans bge-m3, silence.
        app.state.bgm = BgmEngine(lambda: manager.settings.assets_dir,
                                  app.state.memory.embedder if app.state.memory is not None else None,
                                  lambda: manager.settings)
        # EXT-01 : bruitages résolus sur la même instance bge-m3 CPU (0 Mo VRAM) ; sans bge-m3, lexical seul.
        app.state.sfx = SfxEngine(lambda: manager.settings.sfx_dir,
                                  app.state.memory.embedder if app.state.memory is not None else None,
                                  min_score=lambda: manager.settings.sfx_min_score,
                                  cooldown_s=lambda: manager.settings.sfx_cooldown_s)
        http_client = httpx.AsyncClient(transport=transport)
        settings = lambda: manager.settings  # noqa: E731 — résolu à chaque appel (hot-reload)
        llama = LlamaCppConnector(http_client, settings)
        app.state.router = ProviderRouter(manager, llama, CloudOpenAIConnector(http_client, settings))
        app.state.token_counter = LlamaServerTokenCounter(llama)
        app.state.prompt_builder = PromptBuilder(app.state.db, app.state.token_counter, settings, app.state.memory)
        locks = TurnLocks()
        app.state.sublimator = Sublimator(app.state.router, app.state.prompt_builder, manager)
        app.state.entity_forger = EntityForger(app.state.router)  # EXT-02 : forge interne (slot 0)
        app.state.sidecar = SidecarRunner(app.state.db, app.state.router, app.state.prompt_builder, manager, locks,
                                          app.state.memory, app.state.bgm)
        app.state.turn_pipeline = TurnPipeline(
            app.state.db, app.state.router, app.state.prompt_builder, manager, locks, app.state.sidecar,
            sfx=app.state.sfx,
        )
        # MM-04 : cycle de vie de llama-server et Asset Factory (ComfyUI)
        router = app.state.router

        def on_llama_ready() -> None:  # relance : template de chat oublié, disjoncteur local réarmé
            llama.reset_template()
            router.breakers.reset("local_llama_server")

        lifecycle = ProcessLifecycleManager(settings, http_client, on_ready=on_llama_ready)
        db = app.state.db
        app.state.forge = AssetForge(
            lifecycle, ComfyBridge(http_client, settings), AssetStore(manager.settings.assets_dir),
            on_character=lambda entity_id, manifest: db.update_entity(entity_id, EntityUpdate(sprite_manifest=manifest)),
            on_bgm=lambda session_id, entry: app.state.bgm.register_session_track(session_id, entry),
        )
        if manager.settings.llama_server_autostart:
            await _autostart_llama(lifecycle)
        recovered = app.state.sidecar.recover_pending()
        if recovered:
            logger.warning("relaunching sidecar for %d node(s) left pending", len(recovered))
        watcher = asyncio.create_task(_watch_config(manager))
        try:
            yield
        finally:
            watcher.cancel()
            app.state.sidecar.cancel_all()  # nœuds laissés `pending` : relancés au prochain démarrage
            with contextlib.suppress(asyncio.CancelledError):
                await watcher
            await app.state.sidecar.drain()
            forge_task = getattr(app.state, "forge_task", None)
            if forge_task is not None and not forge_task.done():
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await asyncio.wait_for(forge_task, timeout=30.0)  # relance du LLM incluse
            await lifecycle.shutdown()
            await http_client.aclose()

    app = FastAPI(title="Narrative Orchestrator", version=__version__, lifespan=lifespan)
    for api in (sessions, assets, audio, backup, civilization, config_api, dag_tools, entities, modules, nodes, turns):
        app.include_router(api.router)

    @app.exception_handler(PromptBudgetError)
    async def prompt_budget_handler(request: Request, exc: PromptBudgetError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": {"code": "PROMPT_BUDGET_EXCEEDED", "message": str(exc)}})

    @app.exception_handler(DatabaseError)
    async def database_error_handler(request: Request, exc: DatabaseError) -> JSONResponse:
        if isinstance(exc, NotFoundError):
            status = 404
        elif isinstance(exc, (InvalidStateTransitionError, EntityArchivedError)):
            status = 409
        else:
            status = 500
        return JSONResponse(status_code=status, content={"error": {"code": exc.code, "message": str(exc)}})

    @app.get("/health")
    async def health(request: Request) -> dict:
        manager: ConfigManager = request.app.state.config
        return {
            "status": "ok",
            "version": __version__,
            "config_version": manager.version,
            "config_loaded_at": manager.snapshot.loaded_at.isoformat(),
            "modules": sorted(manager.routing_matrix.modules),
            "modules_enabled": sorted(m for m, r in manager.routing_matrix.modules.items() if r.enabled),
            "rag_memory": "enabled" if request.app.state.memory is not None else "disabled",
            "tts": "enabled" if request.app.state.tts is not None else "disabled",
            "llama_process": request.app.state.forge.lifecycle.status(),
        }

    @app.post("/config/reload")
    async def reload_config(request: Request):
        manager: ConfigManager = request.app.state.config
        try:
            result = manager.reload()
        except ConfigError as exc:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "error": exc.to_dict(), "active_config_version": manager.version},
            )
        return {
            "status": "reloaded",
            "changed": result.changed,
            "previous_version": result.previous_version,
            "config_version": result.version,
            "reload_ms": round(result.reload_ms, 3),
            "modules": sorted(manager.routing_matrix.modules),
        }

    return app


app = create_app()
