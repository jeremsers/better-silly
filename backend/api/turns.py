"""POST /turns/execute — exécution d'un tour narratif en streaming SSE (ORCH-02)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from backend.database import Database
from backend.orchestrator.turn_pipeline import SseEvent, TurnPipeline, TurnRequest

router = APIRouter(tags=["turns"])


def format_sse(seq: int, event: SseEvent) -> str:
    return f"id: {seq}\nevent: {event.event}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


@router.post("/turns/execute")
async def execute_turn(payload: TurnRequest, request: Request) -> StreamingResponse:
    db: Database = request.app.state.db
    pipeline: TurnPipeline = request.app.state.turn_pipeline
    parent = db.get_node(payload.parent_node_id)  # 404 si inexistant
    if db.get_node_state(parent.node_id) is None:
        raise HTTPException(409, detail={"code": "SIDECAR_PENDING", "message": "parent state not committed yet"})
    if pipeline.locks.get(parent.session_id).locked():
        raise HTTPException(409, detail={"code": "TURN_IN_PROGRESS", "message": "a turn is already running"})

    async def stream() -> AsyncIterator[str]:
        seq = 0
        async for event in pipeline.run(payload, is_disconnected=request.is_disconnected):
            seq += 1
            yield format_sse(seq, event)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
