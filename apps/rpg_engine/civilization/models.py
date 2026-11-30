"""Contrats Pydantic v2 stricts pour la genèse civilisationnelle (CIV-01.1 à CIV-01.4).

Tous les objets sont 100 % sérialisables en JSON, déterministes et immuables (P53).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.schemas.cognitive import EntityCognitiveState
from packages.cognitive_core.world_tensor import FactionEducationProfile, WorldProbabilityTensor

PoleId = Literal["pole_a", "pole_b"]
ZoneBand = Literal["pole_a", "borderland", "pole_b"]
EventKind = Literal["trade", "dispute", "purge", "alliance", "schism"]


class MacroPole(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pole_id: PoleId
    name: str = Field(min_length=2, max_length=120)
    ethos: str = Field(min_length=2, max_length=200)
    doctrine: str = Field(min_length=2, max_length=240)
    architecture_motif: str = Field(default="pierre taillée et bannières anciennes", max_length=160)
    tensor: WorldProbabilityTensor = Field(default_factory=WorldProbabilityTensor)


class FactionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    faction_id: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=120)
    pole_id: PoleId
    archetype: str = Field(min_length=2, max_length=120)
    education_profile: FactionEducationProfile
    # Modificateurs de distribution par ligne de grille (3 floats positifs)
    narrative_bias: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)
    social_bias: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)


class TerritoryCell(BaseModel):
    model_config = ConfigDict(extra="forbid")

    territory_id: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=120)
    row: int = Field(ge=0, le=3)
    col: int = Field(ge=0, le=3)
    zone_band: ZoneBand
    controlling_pole: PoleId
    controlling_faction_id: str = Field(min_length=2, max_length=64)
    # Modificateurs locaux Delta P_zone normalisés (somme ≈ 1.0 par grille)
    delta_p_zone: dict[str, list[float]] = Field(default_factory=dict)
    tension: float = Field(default=0.35, ge=0.0, le=1.0)
    prosperity: float = Field(default=0.55, ge=0.0, le=1.0)
    architecture_style: str = Field(default="citadelle de pierre grise", max_length=160)
    biome: str = Field(default="plaine brumeuse", max_length=80)

    @model_validator(mode="after")
    def _validate_delta_p(self) -> TerritoryCell:
        for grid_key, vec in self.delta_p_zone.items():
            if len(vec) != 3:
                raise ValueError(f"delta_p_zone[{grid_key}] must have length 3, got {len(vec)}")
            if any(v <= 0.0 for v in vec):
                raise ValueError(f"delta_p_zone[{grid_key}] entries must be strictly positive")
            total = sum(vec)
            if not (0.95 <= total <= 1.05):
                raise ValueError(f"delta_p_zone[{grid_key}] must be normalized to sum ~1.0, got {total}")
        return self


class MacroGenesisResult(BaseModel):
    """Sortie validée de la Passe 1 (CIV-01.1) : 2 Pôles, 4–6 Factions, grille 4×4 (16 lieux)."""

    model_config = ConfigDict(extra="forbid")

    seed: int
    founding_phrase: str = Field(min_length=3, max_length=400)
    hyperparams_hash: str = ""
    poles: list[MacroPole] = Field(min_length=2, max_length=2)
    factions: list[FactionSpec] = Field(min_length=4, max_length=6)
    territories: list[TerritoryCell] = Field(min_length=16, max_length=16)
    llm_calls_used: int = Field(default=0, ge=0, le=1)

    @model_validator(mode="after")
    def _validate_topology(self) -> MacroGenesisResult:
        pole_ids = {p.pole_id for p in self.poles}
        if pole_ids != {"pole_a", "pole_b"}:
            raise ValueError(f"MacroGenesisResult must contain pole_a and pole_b, got {pole_ids}")
        faction_ids = {f.faction_id for f in self.factions}
        if len(faction_ids) != len(self.factions):
            raise ValueError("Faction IDs must be unique")
        coords = {(t.row, t.col) for t in self.territories}
        if len(coords) != 16:
            raise ValueError(f"Territories must cover all 16 unique (row, col) cells of the 4x4 grid, got {len(coords)}")
        names = {t.name.lower() for t in self.territories}
        if len(names) != 16:
            raise ValueError("All 16 territory names must be unique")
        for t in self.territories:
            if t.controlling_faction_id not in faction_ids:
                raise ValueError(f"Territory {t.territory_id} references unknown faction {t.controlling_faction_id}")
        return self

    def pole_by_id(self, pole_id: PoleId) -> MacroPole:
        return next(p for p in self.poles if p.pole_id == pole_id)

    def faction_by_id(self, faction_id: str) -> FactionSpec:
        return next(f for f in self.factions if f.faction_id == faction_id)

    def territory_by_id(self, territory_id: str) -> TerritoryCell:
        return next(t for t in self.territories if t.territory_id == territory_id)


class EpistemicBifurcation(BaseModel):
    """Événement historique généré en Passe 2 avec lecture divergente entre Pôle A et Pôle B."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    generation: int = Field(ge=1)
    cycle: int = Field(ge=1)
    territory_id: str
    territory_name: str
    event_kind: EventKind
    objective_summary: str
    pole_a_mean_j: float = Field(ge=-1.0, le=1.0)
    pole_b_mean_j: float = Field(ge=-1.0, le=1.0)
    divergence_gap: float = Field(ge=0.0, le=2.0)
    is_bifurcation: bool
    pole_a_narrative: str
    pole_b_narrative: str
    affected_factions: list[str] = Field(default_factory=list)
    affected_entity_ids: list[str] = Field(default_factory=list)
    delta_magnitude: float = Field(ge=0.0, le=2.0)
    is_milestone: bool = False


class LineageRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lineage_id: str
    surname: str
    faction_id: str
    pole_id: PoleId
    founder_entity_id: str
    member_ids: list[str] = Field(default_factory=list)
    generations_spanned: int = Field(default=1, ge=1)
    notable_scars: list[str] = Field(default_factory=list)


class GenerationSnapshot(BaseModel):
    """Instantané immuable (P53) de l'état écologique d'une génération."""

    model_config = ConfigDict(extra="forbid")

    generation: int = Field(ge=0)
    population_size: int = Field(ge=1)
    grid_entropy_narrative: float = Field(ge=0.0, le=1.0)
    grid_entropy_social: float = Field(ge=0.0, le=1.0)
    grid_entropy_alignment: float = Field(ge=0.0, le=1.0)
    mean_weight_variance: float = Field(ge=0.0)
    mean_weight_drift: float = Field(ge=0.0)
    alignment_flips_in_gen: int = Field(ge=0)
    bifurcations_in_gen: int = Field(ge=0)
    milestones_in_gen: int = Field(ge=0)
    duplicate_consecutive_rate: float = Field(ge=0.0, le=1.0)
    role_counts: dict[str, int] = Field(default_factory=dict)
    entity_ids: list[str] = Field(default_factory=list)


class SilentSimulationResult(BaseModel):
    """Sortie complète de la Passe 2 (CIV-01.2) — 100 % CPU, 0 appel LLM."""

    model_config = ConfigDict(extra="forbid")

    seed: int
    hyperparams_hash: str
    num_generations: int
    cycles_per_gen: int
    elapsed_ms: float
    initial_population_size: int
    final_entities: list[EntityCognitiveState]
    entity_territories: dict[str, str]
    territory_states: list[TerritoryCell]
    lineage_records: list[LineageRecord]
    events: list[EpistemicBifurcation]
    generation_snapshots: list[GenerationSnapshot]
    metrics: dict[str, Any] = Field(default_factory=dict)
    determinism_sha256: str


class ChronicleEvent(BaseModel):
    """Entrée historique destinée à LanceDB (`witnesses=["*"]`) et `world_state_json` (CIV-01.3)."""

    model_config = ConfigDict(extra="forbid")

    chronicle_id: str
    generation: int
    cycle: int
    territory_id: str
    territory_name: str
    title: str
    summary_text: str
    pole_a_interpretation: str
    pole_b_interpretation: str
    divergence_gap: float
    delta_magnitude: float
    wikilinks: list[str] = Field(default_factory=list)
    witnesses: list[str] = Field(default_factory=lambda: ["*"])


class LandingPassResult(BaseModel):
    """Sortie de la Passe 3 (CIV-01.3) : atterrissage PJ, 2–3 PNJ d'ouverture et registre dormant."""

    model_config = ConfigDict(extra="forbid")

    landing_territory_id: str
    landing_territory_name: str
    opening_scene_summary: str
    opening_entities: list[EntityCognitiveState] = Field(min_length=2, max_length=3)
    civilization_registry: list[EntityCognitiveState]
    chronicles: list[ChronicleEvent]
    llm_calls_used: int = Field(default=0, ge=0, le=1)


class CivilizationGenesisBundle(BaseModel):
    """Bundle complet des Passes 1 + 2 + 3 + Pré-seeding décors (`CIV-01.1` à `CIV-01.4`)."""

    model_config = ConfigDict(extra="forbid")

    seed: int
    founding_phrase: str
    macro: MacroGenesisResult
    simulation: SilentSimulationResult
    landing: LandingPassResult
    location_seeds: list[dict[str, Any]] = Field(default_factory=list)
    total_llm_calls: int = Field(default=0, ge=0, le=2)
    pass_progress: list[dict[str, Any]] = Field(default_factory=list)
