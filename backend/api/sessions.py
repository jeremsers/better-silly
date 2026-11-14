"""Endpoints sessions & lignée DAG (CORE-02)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError

from backend.config import ConfigManager, RoutingMatrixConfig
from backend.database import Database
from backend.models.dag import Session, SessionBootstrap, SessionCreate

router = APIRouter(tags=["sessions"])


def _db(request: Request) -> Database:
    return request.app.state.db


@router.post("/sessions", status_code=201, response_model=SessionBootstrap)
def create_session(payload: SessionCreate, request: Request) -> SessionBootstrap:
    if payload.routing_config is None:
        manager: ConfigManager = request.app.state.config
        routing_config = manager.routing_matrix.model_dump(mode="json")
    else:
        try:
            routing_config = RoutingMatrixConfig.model_validate(payload.routing_config).model_dump(mode="json")
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors(include_url=False)) from exc
    return _db(request).create_session(payload, routing_config)


@router.get("/sessions/{session_id}", response_model=Session)
def get_session(session_id: str, request: Request) -> Session:
    return _db(request).get_session(session_id)


@router.get("/nodes/{node_id}/ancestors")
def get_ancestors(node_id: str, request: Request) -> dict:
    return {"node_id": node_id, "ancestor_ids": _db(request).get_ancestor_ids(node_id)}
