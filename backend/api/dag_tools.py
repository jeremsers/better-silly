"""Outils DAG (DAG-04) : comparateur de branches (State Diff) et méta-extraction (meta_pins)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.database import Database
from backend.models.dag import MetaPin
from backend.orchestrator.merge_patch import effective_world_state
from backend.orchestrator.state_diff import json_diff, summarize

router = APIRouter(tags=["dag-tools"])


def _db(request: Request) -> Database:
    return request.app.state.db


@router.get("/nodes/diff")
def diff_nodes(request: Request, node_a: str = Query(...), node_b: str = Query(...)) -> dict[str, Any]:
    """Diff de l'état effectif (World State + agendas) entre deux nœuds quelconques du DAG."""
    db = _db(request)
    nodes = {node_id: db.get_node(node_id) for node_id in (node_a, node_b)}  # 404 si inconnu
    if nodes[node_a].session_id != nodes[node_b].session_id:
        raise HTTPException(400, detail={"code": "CROSS_SESSION_DIFF", "message": "nodes belong to different sessions"})
    states = {node_id: db.get_node_state(node_id) for node_id in (node_a, node_b)}
    pending = [node_id for node_id, state in states.items() if state is None]
    if pending:
        raise HTTPException(409, detail={"code": "STATE_NOT_READY", "message": "sidecar still writing state",
                                         "node_ids": pending})
    a, b = states[node_a], states[node_b]
    assert a is not None and b is not None
    world = json_diff(effective_world_state(a.world_state), effective_world_state(b.world_state))
    agendas = json_diff(a.npc_agendas, b.npc_agendas)

    lineage_a = db.get_ancestor_ids(node_a)
    ancestors_b = set(db.get_ancestor_ids(node_b))
    common = next((node_id for node_id in reversed(lineage_a) if node_id in ancestors_b), None)
    return {
        "node_a": node_a,
        "node_b": node_b,
        "common_ancestor_id": common,
        "world_state": world,
        "npc_agendas": agendas,
        "summary": summarize(world + agendas),
    }


class MetaPinCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_node_id: str
    extracted_fact: str = Field(min_length=1, max_length=2000)
    is_active_in_prompt: bool = True


class MetaPinUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    extracted_fact: str | None = Field(default=None, min_length=1, max_length=2000)
    is_active_in_prompt: bool | None = None

    @model_validator(mode="after")
    def _not_empty(self) -> MetaPinUpdate:
        if self.extracted_fact is None and self.is_active_in_prompt is None:
            raise ValueError("provide extracted_fact and/or is_active_in_prompt")
        return self


@router.post("/meta-pins", status_code=201, response_model=MetaPin)
def create_meta_pin(payload: MetaPinCreate, request: Request) -> MetaPin:
    """Épingle un fait découvert dans une branche ; injecté dans le Bloc 3 de toutes les branches de la session."""
    return _db(request).create_meta_pin(payload.source_node_id, payload.extracted_fact.strip(),
                                        payload.is_active_in_prompt)


@router.get("/sessions/{session_id}/meta-pins", response_model=list[MetaPin])
def list_meta_pins(session_id: str, request: Request) -> list[MetaPin]:
    db = _db(request)
    db.get_session(session_id)
    return db.list_meta_pins(session_id)


@router.patch("/meta-pins/{pin_id}", response_model=MetaPin)
def update_meta_pin(pin_id: str, payload: MetaPinUpdate, request: Request) -> MetaPin:
    fact = payload.extracted_fact.strip() if payload.extracted_fact is not None else None
    return _db(request).update_meta_pin(pin_id, extracted_fact=fact, active=payload.is_active_in_prompt)


@router.delete("/meta-pins/{pin_id}", status_code=204)
def delete_meta_pin(pin_id: str, request: Request) -> Response:
    _db(request).delete_meta_pin(pin_id)
    return Response(status_code=204)
