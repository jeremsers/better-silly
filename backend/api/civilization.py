"""Endpoint FastAPI de genèse civilisationnelle (`POST /sessions/{session_id}/civilization/generate`) — CIV-01.1 / CIV-01.3.

Exécute les Passes 1 + 2 + 3 + pré-seeding décors (`CIV-01.4`), persiste l'état dans un nouveau
nœud immuable `state_override` (P53) et indexe les chroniques historiques dans LanceDB (`MemoryStore`).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from backend.civilization.landing_pass import run_full_civilization_genesis
from backend.cognitive.models import SimulationHyperparams
from backend.database import Database
from backend.models.dag import NodeCreate, NodeType

router = APIRouter(tags=["civilization"])


class CivilizationGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    founding_phrase: str = Field(min_length=3, max_length=400)
    seed: int = Field(default=2026)
    population_size: int = Field(default=28, ge=24, le=32)
    parent_node_id: str | None = None
    hyperparams: dict[str, Any] | None = None
    index_chronicles: bool = True


@router.post("/sessions/{session_id}/civilization/generate", status_code=201)
async def generate_civilization(
    session_id: str,
    payload: CivilizationGenerateRequest,
    request: Request,
) -> dict[str, Any]:
    """Lance la genèse complète (Passes 1 + 2 + 3 + Forge pré-seedée) sur CPU (0 Mo VRAM supp.)."""
    db: Database = request.app.state.db
    session = db.get_session(session_id)
    parent_id = payload.parent_node_id or session.root_node_id
    if not parent_id:
        raise HTTPException(status_code=409, detail={"code": "NO_ROOT_NODE", "message": "Session has no root node"})

    parent_state = db.get_node_state(parent_id)
    if parent_state is None:
        raise HTTPException(status_code=409, detail={"code": "PARENT_STATE_MISSING", "message": "Parent node state missing"})

    hp = SimulationHyperparams.model_validate(payload.hyperparams) if payload.hyperparams else SimulationHyperparams()

    # Prépare d'abord le bundle complet (Passes 1 + 2 + 3 + Pré-seeding)
    bundle = await run_full_civilization_genesis(
        payload.founding_phrase,
        payload.seed,
        hp=hp,
        population_size=payload.population_size,
    )

    # Persiste immuablement sur un nouveau nœud enfant `state_override` (P53 : aucune mutation du nœud parent)
    next_world_state = {
        **parent_state.world_state,
        "world_tensor": {
            "seed": bundle.seed,
            "founding_phrase": bundle.founding_phrase,
            "poles": [p.model_dump(mode="json") for p in bundle.macro.poles],
            "factions": [f.model_dump(mode="json") for f in bundle.macro.factions],
            "territories": [t.model_dump(mode="json") for t in bundle.simulation.territory_states],
            "hyperparams_hash": bundle.macro.hyperparams_hash,
        },
        "civilization_registry": [e.model_dump(mode="json") for e in bundle.landing.civilization_registry],
        "opening_entities": [e.model_dump(mode="json") for e in bundle.landing.opening_entities],
        "chronicle_events": [c.model_dump(mode="json") for c in bundle.landing.chronicles],
        "location_seeds": bundle.location_seeds,
        "landing_territory": {
            "territory_id": bundle.landing.landing_territory_id,
            "territory_name": bundle.landing.landing_territory_name,
            "opening_scene_summary": bundle.landing.opening_scene_summary,
        },
        "civilization_metrics": bundle.simulation.metrics,
        "determinism_sha256": bundle.simulation.determinism_sha256,
    }

    node, new_state = db.create_node_with_state(
        NodeCreate(
            session_id=session_id,
            parent_id=parent_id,
            node_type=NodeType.STATE_OVERRIDE,
            branch_label="civilization_genesis",
            assistant_output="",
            xray_metadata={
                "civilization_genesis": {
                    "seed": bundle.seed,
                    "determinism_sha256": bundle.simulation.determinism_sha256,
                    "pass_progress": bundle.pass_progress,
                    "total_llm_calls": bundle.total_llm_calls,
                }
            },
        ),
        next_world_state,
        parent_state.npc_agendas,
        {"mode": "civilization_genesis", "chronicles_count": len(bundle.landing.chronicles)},
    )

    indexed_ids: list[str] = []
    memory_store = getattr(request.app.state, "memory", None)
    if payload.index_chronicles and memory_store is not None and bundle.landing.chronicles:
        from backend.civilization.chronicle_extractor import ChronicleExtractor

        indexed_ids = ChronicleExtractor().index_in_memory_store(
            memory_store,
            session_id=session_id,
            node_id=node.node_id,
            chronicles=bundle.landing.chronicles,
        )

    return {
        "session_id": session_id,
        "node_id": node.node_id,
        "seed": bundle.seed,
        "determinism_sha256": bundle.simulation.determinism_sha256,
        "total_llm_calls": bundle.total_llm_calls,
        "pass_progress": bundle.pass_progress,
        "indexed_chronicle_ids": indexed_ids,
        "landing_territory": next_world_state["landing_territory"],
        "opening_entities_count": len(bundle.landing.opening_entities),
        "dormant_registry_count": len(bundle.landing.civilization_registry),
        "chronicles_count": len(bundle.landing.chronicles),
        "location_seeds_count": len(bundle.location_seeds),
        "metrics": bundle.simulation.metrics,
    }
