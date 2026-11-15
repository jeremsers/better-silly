"""Asset Factory & « Pause & Forge » (MM-04).

- `POST /system/pause-and-forge`   : 409 si un nœud est `pending` (Sidecar) ou une session occupée ; 503 si ComfyUI
                                     est injoignable (le LLM n'est alors jamais arrêté) ; sinon 202 + job en tâche de fond.
- `GET  /system/forge[/{job_id}]`  : progression (étapes, durées, résultats) du job courant / d'un job.
- `GET  /system/forge-status`      : disponibilité de ComfyUI et état du processus llama-server.
- `GET  /assets/files/{path}`      : assets générés (PNG), sans traversée de répertoire.
- `GET  /sessions/{id}/decors`     : décors générés de la session, indexés par `new_scene_cue`.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.api.guards import forge_guard
from backend.database import Database
from backend.multimodal.comfy_bridge import (
    EXPRESSION_TAGS,
    AssetForge,
    CharacterJob,
    ComfyUnavailableError,
    DecorJob,
    seed_for,
)
from backend.orchestrator.turn_pipeline import TurnLocks, busy_code

router = APIRouter(tags=["assets"])


class CharacterForge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_id: str
    appearance: str | None = Field(default=None, max_length=600)  # défaut : invariants.appearance
    expressions: list[str] = Field(default_factory=lambda: list(EXPRESSION_TAGS), max_length=12)
    outfits: dict[str, str] = Field(default_factory=dict, max_length=6)  # nom -> description
    seed: int | None = Field(default=None, ge=0)  # défaut : graine dérivée de l'entité (verrouillée)


class DecorForge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cue: str = Field(min_length=1, max_length=300)  # `new_scene_cue` auquel le décor sera associé
    prompt: str | None = Field(default=None, max_length=600)  # défaut : le cue lui-même
    seed: int | None = Field(default=None, ge=0)


class PauseAndForgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    characters: list[CharacterForge] = Field(default_factory=list, max_length=8)
    decors: list[DecorForge] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def _not_empty(self) -> "PauseAndForgeRequest":
        if not self.characters and not self.decors:
            raise ValueError("at least one character or decor is required")
        return self


VISUALS_MODULE = "module_f_visuals"


def _conflict(code: str, message: str, **extra: Any) -> HTTPException:
    return HTTPException(409, detail={"code": code, "message": message, **extra})


@router.post("/system/pause-and-forge", status_code=202)
async def pause_and_forge(payload: PauseAndForgeRequest, request: Request) -> dict[str, Any]:
    db: Database = request.app.state.db
    forge: AssetForge = request.app.state.forge
    locks: TurnLocks = request.app.state.turn_pipeline.locks
    db.get_session(payload.session_id)  # 404 si inconnue
    if not request.app.state.config.routing_matrix.is_enabled(VISUALS_MODULE):
        raise HTTPException(503, detail={"code": "VISUALS_DISABLED", "message": "module_f_visuals is switched off"})

    # 1. Verrou : aucun Sidecar en cours d'écriture (il perdrait son LLM), aucune session occupée.
    forge_guard(request)
    pending = db.list_pending_node_ids()
    if pending:
        raise _conflict("SIDECAR_PENDING", "a sidecar is still writing node state: retry once it has committed",
                        node_ids=pending)
    busy = locks.busy_sessions()
    if busy:
        session_id, owner = next(iter(busy.items()))
        raise _conflict(busy_code(owner), f"session {session_id} busy ({owner})")

    # 2. Validation des cibles.
    characters = []
    for item in payload.characters:
        entity = db.get_entity(item.entity_id)
        if entity.session_id != payload.session_id or entity.deleted_at is not None:
            raise HTTPException(404, detail={"code": "ENTITY_NOT_FOUND",
                                             "message": f"entity {item.entity_id} not active in this session"})
        appearance = (item.appearance or str(entity.invariants.get("appearance") or "")).strip()
        if not appearance:
            raise HTTPException(422, detail={"code": "APPEARANCE_REQUIRED", "message":
                                             f"no visual description for {entity.name} (appearance or "
                                             "invariants.appearance)"})
        characters.append(CharacterJob(entity.id, entity.name, appearance, list(dict.fromkeys(item.expressions)),
                                       item.outfits, item.seed if item.seed is not None else seed_for(entity.id)))
    decors = [DecorJob(d.cue.strip(), (d.prompt or d.cue).strip(),
                       d.seed if d.seed is not None else seed_for(payload.session_id, d.cue)) for d in payload.decors]

    # 3. ComfyUI injoignable : notification claire, le LLM n'est pas touché (le récit continue).
    try:
        comfy = await forge.comfy.health()
    except ComfyUnavailableError as exc:
        raise HTTPException(503, detail={"code": exc.code, "message": str(exc)}) from exc
    if not forge.lifecycle.relaunchable:
        raise HTTPException(503, detail={"code": "LLAMA_RELAUNCH_UNCONFIGURED", "message":
                                         "set LLAMA_SERVER_EXE and LLAMA_MODEL_PATH so llama-server can be relaunched"})

    # 4. Job en arrière-plan, verrou de la session tenu jusqu'à la relance du LLM.
    job = forge.create(payload.session_id, characters, decors)
    acquired = asyncio.Event()

    async def run() -> None:
        async with locks.hold(payload.session_id, "forge"):
            acquired.set()
            await forge.run(job)

    request.app.state.forge_task = asyncio.create_task(run())
    await acquired.wait()
    return {**job.to_dict(), "comfyui": comfy}


@router.get("/system/forge")
def current_forge(request: Request) -> dict[str, Any]:
    forge: AssetForge = request.app.state.forge
    return {"job": forge.current.to_dict() if forge.current else None}


@router.get("/system/forge/{job_id}")
def forge_job(job_id: str, request: Request) -> dict[str, Any]:
    job = request.app.state.forge.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, detail={"code": "FORGE_JOB_NOT_FOUND", "message": f"unknown job {job_id}"})
    return job.to_dict()


@router.get("/system/forge-status")
async def forge_status(request: Request) -> dict[str, Any]:
    forge: AssetForge = request.app.state.forge
    try:
        comfy: dict[str, Any] = {"available": True, **await forge.comfy.health()}
    except ComfyUnavailableError as exc:
        comfy = {"available": False, "message": str(exc)}
    return {"comfyui": comfy, "llama": forge.lifecycle.status(), "running": forge.running,
            "expressions": list(EXPRESSION_TAGS)}


@router.get("/assets/files/{path:path}")
def asset_file(path: str, request: Request) -> FileResponse:
    resolved = request.app.state.forge.store.resolve(path)
    if resolved is None or resolved.suffix.lower() not in (".png", ".webp", ".jpg", ".jpeg"):
        raise HTTPException(404, detail={"code": "ASSET_NOT_FOUND", "message": "asset not found"})
    return FileResponse(resolved, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@router.get("/sessions/{session_id}/decors")
def session_decors(session_id: str, request: Request) -> dict[str, Any]:
    request.app.state.db.get_session(session_id)
    return {"decors": request.app.state.forge.store.decors(session_id)}
