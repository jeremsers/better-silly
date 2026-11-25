"""Éditeur d'entités & gestionnaire d'agendas (MOD-A1, Module A).

Les définitions (table `entities`) sont distinctes de l'état joué (`node_states`, immuable) : modifier une
définition n'affecte que les futures introductions en scène ; l'état en cours se modifie via le State Editor.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from backend.api.guards import require_unlocked
from backend.database import Database
from backend.models.dag import Entity, EntityCreate, EntityUpdate, NodeCreate, NodeType
from backend.orchestrator.handoff import (
    SCHEMA_VERSION,
    HandoffImportError,
    build_entity_prompt_package,
    entity_package_schema,
    parse_entity_package,
)
from backend.models.contracts import ForgeRequest
from backend.modules.entity_forger import EntityForger, ForgeError
from backend.orchestrator.merge_patch import effective_world_state
from backend.orchestrator.turn_pipeline import carried_scene

router = APIRouter(tags=["entities"])


def _db(request: Request) -> Database:
    return request.app.state.db


class EntityCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity: EntityCreate
    # Nœud depuis lequel faire entrer l'entité en scène (nouveau nœud state_override) ; None = définition seule.
    introduce_at_node_id: str | None = None


class IntroduceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str


def introduce_entity(db: Database, entity: Entity, node_id: str) -> dict[str, Any]:
    """Crée un nœud enfant `state_override` ajoutant l'état initial et les agendas de l'entité."""
    if entity.deleted_at is not None:
        raise HTTPException(409, detail={"code": "ENTITY_ARCHIVED", "message": "archived entities cannot be introduced"})
    node, state = require_unlocked(db, node_id)
    if node.session_id != entity.session_id:
        raise HTTPException(400, detail={"code": "CROSS_SESSION", "message": "node belongs to another session"})
    if entity.id in state.world_state.get("entities", {}):
        raise HTTPException(409, detail={"code": "ALREADY_IN_SCENE", "message": "entity already present at this node"})
    world_state = {**state.world_state,
                   "entities": {**state.world_state.get("entities", {}), entity.id: {**entity.initial_state,
                                                                                    "name": entity.name}}}
    agendas = {**state.npc_agendas, entity.id: entity.initial_agendas}
    child, child_state = db.create_node_with_state(
        NodeCreate(session_id=entity.session_id, parent_id=node_id, node_type=NodeType.STATE_OVERRIDE,
                   assistant_output="", xray_metadata={"entity_introduced": {"entity_id": entity.id,
                                                                            "name": entity.name}}),
        world_state, agendas, {"mode": "manual", "reason": "entity introduced (MOD-A1)"},
    )
    return {"node": child.model_dump(mode="json"), "state": child_state.model_dump(mode="json")}


@router.get("/sessions/{session_id}/entities", response_model=list[Entity])
def list_entities(session_id: str, request: Request, include_deleted: bool = Query(False)) -> list[Entity]:
    db = _db(request)
    db.get_session(session_id)
    return db.list_entities(session_id, include_deleted=include_deleted)


@router.post("/sessions/{session_id}/entities", status_code=201)
def create_entity(session_id: str, payload: EntityCreateRequest, request: Request) -> dict[str, Any]:
    db = _db(request)
    if payload.introduce_at_node_id is not None:
        require_unlocked(db, payload.introduce_at_node_id)  # vérifié avant toute écriture
    entity = db.create_entity(session_id, payload.entity)
    introduced = introduce_entity(db, entity, payload.introduce_at_node_id) if payload.introduce_at_node_id else None
    return {"entity": entity.model_dump(mode="json"), **(introduced or {"node": None, "state": None})}


@router.get("/entities/{entity_id}", response_model=Entity)
def get_entity(entity_id: str, request: Request) -> Entity:
    return _db(request).get_entity(entity_id)


@router.patch("/entities/{entity_id}", response_model=Entity)
def update_entity(entity_id: str, payload: EntityUpdate, request: Request) -> Entity:
    return _db(request).update_entity(entity_id, payload)


@router.post("/entities/{entity_id}/introduce", status_code=201)
def introduce(entity_id: str, payload: IntroduceRequest, request: Request) -> dict[str, Any]:
    db = _db(request)
    return introduce_entity(db, db.get_entity(entity_id), payload.node_id)


@router.delete("/entities/{entity_id}")
def delete_entity(entity_id: str, request: Request) -> dict[str, str]:
    """Soft delete si l'entité est engagée dans des nœuds passés (lisibilité de l'historique), sinon suppression."""
    return {"entity_id": entity_id, "deleted": _db(request).delete_entity(entity_id)}


# --------------------------------------------------------------------------- #
# Hand-off SOTA (MOD-A2)
# --------------------------------------------------------------------------- #
class HandoffExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seed: str = Field(min_length=1, max_length=4000)
    node_id: str | None = None  # inclut l'état effectif de ce nœud comme contexte


class HandoffImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    response_text: str = Field(min_length=1)
    target_entity_id: str | None = None  # met à jour une entité existante au lieu d'en créer une
    introduce_at_node_id: str | None = None


@router.post("/sessions/{session_id}/handoff/export")
def export_prompt_package(session_id: str, payload: HandoffExportRequest, request: Request) -> dict[str, Any]:
    db = _db(request)
    session = db.get_session(session_id)
    world = None
    if payload.node_id:
        state = db.get_node_state(payload.node_id)
        world = effective_world_state(state.world_state) if state else None
    existing = [{"name": e.name, "invariants": e.invariants} for e in db.list_entities(session_id)]
    return {
        "schema_version": SCHEMA_VERSION,
        "schema": entity_package_schema(),
        "package_text": build_entity_prompt_package(payload.seed, session.title, existing, world),
    }


@router.post("/sessions/{session_id}/handoff/import", status_code=201)
def import_prompt_package(session_id: str, payload: HandoffImportRequest, request: Request) -> dict[str, Any]:
    db = _db(request)
    db.get_session(session_id)
    try:
        package = parse_entity_package(payload.response_text)
    except HandoffImportError as exc:
        raise HTTPException(422, detail=exc.to_dict()) from exc
    entity_input = package.to_entity()
    if payload.target_entity_id:
        target = db.get_entity(payload.target_entity_id)
        if target.session_id != session_id:
            raise HTTPException(400, detail={"code": "CROSS_SESSION", "message": "entity belongs to another session"})
        entity = db.update_entity(target.id, EntityUpdate(**entity_input.model_dump(exclude_unset=False)))
    else:
        if payload.introduce_at_node_id:
            require_unlocked(db, payload.introduce_at_node_id)
        entity = db.create_entity(session_id, entity_input)
    introduced = introduce_entity(db, entity, payload.introduce_at_node_id) if payload.introduce_at_node_id else None
    return {"entity": entity.model_dump(mode="json"), "package": package.model_dump(mode="json"),
            **(introduced or {"node": None, "state": None})}


# --------------------------------------------------------------------------- #
# Forgeur d'entités interne (EXT-02)
# --------------------------------------------------------------------------- #
FORGE_HTTP_STATUS = {"FORGE_INVALID": 422, "PITCH_REQUIRED": 422}


@router.post("/entities/forge")
async def forge_entities(payload: ForgeRequest, request: Request) -> dict[str, Any]:
    """Architecte + Critic de forge (1 réparation) ; `apply_immediately` : entités créées et introduites ensemble.

    409 `SIDECAR_PENDING` si le nœud d'introduction n'est pas commité (vérifié avant tout appel LLM, puis à
    l'écriture) ; 422 `FORGE_INVALID` avec les erreurs à clé exacte : rien n'est écrit.
    """
    db = _db(request)
    if payload.apply_immediately and not payload.session_id:
        raise HTTPException(422, detail={"code": "SESSION_REQUIRED", "message": "apply_immediately needs a session_id"})
    existing: list[str] = []
    world: dict[str, Any] = {}
    node_id = None
    if payload.session_id:
        session = db.get_session(payload.session_id)
        existing = [e.name for e in db.list_entities(payload.session_id)]
        node_id = payload.node_id or session.root_node_id
        if node_id is not None:
            if payload.apply_immediately:
                _, state = require_unlocked(db, node_id)
            else:
                state = db.get_node_state(node_id)
            world = effective_world_state(state.world_state) if state else {}
    forger: EntityForger = request.app.state.entity_forger
    try:
        result = await forger.forge(payload, existing, world)
    except ForgeError as exc:
        raise HTTPException(FORGE_HTTP_STATUS.get(exc.code, 502), detail={
            "code": exc.code, "message": exc.message, "errors": exc.errors, "attempts": exc.attempts}) from exc
    applied = None
    if payload.apply_immediately:
        assert payload.session_id is not None and node_id is not None
        _, state = require_unlocked(db, node_id)
        entities, node, new_state = db.create_and_introduce_entities(
            payload.session_id, result.entities, node_id,
            {"entity_forge": {"pitch": payload.pitch, "tone": payload.tone, "entities": [e.name for e in result.entities],
                              "opening_scene": result.package.opening_scene, "attempts": result.attempts}},
            {"mode": "manual", "reason": "entity forge (EXT-02)", **carried_scene(state.sidecar_metadata)},
        )
        applied = {"entities": [e.model_dump(mode="json") for e in entities], "node": node.model_dump(mode="json"),
                   "state": new_state.model_dump(mode="json")}
    return {"package": result.package.model_dump(mode="json"),
            "entities": [e.model_dump(mode="json") for e in result.entities],
            "attempts": result.attempts, "applied": applied}
