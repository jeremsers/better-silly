"""Endpoints sessions & lignée DAG (CORE-02)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError

from backend.config import ConfigManager, RoutingMatrixConfig
from backend.database import Database
from backend.models.dag import Session, SessionBootstrap, SessionCreate, SessionTree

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


@router.get("/sessions/{session_id}/tree", response_model=SessionTree)
def get_session_tree(session_id: str, request: Request) -> SessionTree:
    """Projection légère du DAG (DAG-01) : 80 caractères d'extrait, aucun JSON d'état ou X-Ray."""
    db = _db(request)
    nodes = db.get_tree(session_id)
    root = next((n.node_id for n in nodes if n.parent_id is None), None)
    return SessionTree(session_id=session_id, root_node_id=root, node_count=len(nodes),
                       has_pending=any(n.actions_locked for n in nodes), nodes=nodes)


@router.get("/nodes/{node_id}/ancestors")
def get_ancestors(node_id: str, request: Request) -> dict:
    return {"node_id": node_id, "ancestor_ids": _db(request).get_ancestor_ids(node_id)}
