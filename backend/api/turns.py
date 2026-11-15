"""Endpoints de bifurcation du DAG.

- POST /turns/execute               : tour narratif en streaming SSE (ORCH-02)
- POST /nodes/{id}/fork             : ancre de nouvelle branche étiquetée (DAG-02)
- POST /nodes/{id}/edit-sibling     : édition inline => nœud frère, l'original reste immuable (DAG-02)
- POST /turns/multi-roll            : M générations parallèles => M nœuds frères (DAG-03)
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.api.guards import forge_guard, require_unlocked
from backend.database import Database
from backend.models.dag import Node, NodeCreate, NodeState, NodeType
from backend.orchestrator.turn_pipeline import (
    MultiRollFailedError,
    MultiRollRequest,
    SseEvent,
    TurnInProgressError,
    TurnPipeline,
    TurnRequest,
    busy_code,
    carried_scene,
)

router = APIRouter(tags=["turns"])


def format_sse(seq: int, event: SseEvent) -> str:
    return f"id: {seq}\nevent: {event.event}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


@router.post("/turns/execute")
async def execute_turn(payload: TurnRequest, request: Request) -> StreamingResponse:
    db: Database = request.app.state.db
    pipeline: TurnPipeline = request.app.state.turn_pipeline
    forge_guard(request)  # 409 FORGE_RUNNING : LLM arrêté pendant une forge
    parent, _ = require_unlocked(db, payload.parent_node_id)  # 404 / 409 SIDECAR_PENDING
    busy = pipeline.locks.busy(parent.session_id)
    if busy:
        raise HTTPException(409, detail={"code": busy_code(busy), "message": f"session busy ({busy})"})

    async def stream() -> AsyncIterator[str]:
        seq = 0
        async for event in pipeline.run(payload, is_disconnected=request.is_disconnected):
            seq += 1
            yield format_sse(seq, event)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _created(node: Node, state: NodeState | None) -> dict[str, Any]:
    """`state` est None tant que le Sidecar n'a pas commité l'état d'un nœud narratif (`pending`)."""
    return {"node": node.model_dump(mode="json"), "state": state.model_dump(mode="json") if state else None}


class ForkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    branch_label: str = Field(min_length=1, max_length=80)


@router.post("/nodes/{node_id}/fork", status_code=201)
def fork_node(node_id: str, payload: ForkRequest, request: Request) -> dict[str, Any]:
    """« Fork ici » : ancre de branche enfant (state_override, assistant_output = "") portant l'état exact de T."""
    db: Database = request.app.state.db
    source, state = require_unlocked(db, node_id)  # 409 tant que le Sidecar écrit l'état de T
    anchor, anchor_state = db.create_node_with_state(
        NodeCreate(session_id=source.session_id, parent_id=node_id, node_type=NodeType.STATE_OVERRIDE,
                   branch_label=payload.branch_label.strip(), assistant_output="",
                   xray_metadata={"fork": {"source_node_id": node_id}}),
        state.world_state, state.npc_agendas,
        {"mode": "fork", **carried_scene(state.sidecar_metadata)},  # le décor courant suit la branche
    )
    return _created(anchor, anchor_state)


class EditSiblingRequest(BaseModel):
    """Champs omis = repris du nœud d'origine."""

    model_config = ConfigDict(extra="forbid")

    user_input: str | None = None
    assistant_output: str | None = None
    branch_label: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def _at_least_one_edit(self) -> EditSiblingRequest:
        if self.user_input is None and self.assistant_output is None:
            raise ValueError("provide user_input and/or assistant_output")
        return self


def _bad_request(code: str, message: str) -> HTTPException:
    return HTTPException(400, detail={"code": code, "message": message})


@router.post("/nodes/{node_id}/edit-sibling", status_code=201)
async def edit_sibling(node_id: str, payload: EditSiblingRequest, request: Request) -> dict[str, Any]:
    """Édition inline d'un message historique : nouveau nœud frère (même parent), jamais de mutation."""
    db: Database = request.app.state.db
    original = db.get_node(node_id)
    if original.parent_id is None:
        raise _bad_request("ROOT_SIBLING_FORBIDDEN", "Cannot create sibling of unique root node")
    if original.node_type is NodeType.STATE_OVERRIDE:
        raise _bad_request("STATE_OVERRIDE_NOT_EDITABLE", "state_override nodes are edited through the State Editor")
    if original.node_type is NodeType.NPC_INITIATIVE and payload.user_input is not None:
        raise _bad_request("NPC_INITIATIVE_HAS_NO_INPUT", "npc_initiative nodes have no user input to edit")

    user_input = payload.user_input if payload.user_input is not None else original.user_raw_input
    output = payload.assistant_output if payload.assistant_output is not None else original.assistant_output
    if not output.strip():
        raise _bad_request("EMPTY_OUTPUT", "assistant_output must not be empty")
    edited = [f for f, before, after in (("user_input", original.user_raw_input, user_input),
                                          ("assistant_output", original.assistant_output, output)) if before != after]
    if not edited:
        raise _bad_request("NO_CHANGE", "the edit is identical to the original node")

    _, parent_state = require_unlocked(db, original.parent_id)
    pipeline: TurnPipeline = request.app.state.turn_pipeline
    # Une narration modifiée change les faits : l'état du frère est recalculé par le Sidecar (MOD-E1).
    sibling = pipeline.persist_narrative_node(
        NodeCreate(
            session_id=original.session_id, parent_id=original.parent_id, node_type=original.node_type,
            branch_label=payload.branch_label, user_raw_input=user_input,
            # Une saisie réécrite invalide la version sublimée de l'ancienne saisie.
            user_sublimated_text=None if "user_input" in edited else original.user_sublimated_text,
            assistant_output=output,
            xray_metadata={"edited_from": node_id, "edited_fields": edited},
        ),
        parent_state,
    )
    return _created(sibling, db.get_node_state(sibling.node_id))


@router.post("/turns/multi-roll", status_code=201)
async def multi_roll(payload: MultiRollRequest, request: Request) -> dict[str, Any]:
    """M générations parallèles depuis le même nœud ; refusé (409) tant que son état est `pending`."""
    db: Database = request.app.state.db
    pipeline: TurnPipeline = request.app.state.turn_pipeline
    forge_guard(request)
    require_unlocked(db, payload.parent_node_id)
    try:
        return await pipeline.multi_roll(payload)
    except TurnInProgressError as exc:
        raise HTTPException(409, detail={"code": busy_code(exc.owner), "message": str(exc)}) from exc
    except MultiRollFailedError as exc:
        raise HTTPException(502, detail={"code": "ALL_ROLLS_FAILED", "message": str(exc),
                                         "failures": exc.failures}) from exc
