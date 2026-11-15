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
from backend.api import dag_tools, entities, modules, nodes, sessions, turns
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
from backend.modules.sublimator import Sublimator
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
        http_client = httpx.AsyncClient(transport=transport)
        settings = lambda: manager.settings  # noqa: E731 — résolu à chaque appel (hot-reload)
        llama = LlamaCppConnector(http_client, settings)
        app.state.router = ProviderRouter(manager, llama, CloudOpenAIConnector(http_client, settings))
        app.state.token_counter = LlamaServerTokenCounter(llama)
        app.state.prompt_builder = PromptBuilder(app.state.db, app.state.token_counter, settings, app.state.memory)
        locks = TurnLocks()
        app.state.sublimator = Sublimator(app.state.router, app.state.prompt_builder, manager)
        app.state.sidecar = SidecarRunner(app.state.db, app.state.router, app.state.prompt_builder, manager, locks,
                                          app.state.memory)
        app.state.turn_pipeline = TurnPipeline(
            app.state.db, app.state.router, app.state.prompt_builder, manager, locks, app.state.sidecar
        )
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
            await http_client.aclose()

    app = FastAPI(title="Narrative Orchestrator", version=__version__, lifespan=lifespan)
    for api in (sessions, dag_tools, entities, modules, nodes, turns):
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
            "rag_memory": "enabled" if request.app.state.memory is not None else "disabled",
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
