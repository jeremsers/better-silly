"""Lecture des nœuds pour l'UI : détail + état (X-Ray), lignée (fil central), enfants (navigation)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from backend.api.audio import node_bgm
from backend.modules.choices import node_choices
from backend.database import Database
from backend.models.dag import Node, NodeCreate, NodeState, NodeType, Session
from backend.orchestrator.merge_patch import apply_merge_patch, assert_list_free
from backend.orchestrator.turn_pipeline import carried_scene

router = APIRouter(tags=["nodes"])


def _db(request: Request) -> Database:
    return request.app.state.db


@router.get("/sessions", response_model=list[Session])
def list_sessions(request: Request) -> list[Session]:
    return _db(request).list_sessions()


@router.get("/nodes/{node_id}")
def get_node(node_id: str, request: Request) -> dict:
    db = _db(request)
    node = db.get_node(node_id)
    state: NodeState | None = db.get_node_state(node_id)
    # M7 : la musique du nœud suit la navigation (Quick-Load) — persistée, sinon résolue à la volée.
    return {"node": node.model_dump(mode="json"), "state": state.model_dump(mode="json") if state else None,
            "bgm": node_bgm(request, node_id), "memory": _memory_view(node, state),
            "choices": node_choices(db, node_id)}  # UI-01 (M9) : mode « Flemme », persistés sinon repli


def _memory_view(node: Node, state: NodeState | None) -> dict[str, Any]:
    """Télémétrie épistémique du nœud pour l'X-Ray (M8) : trace RAG du tour, témoins indexés, consolidation."""
    metadata = state.sidecar_metadata if state else {}
    indexed = metadata.get("memory") or {}
    return {"rag_trace": node.rag_trace, "indexed": {k: v for k, v in indexed.items() if k != "defrag"} or None,
            "epistemic": metadata.get("epistemic"), "consolidation": indexed.get("defrag")}


def _stage_projection(node: Node) -> Node:
    """X-Ray allégé : seules les indications scéniques (`stage_cue`) sont conservées.

    Le Stage (MM-03) reconstruit la distribution des personnages à partir des `stage_cue` de toute la lignée ;
    prompts, brouillons et audits restent réservés à `GET /nodes/{id}`.
    """
    events = node.xray_metadata.get("events") or []
    cues = [e for e in events if isinstance(e, dict) and e.get("event") == "stage_cue"]
    return node.model_copy(update={"xray_metadata": {"events": cues} if cues else {}, "rag_trace": {}})


@router.get("/nodes/{node_id}/lineage", response_model=list[Node])
def get_lineage(node_id: str, request: Request) -> list[Node]:
    """Nœuds de la racine au nœud demandé, X-Ray réduit aux indications scéniques (allégé pour le fil)."""
    return [_stage_projection(n) for n in _db(request).get_lineage(node_id)]


@router.get("/nodes/{node_id}/children", response_model=list[Node])
def get_children(node_id: str, request: Request) -> list[Node]:
    return [n.model_copy(update={"xray_metadata": {}, "rag_trace": {}}) for n in _db(request).get_children(node_id)]


class StateOverrideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Merge patch (RFC 7396) par entity_id, appliqué à world_state.entities_overrides.
    # `null` sur une clé = retour à la valeur initiale de l'entité.
    entities_overrides: dict[str, dict[str, Any] | None]
    branch_label: str | None = None


def _unprocessable(code: str, message: str) -> HTTPException:
    return HTTPException(422, detail={"code": code, "message": message})


@router.post("/nodes/{node_id}/state-override", status_code=201)
def create_state_override(node_id: str, payload: StateOverrideRequest, request: Request) -> dict:
    """Édition manuelle X-Ray (UI-02) : crée un nœud enfant `state_override` (assistant_output = "")."""
    db = _db(request)
    parent = db.get_node(node_id)
    state = db.get_node_state(node_id)
    if state is None:
        raise HTTPException(409, detail={"code": "SIDECAR_PENDING", "message": "parent state not committed yet"})
    if not payload.entities_overrides:
        raise _unprocessable("EMPTY_OVERRIDE", "no entity override to apply")
    unknown = sorted(set(payload.entities_overrides) - set(state.world_state.get("entities", {})))
    if unknown:
        raise _unprocessable("UNKNOWN_ENTITY", f"unknown entity ids: {', '.join(unknown)}")
    try:
        assert_list_free(payload.entities_overrides, "entities_overrides")
    except ValueError as exc:
        raise _unprocessable("MUTABLE_ARRAY_FORBIDDEN", str(exc)) from exc

    merged = apply_merge_patch(state.world_state.get("entities_overrides", {}), payload.entities_overrides)
    world_state = {**state.world_state, "entities_overrides": {k: v for k, v in merged.items() if v}}
    node, new_state = db.create_node_with_state(
        NodeCreate(
            session_id=parent.session_id, parent_id=node_id, node_type=NodeType.STATE_OVERRIDE,
            branch_label=payload.branch_label, assistant_output="",
            xray_metadata={"state_override": {"patch": payload.entities_overrides}},
        ),
        world_state, state.npc_agendas,
        {"mode": "state_override", **carried_scene(state.sidecar_metadata)},  # décor courant conservé
    )
    return {"node": node.model_dump(mode="json"), "state": new_state.model_dump(mode="json")}
