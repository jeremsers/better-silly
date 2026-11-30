"""Endpoint FastAPI de genèse civilisationnelle (`POST /sessions/{session_id}/civilization/generate`) — CIV-01.1 / CIV-01.3.

Exécute les Passes 1 + 2 + 3 + pré-seeding décors (`CIV-01.4`), persiste l'état dans un nouveau
nœud immuable `state_override` (P53) et indexe les chroniques historiques dans LanceDB (`MemoryStore`).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from apps.rpg_engine.civilization.landing_pass import run_full_civilization_genesis
from packages.memory_topology.embedding_bridge import MockEmbeddingProvider
from packages.cognitive_core.low_input import generate_weighted_choices, refine_player_input_once
from packages.schemas.cognitive import EntityCognitiveState, SimulationHyperparams
from backend.database import Database
from apps.rpg_engine.forge.location_seeder import LocationSeedCard
from apps.rpg_engine.forge.situated_resolver import SituatedForgeResolver
from packages.memory_topology.lazy_hydrator import LazyHydrator, materialize_into_world_state
from packages.schemas.dag import NodeCreate, NodeType
from apps.rpg_engine.multimodal.sfx_dispatcher import StrictSfxDispatcher

router = APIRouter(tags=["civilization"])


class MaterializeNpcRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_id: str = Field(min_length=1)
    parent_node_id: str | None = None
    seed: int = 42


class ForgeResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: str = Field(min_length=1)
    node_id: str | None = None
    active_npcs: list[str] = Field(default_factory=list)
    active_wikilinks: list[str] = Field(default_factory=list)
    siege_active: bool = False
    damage_level: float = Field(default=0.0, ge=0.0, le=1.0)
    controlling_faction: str | None = None


class LowInputChoicesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str | None = None
    entity_id: str | None = None
    scene_context: str = ""
    active_subspace_coords: list[str] = Field(default_factory=list)
    seed: int = 42


class RefineInputRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=1000)
    scene_cue: str = ""
    active_npc_name: str = ""


class SfxDispatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cue: str = Field(min_length=1, max_length=120)
    distance: float = Field(default=0.2, ge=0.0, le=1.0)
    intensity: float = Field(default=0.7, ge=0.05, le=1.0)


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
        from apps.rpg_engine.civilization.chronicle_extractor import ChronicleExtractor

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


@router.post("/sessions/{session_id}/civilization/materialize", status_code=201)
async def materialize_dormant_npc(
    session_id: str,
    payload: MaterializeNpcRequest,
    request: Request,
) -> dict[str, Any]:
    """LAZY-01.3 / UI-02.2 : Promeut un PNJ dormant du registre sur un nouveau nœud immuable (`P53`)."""
    db: Database = request.app.state.db
    session = db.get_session(session_id)
    parent_id = payload.parent_node_id or session.root_node_id
    if not parent_id:
        raise HTTPException(status_code=409, detail={"code": "NO_ROOT_NODE", "message": "Session has no root node"})
    parent_state = db.get_node_state(parent_id)
    if parent_state is None:
        raise HTTPException(status_code=409, detail={"code": "PARENT_STATE_MISSING", "message": "Parent state missing"})

    registry_raw = parent_state.world_state.get("civilization_registry") or []
    target_dict = next((e for e in registry_raw if isinstance(e, dict) and e.get("entity_id") == payload.entity_id), None)
    if target_dict is None:
        raise HTTPException(status_code=404, detail={"code": "NPC_NOT_IN_REGISTRY", "message": f"Unknown NPC {payload.entity_id}"})

    target_entity = EntityCognitiveState.model_validate(target_dict)
    hydrator = LazyHydrator()
    mat_res, _ = await hydrator.materialize_entity(
        target_entity,
        embedder=MockEmbeddingProvider(),
        seed=payload.seed,
    )
    next_ws = materialize_into_world_state(parent_state.world_state, mat_res.entity)
    node, _ = db.create_node_with_state(
        NodeCreate(
            session_id=session_id,
            parent_id=parent_id,
            node_type=NodeType.STATE_OVERRIDE,
            branch_label=f"materialize_{payload.entity_id}",
            assistant_output="",
            xray_metadata={
                "entity_introduced": {"entity_id": mat_res.entity.entity_id, "name": mat_res.entity.name},
                "lazy_materialization": {
                    "elapsed_ms": mat_res.elapsed_ms,
                    "embedded_axis_count": mat_res.embedded_axis_count,
                },
            },
        ),
        next_ws,
        parent_state.npc_agendas,
        {"mode": "lazy_materialization", "entity_id": mat_res.entity.entity_id},
    )
    return {
        "session_id": session_id,
        "node_id": node.node_id,
        "entity": mat_res.entity.model_dump(mode="json"),
        "physical_description": mat_res.physical_description,
        "elapsed_ms": mat_res.elapsed_ms,
        "active_cast": next_ws.get("active_cast", []),
    }


@router.post("/sessions/{session_id}/forge/resolve")
async def resolve_situated_forge(
    session_id: str,
    payload: ForgeResolveRequest,
    request: Request,
) -> dict[str, Any]:
    """UI-02.2 / CIV-01.4 : Résout un payload Forge situé au clic manuel (aucune génération automatique)."""
    db: Database = request.app.state.db
    session = db.get_session(session_id)
    node_id = payload.node_id or session.root_node_id
    state = db.get_node_state(node_id) if node_id else None
    ws = dict(state.world_state) if state is not None else {}

    raw_seeds = ws.get("location_seeds") or []
    seed_dict = next((s for s in raw_seeds if isinstance(s, dict) and s.get("alias") == payload.alias), None)
    if seed_dict is None:
        raise HTTPException(status_code=404, detail={"code": "ALIAS_NOT_FOUND", "message": f"Unknown location alias {payload.alias}"})

    card = LocationSeedCard.model_validate(seed_dict)
    if payload.controlling_faction:
        ws["controlling_faction"] = payload.controlling_faction
    if payload.siege_active:
        ws["under_siege"] = True
    if payload.damage_level > 0:
        ws["recent_damage"] = f"dégâts visibles ({int(payload.damage_level * 100)} %)"

    resolver = SituatedForgeResolver()
    resolved = resolver.resolve(
        card,
        world_state=ws,
        active_npcs=payload.active_npcs,
    )
    return {
        "session_id": session_id,
        "alias": card.alias,
        "comfyui_payload": resolved.model_dump(mode="json"),
    }


@router.post("/sessions/{session_id}/ui/low-input-choices")
async def compute_low_input_choices(
    session_id: str,
    payload: LowInputChoicesRequest,
    request: Request,
) -> dict[str, Any]:
    """UI-02 : Retourne les 4 choix Low-Input pondérés par les axes actifs (zéro jargon interne)."""
    db: Database = request.app.state.db
    session = db.get_session(session_id)
    node_id = payload.node_id or session.root_node_id
    state = db.get_node_state(node_id) if node_id else None

    target_entity: EntityCognitiveState | None = None
    if state is not None:
        pool = list(state.world_state.get("opening_entities") or []) + list(
            state.world_state.get("civilization_registry") or []
        )
        if payload.entity_id:
            match = next((e for e in pool if isinstance(e, dict) and e.get("entity_id") == payload.entity_id), None)
            if match is not None:
                target_entity = EntityCognitiveState.model_validate(match)
        elif pool and isinstance(pool[0], dict):
            try:
                target_entity = EntityCognitiveState.model_validate(pool[0])
            except Exception:
                target_entity = None

    choices = generate_weighted_choices(
        target_entity,
        scene_context=payload.scene_context,
        active_subspace_coords=payload.active_subspace_coords,
        seed=payload.seed,
    )
    return {
        "session_id": session_id,
        "source": "cognitive_axes",
        "items": [c.model_dump(mode="json") for c in choices],
    }


@router.post("/sessions/{session_id}/ui/refine")
async def refine_free_input(
    session_id: str,
    payload: RefineInputRequest,
) -> dict[str, Any]:
    """UI-02 : Raffinement 1-clic de la saisie libre du joueur (0 Mo VRAM)."""
    res = refine_player_input_once(
        payload.text,
        scene_cue=payload.scene_cue,
        active_npc_name=payload.active_npc_name,
    )
    return {"session_id": session_id, **res.model_dump(mode="json")}


@router.post("/sessions/{session_id}/ui/sfx-dispatch")
async def dispatch_strict_sfx(
    session_id: str,
    payload: SfxDispatchRequest,
    request: Request,
) -> dict[str, Any]:
    """SFX-01 / UI-02 : Résout un cue physique exact ou renvoie un silence (jamais de bruit random)."""
    dispatcher: StrictSfxDispatcher | None = getattr(request.app.state, "strict_sfx_dispatcher", None)
    if dispatcher is None:
        dispatcher = StrictSfxDispatcher()
        request.app.state.strict_sfx_dispatcher = dispatcher

    event = dispatcher.dispatch(payload.cue, distance=payload.distance, intensity=payload.intensity)
    if event is None:
        last = dispatcher.suppressed_log[-1] if dispatcher.suppressed_log else None
        return {
            "session_id": session_id,
            "played": False,
            "event": None,
            "suppressed_reason": last.reason if last else "not_in_physical_whitelist",
        }
    return {
        "session_id": session_id,
        "played": True,
        "event": {
            "tag": event.tag,
            "label": event.label,
            "filename": event.filename,
            "procedural_preset": event.procedural_preset,
            "gain": event.gain,
            "lowpass_hz": event.lowpass_hz,
        },
        "suppressed_reason": None,
    }
