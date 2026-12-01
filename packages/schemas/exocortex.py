"""Contrats Pydantic v2 partagés pour la topologie documentaire & Exocortex (EXO-01.1 / EXO-01.2).

Zéro dépendance vers d'autres packages internes (`packages/schemas` = socle feuille).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from packages.schemas.cognitive import (
    AxisPolarityMode,
    CognitiveMode,
    SeamHoldDirective,
    TopologicalSignature,
)

EdgeType = Literal["contredit", "depend_de", "prolonge", "bloque"]
COUNTER_EDGE_TYPES: tuple[EdgeType, ...] = ("contredit", "bloque")


class ObsidianNote(BaseModel):
    """Note Markdown structurée (frontmatter YAML + titre H1 + corps + wikilinks)."""

    model_config = ConfigDict(extra="forbid")

    note_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    topic: str = "general"
    tags: list[str] = Field(default_factory=list)
    body: str = ""
    wikilinks: list[str] = Field(default_factory=list)
    source_path: str = ""
    created_at: str = ""
    updated_at: str = ""
    summary: str = ""

    def embedding_text(self) -> str:
        """Texte canonique envoyé à `bge-m3` (sans bruit technique)."""
        parts = [self.title]
        if self.summary.strip():
            parts.append(self.summary.strip())
        if self.body.strip():
            parts.append(self.body.strip())
        return " — ".join(parts)


class KnowledgeEdge(BaseModel):
    """Arête orientée typée dans le graphe SQLite (`contredit`, `depend_de`, `prolonge`, `bloque`)."""

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    edge_type: EdgeType
    weight: float = Field(default=1.0, gt=0.0, le=5.0)
    rationale: str = ""
    created_at: str = ""


class GraphNeighbor(BaseModel):
    """Voisin découvert par parcours BFS 1–2 sauts dans `SQLiteKnowledgeGraph`."""

    model_config = ConfigDict(extra="forbid")

    note_id: str
    via_source_id: str
    edge_type: EdgeType
    hops: int = Field(ge=1, le=2)
    weight: float = Field(default=1.0, gt=0.0)
    rationale: str = ""


class ProjectAxisSpec(BaseModel):
    """Axe analytique de projet/concept projeté par `ContextCompiler` (`BIPOLAR` ou `UNIDIRECTIONAL`)."""

    model_config = ConfigDict(extra="forbid")

    axis_id: str = Field(min_length=1)
    short_label: str = Field(min_length=1)
    anchor_pos: str = Field(min_length=1)
    anchor_neg: str = ""
    weight: float = Field(default=0.75, ge=0.05, le=1.0)
    density: float = Field(default=0.72, ge=0.05, le=0.98)
    polarity_mode: AxisPolarityMode = "BIPOLAR"
    ambient_floor: float = Field(default=0.20, ge=-1.0, le=0.95)
    kappa_uni: float = Field(default=2.5, ge=0.5, le=10.0)


class CompiledContextItem(BaseModel):
    """Note retenue dans le bloc `[Contexte compilé]` (retrieval hybride ou contre-arête forcée)."""

    model_config = ConfigDict(extra="forbid")

    note_id: str
    title: str
    similarity: float = Field(ge=-1.0, le=1.0)
    source: Literal["vector_lancedb", "graph_neighbor", "forced_counter_edge"]
    hops: int = Field(default=0, ge=0, le=2)
    edge_type: EdgeType | None = None
    excerpt: str = ""


class CompiledContextResult(BaseModel):
    """Sortie structurée et sérialisable du `ContextCompiler` en mode `AMPLIFICATION`."""

    model_config = ConfigDict(extra="forbid")

    query: str
    session_id: str = "default"
    cognitive_mode: CognitiveMode = "AMPLIFICATION"
    k_active: int = Field(ge=1, le=3)
    active_axes: list[str] = Field(default_factory=list, max_length=3)
    axis_projections: dict[str, float] = Field(default_factory=dict)
    selected_notes: list[CompiledContextItem] = Field(default_factory=list)
    forced_counter_edges: list[GraphNeighbor] = Field(default_factory=list)
    consensus_score: float = Field(default=0.0, ge=0.0, le=1.0)
    hot_dissonance: bool = False
    delta_parallax: float = Field(default=0.0, ge=0.0)
    delta_theta: float = 0.0
    in_seam_zone: bool = False
    seam_hold: SeamHoldDirective | None = None
    topological_signature: TopologicalSignature | None = None
    compiled_block: str = ""
    latency_ms: float = Field(default=0.0, ge=0.0)
