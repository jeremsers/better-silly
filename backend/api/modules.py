"""Endpoints des modules ponctuels — Sublimateur de Prompt (MOD-B1)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from backend.api.guards import require_unlocked
from backend.modules.sublimator import Sublimator

router = APIRouter(tags=["modules"])


class SublimateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_node_id: str
    user_input: str = Field(min_length=1, max_length=2000)


@router.post("/modules/sublimate")
async def sublimate(payload: SublimateRequest, request: Request) -> dict[str, Any]:
    """Prévisualisation : rien n'est persisté. Le joueur relit, édite ou rejette avant d'envoyer son tour."""
    require_unlocked(request.app.state.db, payload.parent_node_id)
    sublimator: Sublimator = request.app.state.sublimator
    return asdict(await sublimator.sublimate(payload.parent_node_id, payload.user_input.strip()))
