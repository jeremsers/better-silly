"""Modèles Pydantic du graphe DAG (CORE-02) — miroir typé du schéma SQLite §7.2."""

from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class NodeType(StrEnum):
    TURN = "turn"
    STATE_OVERRIDE = "state_override"
    NPC_INITIATIVE = "npc_initiative"


class SidecarStatus(StrEnum):
    PENDING = "pending"
    COMMITTED = "committed"
    FAILED = "failed"


def find_list_paths(value: Any, path: str = "$") -> list[str]:
    """Chemins JSON des tableaux trouvés — interdits dans l'état mutable (RFC 7396, §7.4)."""
    if isinstance(value, list):
        return [path]
    if isinstance(value, dict):
        return [p for key, child in value.items() for p in find_list_paths(child, f"{path}.{key}")]
    return []


def _reject_mutable_arrays(value: dict[str, Any], field_name: str) -> dict[str, Any]:
    paths = find_list_paths(value, field_name)
    if paths:
        raise ValueError(
            f"mutable collections must be key-value dicts, never arrays (RFC 7396): {', '.join(paths)}"
        )
    return value


# --------------------------------------------------------------------------- #
# Entrées API
# --------------------------------------------------------------------------- #
AGENDA_ID_PATTERN = r"^[A-Za-z0-9_\-]{1,64}$"


class HiddenAgenda(BaseModel):
    """Agenda caché d'un PNJ (MOD-A1) : objectif, jauge de progression 0.0 → 1.0, seuil d'activation."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    objective: str = ""
    target: str | None = None
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    threshold: float = Field(default=0.8, ge=0.0, le=1.0, alias="trigger_threshold")
    triggered: bool = False

    def to_state(self) -> dict[str, Any]:
        return self.model_dump(by_alias=False)


def _validate_agendas(agendas: dict[str, HiddenAgenda]) -> dict[str, HiddenAgenda]:
    bad = [key for key in agendas if not re.fullmatch(AGENDA_ID_PATTERN, key)]
    if bad:
        raise ValueError(f"invalid agenda ids (expected {AGENDA_ID_PATTERN}): {', '.join(map(repr, bad))}")
    return agendas


class EntityCreate(BaseModel):
    """Isolation formelle (MOD-A1) : invariants (fixes) / variables mutables initiales / agendas cachés."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    invariants: dict[str, Any] = Field(default_factory=dict)  # structure fixe : les listes y sont permises
    initial_state: dict[str, Any] = Field(default_factory=dict)
    initial_agendas: dict[str, HiddenAgenda] = Field(default_factory=dict)  # agenda_id -> agenda
    sprite_manifest: dict[str, Any] | None = None

    @field_validator("initial_state")
    @classmethod
    def _state_is_list_free(cls, value: dict[str, Any]) -> dict[str, Any]:
        return _reject_mutable_arrays(value, "initial_state")

    @field_validator("initial_agendas")
    @classmethod
    def _agendas_are_valid(cls, value: dict[str, HiddenAgenda]) -> dict[str, HiddenAgenda]:
        return _validate_agendas(value)

    def agendas_state(self) -> dict[str, dict[str, Any]]:
        return {agenda_id: agenda.to_state() for agenda_id, agenda in self.initial_agendas.items()}


class EntityUpdate(BaseModel):
    """PATCH /entities/{id} : champs omis inchangés. N'affecte que les futures introductions en scène."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    invariants: dict[str, Any] | None = None
    initial_state: dict[str, Any] | None = None
    initial_agendas: dict[str, HiddenAgenda] | None = None
    sprite_manifest: dict[str, Any] | None = None

    @field_validator("initial_state")
    @classmethod
    def _state_is_list_free(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return value if value is None else _reject_mutable_arrays(value, "initial_state")

    @field_validator("initial_agendas")
    @classmethod
    def _agendas_are_valid(cls, value: dict[str, HiddenAgenda] | None) -> dict[str, HiddenAgenda] | None:
        return value if value is None else _validate_agendas(value)


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    entities: list[EntityCreate] = Field(default_factory=list)
    # Matrice de routage propre à la session ; par défaut, snapshot de la matrice active.
    routing_config: dict[str, Any] | None = None


class NodeCreate(BaseModel):
    """Création d'un nœud non-racine. La racine n'est créée que par le bootstrap de session."""

    model_config = ConfigDict(extra="forbid")

    session_id: str
    parent_id: str
    node_type: NodeType = NodeType.TURN
    branch_label: str | None = None
    user_raw_input: str | None = None
    user_sublimated_text: str | None = None
    assistant_output: str = ""
    xray_metadata: dict[str, Any] = Field(default_factory=dict)
    rag_trace: dict[str, Any] = Field(default_factory=dict)  # M8 (COG-02) : trace RAG du préfixe du tour

    @model_validator(mode="after")
    def _type_invariants(self) -> NodeCreate:
        if self.node_type is NodeType.STATE_OVERRIDE and self.assistant_output != "":
            raise ValueError("state_override nodes must have assistant_output == ''")
        if self.node_type is NodeType.NPC_INITIATIVE and self.user_raw_input is not None:
            raise ValueError("npc_initiative nodes must have user_raw_input == None")
        return self


# --------------------------------------------------------------------------- #
# Lignes persistées
# --------------------------------------------------------------------------- #
class Session(BaseModel):
    id: str
    title: str
    root_node_id: str | None
    created_at: datetime
    routing_config: dict[str, Any]


class Entity(BaseModel):
    id: str
    session_id: str
    name: str
    invariants: dict[str, Any]
    initial_state: dict[str, Any]
    initial_agendas: dict[str, dict[str, Any]]
    sprite_manifest: dict[str, Any] | None = None
    deleted_at: datetime | None = None  # soft delete (schéma v3) : entité engagée dans des nœuds passés


class Node(BaseModel):
    node_id: str
    session_id: str
    parent_id: str | None
    node_type: NodeType
    sidecar_status: SidecarStatus
    branch_label: str | None
    user_raw_input: str | None
    user_sublimated_text: str | None
    assistant_output: str
    xray_metadata: dict[str, Any]
    created_at: datetime
    rag_trace: dict[str, Any] = Field(default_factory=dict)  # `nodes.rag_trace_json` (schéma v4, M8)


class NodeState(BaseModel):
    node_id: str
    world_state: dict[str, Any]
    npc_agendas: dict[str, Any]
    committed_at: datetime
    sidecar_metadata: dict[str, Any] = Field(default_factory=dict)  # schéma v2 (MOD-E1)


EXCERPT_CHARS = 80


def make_excerpt(text: str | None, limit: int = EXCERPT_CHARS) -> str:
    """Extrait d'au plus `limit` caractères, espaces normalisés, « … » si tronqué."""
    flat = " ".join((text or "").split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


class TreeNode(BaseModel):
    """Projection légère d'un nœud pour la vue DAG (DAG-01)."""

    node_id: str
    parent_id: str | None
    node_type: NodeType
    branch_label: str | None
    sidecar_status: SidecarStatus
    created_at: datetime
    excerpt: str
    actions_locked: bool  # Fork / Multi-Roll interdits tant que sidecar_status == 'pending'


class SessionTree(BaseModel):
    session_id: str
    root_node_id: str | None
    node_count: int
    has_pending: bool
    nodes: list[TreeNode]


class MetaPin(BaseModel):
    id: str
    session_id: str
    source_node_id: str
    extracted_fact: str
    is_active_in_prompt: bool


class SessionBootstrap(BaseModel):
    session: Session
    entities: list[Entity]
    root_node: Node
    root_state: NodeState


def build_initial_state(entities: list[Entity]) -> tuple[dict[str, Any], dict[str, Any]]:
    """État consolidé du Nœud 0 : collections indexées par entity_id (dicts, jamais de listes)."""
    world_state = {
        "entities": {e.id: {**e.initial_state, "name": e.name} for e in entities},
        # Surcharges manuelles X-Ray (§3.5) — n'altèrent jamais entities.initial_state_json.
        "entities_overrides": {},
    }
    npc_agendas = {e.id: e.initial_agendas for e in entities}
    return world_state, npc_agendas
