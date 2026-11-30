"""LAZY-01 (Amendement Sprint 3) — Population Latente Fermée, Dualité Fluide/Particule & Rattrapage au Réveil.

Garanties architecturales (0 Mo VRAM, 100 % CPU) :
1. Population latente fermée par effectifs entiers `N` (cellules disjointes `(zone_id, faction_id, stratum)`).
   - Interdiction stricte du spawn *ex nihilo* : cristalliser un PNJ nommé décrémente `remaining_count -= 1`
     (tirage sans remise). Si `remaining_count == 0`, `PoolExhaustedError` est levée tant qu'un événement
     macro ou une génération suivante n'a pas réalimenté ou déplacé la strate.
   - Conservation exacte des effectifs : `total_pool_remaining + crystallized_count == conserved_total`.
2. Dualité Fluide / Particule (Mass RP) :
   - `project_ephemeral_crowd(...)` projette la mobilisation d'une fraction de strate selon la saillance `|s_k|`
     sur les centroïdes pondérés par les effectifs mobilisés **sans décrémenter** le pool ni créer d'entité.
   - `crystallize_from_pool(...)` opère la transition irréversible (`P53`) vers un `EntityCognitiveState`
     nommé avec anti-clonage contre les entités déjà cristallisées de la cellule.
3. Cycle de vie `dormant` & Rattrapage Paresseux au Réveil (*Lazy Catch-Up*) :
   - Un PNJ `dormant` consomme `0` token de prompt et `0` calcul par tour mort dans le DAG.
   - Il reste pleinement connecté à la simulation via ses arêtes relationnelles (`dette`, `compromission`,
     `serment`, `rancune`, `alliance`, `secret`) et sa cellule `(zone_id, faction_id, stratum)`.
   - Au réveil (`wake_with_lazy_catchup`), une passe CPU déterministe applique :
     (a) la dérive climatique continue depuis `T_sommeil`, freinée par l'hystérésis individuelle `(1 - rho_k)`,
     (b) les chocs discrets (`MacroMilestoneShock`) survenus durant le sommeil, avec tension des arêtes touchées.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.schemas.cognitive import AxisState, EntityCognitiveState, SimulationHyperparams
from packages.cognitive_core.solver import ConstrainedEntitySolver

EdgeKind = Literal["dette", "compromission", "serment", "rancune", "alliance", "secret"]
LifecycleStatus = Literal["active", "dormant"]


class PoolExhaustedError(RuntimeError):
    """Levée lorsqu'on tente de cristalliser un individu depuis une cellule latente d'effectif N = 0."""


class RelationalEdge(BaseModel):
    """Arête relationnelle persistante conservée même lorsque l'entité est `dormant`."""

    model_config = ConfigDict(extra="forbid")

    edge_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    edge_kind: EdgeKind
    tags: list[str] = Field(default_factory=list)
    strength: float = Field(default=0.65, ge=0.0, le=1.0)
    tension: float = Field(default=0.15, ge=0.0, le=1.0)
    created_turn: int = Field(default=0, ge=0)
    notes: str = ""


class LatentPopulationCell(BaseModel):
    """Cellule démographique disjointe `(zone_id, faction_id, stratum)` à effectif entier `N`."""

    model_config = ConfigDict(extra="forbid")

    zone_id: str = Field(min_length=1)
    faction_id: str = Field(min_length=1)
    stratum: str = Field(min_length=1)
    initial_count: int = Field(ge=0)
    remaining_count: int = Field(ge=0)
    # Tendances centroïdes sur les 3 grilles (utilisées pour les projections fluides Mass RP)
    centroid_bias: dict[str, float] = Field(
        default_factory=lambda: {"narrative": 0.0, "social": 0.0, "alignment": 0.0}
    )
    centroid_density: float = Field(default=0.62, ge=0.10, le=0.95)
    centroid_i0: float = Field(default=0.48, ge=0.10, le=0.95)
    # Dérive climatique cumulée de la cellule par grille (`narrative`, `social`, `alignment`)
    climate_drift: dict[str, float] = Field(
        default_factory=lambda: {"narrative": 0.0, "social": 0.0, "alignment": 0.0}
    )
    last_climate_turn: int = Field(default=0, ge=0)
    crystallized_ids: list[str] = Field(default_factory=list)

    @property
    def cell_key(self) -> tuple[str, str, str]:
        return (self.zone_id, self.faction_id, self.stratum)

    @property
    def cell_id(self) -> str:
        return f"{self.zone_id}::{self.faction_id}::{self.stratum}"


class MacroMilestoneShock(BaseModel):
    """Choc discret enregistré dans l'historique macro pour le rattrapage paresseux au réveil."""

    model_config = ConfigDict(extra="forbid")

    shock_id: str = Field(min_length=1)
    turn: int = Field(ge=1)
    zone_id: str = Field(min_length=1)
    faction_id: str | None = None
    stratum: str | None = None
    tags: list[str] = Field(default_factory=list)
    event_kind: str = "purge"
    label_fr: str = Field(min_length=1)
    intensity: float = Field(ge=0.0, le=1.0)
    # Impulsions signées par grille (`narrative`, `social`, `alignment`) ou `coord_id`
    axis_impulse: dict[str, float] = Field(default_factory=dict)


class DormantLifecycleRecord(BaseModel):
    """Enveloppe immuable de cycle de vie (`active` / `dormant`) d'un PNJ cristallisé."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str = Field(min_length=1)
    status: LifecycleStatus = "active"
    zone_id: str = Field(min_length=1)
    faction_id: str = Field(min_length=1)
    stratum: str = Field(min_length=1)
    sleep_turn: int | None = Field(default=None, ge=0)
    sleep_climate_snapshot: dict[str, float] = Field(
        default_factory=lambda: {"narrative": 0.0, "social": 0.0, "alignment": 0.0}
    )
    last_wake_turn: int | None = Field(default=None, ge=0)
    edges: list[RelationalEdge] = Field(default_factory=list)
    entity: EntityCognitiveState

    @property
    def cell_key(self) -> tuple[str, str, str]:
        return (self.zone_id, self.faction_id, self.stratum)


class StratumMobilizationSlice(BaseModel):
    """Projection fluide d'une strate (Mass RP) sans création d'entité ni décrément du pool."""

    model_config = ConfigDict(extra="forbid")

    cell_id: str
    zone_id: str
    faction_id: str
    stratum: str
    pool_remaining: int
    mobilized_count: int
    mobilization_ratio: float
    centroid_stance: float


class CrowdMobilizationResult(BaseModel):
    """Résultat agrégé d'une projection fluide Mass RP sur une zone."""

    model_config = ConfigDict(extra="forbid")

    zone_id: str
    event_salience: float
    total_pool_available: int
    total_mobilized: int
    weighted_stance: float
    slices: list[StratumMobilizationSlice]
    pool_decremented: bool = False  # Toujours False pour un figurant éphémère


class WakeCandidate(BaseModel):
    """PNJ dormant candidat au réveil avec les déclencheurs exacts ayant tiré."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    entity_name: str
    reasons: list[str]
    matched_edge_ids: list[str] = Field(default_factory=list)
    resonance_score: float = Field(ge=0.0, le=1.0)


class LazyCatchUpReport(BaseModel):
    """Trace déterministe complète d'un rattrapage paresseux exécuté au réveil."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    sleep_turn: int
    wake_turn: int
    elapsed_turns: int
    climate_weight_deltas: dict[str, float]
    alignment_weight_delta: float
    applied_shock_ids: list[str]
    added_scars: list[str]
    strained_edge_ids: list[str]
    catchup_sha256: str


def _normalize_tag(tag: str) -> str:
    return tag.strip().lower().replace(" ", "_")


class LatentPopulationRegistry(BaseModel):
    """Registre immuable de la population latente fermée et des entités cristallisées (`P53`).

    Chaque opération renvoie une **nouvelle instance** sans jamais muter l'état passé.
    """

    model_config = ConfigDict(extra="forbid")

    cells: dict[str, LatentPopulationCell] = Field(default_factory=dict)
    records: dict[str, DormantLifecycleRecord] = Field(default_factory=dict)
    milestone_shocks: list[MacroMilestoneShock] = Field(default_factory=list)
    current_turn: int = Field(default=0, ge=0)
    dormant_ticks_computed: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _validate_keys(self) -> LatentPopulationRegistry:
        for cid, cell in self.cells.items():
            if cid != cell.cell_id:
                raise ValueError(f"Cell key mismatch: {cid!r} != {cell.cell_id!r}")
        for eid, rec in self.records.items():
            if eid != rec.entity_id or eid != rec.entity.entity_id:
                raise ValueError(f"Record key mismatch: {eid!r}")
        return self

    # ------------------------------------------------------------------ Métriques & Conservation
    def total_remaining_pool(self) -> int:
        return sum(c.remaining_count for c in self.cells.values())

    def total_crystallized(self) -> int:
        return len(self.records)

    def total_headcount(self) -> int:
        return self.total_remaining_pool() + self.total_crystallized()

    def cell_ratios(self, zone_id: str | None = None) -> dict[str, float]:
        """Dérive les ratios démographiques à partir des effectifs entiers courants (jamais stockés à part)."""
        subset = [c for c in self.cells.values() if zone_id is None or c.zone_id == zone_id]
        denom = sum(c.remaining_count for c in subset)
        if denom <= 0:
            return {c.cell_id: 0.0 for c in subset}
        return {c.cell_id: round(c.remaining_count / denom, 6) for c in subset}

    def active_prompt_entities(self) -> list[EntityCognitiveState]:
        """Uniquement les entités `active` et matérialisées : les `dormant` consomment 0 token LLM."""
        return [
            rec.entity
            for rec in self.records.values()
            if rec.status == "active" and rec.entity.is_materialized
        ]

    def dormant_records(self) -> list[DormantLifecycleRecord]:
        return [rec for rec in self.records.values() if rec.status == "dormant"]

    def registry_sha256(self) -> str:
        payload = self.model_dump(mode="json")
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # ------------------------------------------------------------------ Construction initiale
    @classmethod
    def from_cells(cls, cell_list: list[LatentPopulationCell], *, current_turn: int = 0) -> LatentPopulationRegistry:
        return cls(cells={c.cell_id: c for c in cell_list}, current_turn=current_turn)

    # ------------------------------------------------------------------ Dualité Fluide (Mass RP)
    def project_ephemeral_crowd(
        self,
        *,
        zone_id: str,
        event_salience: float,
        event_polarity_by_grid: dict[str, float] | None = None,
        faction_filter: str | None = None,
        stratum_filter: str | None = None,
    ) -> CrowdMobilizationResult:
        """Évalue la réaction fluide d'une foule par centroïdes pondérés par effectifs entiers.

        Garantit `pool_decremented=False` : aucun PNJ n'est cristallisé ni soustrait des bassins.
        """
        sal = float(np.clip(event_salience, 0.0, 1.0))
        pol = event_polarity_by_grid or {"narrative": 0.4, "social": 0.3, "alignment": 0.2}
        matching = [
            c
            for c in sorted(self.cells.values(), key=lambda x: x.cell_id)
            if c.zone_id == zone_id
            and (faction_filter is None or c.faction_id == faction_filter)
            and (stratum_filter is None or c.stratum == stratum_filter)
        ]

        slices: list[StratumMobilizationSlice] = []
        total_avail = 0
        total_mob = 0
        weighted_num = 0.0

        for cell in matching:
            total_avail += cell.remaining_count
            if cell.remaining_count <= 0:
                slices.append(
                    StratumMobilizationSlice(
                        cell_id=cell.cell_id,
                        zone_id=cell.zone_id,
                        faction_id=cell.faction_id,
                        stratum=cell.stratum,
                        pool_remaining=0,
                        mobilized_count=0,
                        mobilization_ratio=0.0,
                        centroid_stance=0.0,
                    )
                )
                continue

            # Saillance modulée par la densité du centroïde (strates plus denses réagissent plus fortement)
            mob_ratio = float(np.clip(sal * (0.45 + 0.55 * cell.centroid_density), 0.0, 1.0))
            mob_n = int(round(cell.remaining_count * mob_ratio))
            if sal > 0.15 and mob_n == 0:
                mob_n = 1
            mob_n = min(cell.remaining_count, mob_n)

            # Projection fluide du centroïde (somme pondérée des grilles + dérive climatique courante)
            stance_raw = 0.0
            for g in ("narrative", "social", "alignment"):
                c_val = float(cell.centroid_bias.get(g, 0.0)) + 0.5 * float(cell.climate_drift.get(g, 0.0))
                p_val = float(pol.get(g, 0.0))
                stance_raw += (c_val + p_val) / 3.0
            stance = round(float(np.clip(stance_raw, -1.0, 1.0)), 4)

            total_mob += mob_n
            weighted_num += mob_n * stance
            slices.append(
                StratumMobilizationSlice(
                    cell_id=cell.cell_id,
                    zone_id=cell.zone_id,
                    faction_id=cell.faction_id,
                    stratum=cell.stratum,
                    pool_remaining=cell.remaining_count,
                    mobilized_count=mob_n,
                    mobilization_ratio=round(mob_n / cell.remaining_count, 4),
                    centroid_stance=stance,
                )
            )

        weighted_stance = round(weighted_num / total_mob, 4) if total_mob > 0 else 0.0
        return CrowdMobilizationResult(
            zone_id=zone_id,
            event_salience=round(sal, 4),
            total_pool_available=total_avail,
            total_mobilized=total_mob,
            weighted_stance=weighted_stance,
            slices=slices,
            pool_decremented=False,
        )

    # ------------------------------------------------------------------ Cristallisation (Particule, sans remise)
    def crystallize_from_pool(
        self,
        *,
        zone_id: str,
        faction_id: str,
        stratum: str,
        entity_id: str,
        name: str,
        solver: ConstrainedEntitySolver,
        seed: int,
        current_turn: int | None = None,
        status: LifecycleStatus = "active",
        is_materialized: bool = True,
        lineage: str = "",
        initial_edges: list[RelationalEdge] | None = None,
    ) -> tuple[LatentPopulationRegistry, DormantLifecycleRecord]:
        """Cristallise irréversiblement 1 individu depuis le pool entier (`remaining_count -= 1`).

        Interdit tout spawn *ex nihilo* (`PoolExhaustedError` si `remaining_count == 0`).
        Applique l'anti-clonage (`previous_coords`) contre la dernière entité cristallisée de la cellule.
        """
        cid = f"{zone_id}::{faction_id}::{stratum}"
        if cid not in self.cells:
            raise PoolExhaustedError(f"Cellule latente introuvable : {cid} (spawn ex nihilo interdit)")
        cell = self.cells[cid]
        if cell.remaining_count <= 0:
            raise PoolExhaustedError(
                f"Pool latent épuisé pour {cid} (remaining_count=0, déjà cristallisés={len(cell.crystallized_ids)})"
            )
        if entity_id in self.records:
            raise ValueError(f"Entity id already crystallized: {entity_id!r}")

        # Anti-clonage par rapport aux entités déjà cristallisées dans cette cellule
        prev_coords: set[str] = set()
        conserve_n = 0
        total_nar = 0
        for existing_id in cell.crystallized_ids:
            existing_rec = self.records.get(existing_id)
            if existing_rec is not None:
                for ax in existing_rec.entity.axes:
                    if ax.grid == "narrative":
                        total_nar += 1
                        if ax.col == 0:
                            conserve_n += 1
        if cell.crystallized_ids:
            last_rec = self.records.get(cell.crystallized_ids[-1])
            if last_rec is not None:
                prev_coords = set(last_rec.entity.coord_ids())
        conserve_share = (conserve_n / total_nar) if total_nar > 0 else 0.0

        sampled = solver.sample_one(
            seed=seed,
            entity_id=entity_id,
            name=name,
            faction=faction_id,
            previous_coords=prev_coords,
            conserve_share=conserve_share,
        ).model_copy(
            update={
                "lineage": lineage or f"lin_{faction_id}_{len(cell.crystallized_ids) + 1:02d}",
                "is_materialized": is_materialized,
            }
        )

        # Applique le climat courant de la cellule au moment de la naissance (sans toucher à l'alignement)
        adjusted_axes: list[AxisState] = []
        for ax in sampled.axes:
            drift = float(cell.climate_drift.get(ax.grid, 0.0))
            if ax.grid == "alignment":
                new_w = float(np.clip(ax.weight + 0.15 * drift * (1.0 - ax.density), 0.08, 0.98))
            else:
                new_w = float(np.clip(ax.weight + 0.50 * drift * (1.0 - ax.density), 0.08, 0.98))
            adjusted_axes.append(ax.model_copy(update={"weight": round(new_w, 6), "baseline_weight": round(new_w, 6)}))
        sampled = sampled.model_copy(update={"axes": adjusted_axes})

        turn = self.current_turn if current_turn is None else current_turn
        rec = DormantLifecycleRecord(
            entity_id=entity_id,
            status=status,
            zone_id=zone_id,
            faction_id=faction_id,
            stratum=stratum,
            sleep_turn=turn if status == "dormant" else None,
            sleep_climate_snapshot=dict(cell.climate_drift),
            last_wake_turn=turn if status == "active" else None,
            edges=list(initial_edges or []),
            entity=sampled,
        )

        new_cell = cell.model_copy(
            update={
                "remaining_count": cell.remaining_count - 1,
                "crystallized_ids": [*cell.crystallized_ids, entity_id],
            }
        )
        new_cells = {**self.cells, cid: new_cell}
        new_records = {**self.records, entity_id: rec}
        return (
            self.model_copy(update={"cells": new_cells, "records": new_records, "current_turn": max(self.current_turn, turn)}),
            rec,
        )

    def replenish_or_migrate_pool(
        self,
        *,
        target_zone_id: str,
        target_faction_id: str,
        target_stratum: str,
        delta_count: int,
        source_cell_id: str | None = None,
    ) -> LatentPopulationRegistry:
        """Réalimente (nouvelle génération/recrutement macro) ou transfère un effectif entier entre strates."""
        if delta_count <= 0:
            raise ValueError("delta_count must be strictly positive")
        target_cid = f"{target_zone_id}::{target_faction_id}::{target_stratum}"
        if target_cid not in self.cells:
            raise KeyError(f"Unknown target cell: {target_cid}")

        new_cells = dict(self.cells)
        if source_cell_id is not None:
            src = new_cells.get(source_cell_id)
            if src is None or src.remaining_count < delta_count:
                raise PoolExhaustedError(f"Source cell {source_cell_id} cannot transfer {delta_count} individuals")
            new_cells[source_cell_id] = src.model_copy(update={"remaining_count": src.remaining_count - delta_count})

        tgt = new_cells[target_cid]
        new_cells[target_cid] = tgt.model_copy(
            update={
                "remaining_count": tgt.remaining_count + delta_count,
                "initial_count": tgt.initial_count + (0 if source_cell_id else delta_count),
            }
        )
        return self.model_copy(update={"cells": new_cells})

    # ------------------------------------------------------------------ Mise en veille & Temps Macro (0 coût dormant)
    def put_to_sleep(
        self,
        entity_id: str,
        *,
        current_turn: int,
        add_edges: list[RelationalEdge] | None = None,
    ) -> LatentPopulationRegistry:
        """Bascule un PNJ cristallisé en statut `dormant` (0 token LLM, 0 coût par tour, arêtes conservées)."""
        rec = self.records.get(entity_id)
        if rec is None:
            raise KeyError(f"Unknown crystallized entity: {entity_id}")
        cell = self.cells.get(f"{rec.zone_id}::{rec.faction_id}::{rec.stratum}")
        climate_snap = dict(cell.climate_drift) if cell else {"narrative": 0.0, "social": 0.0, "alignment": 0.0}
        merged_edges = list(rec.edges) + list(add_edges or [])
        new_rec = rec.model_copy(
            update={
                "status": "dormant",
                "sleep_turn": current_turn,
                "sleep_climate_snapshot": climate_snap,
                "edges": merged_edges,
            }
        )
        return self.model_copy(
            update={
                "records": {**self.records, entity_id: new_rec},
                "current_turn": max(self.current_turn, current_turn),
            }
        )

    def advance_macro_climate(
        self,
        *,
        current_turn: int,
        zone_id: str,
        faction_id: str | None = None,
        drift_delta: dict[str, float] | None = None,
        shock: MacroMilestoneShock | None = None,
    ) -> LatentPopulationRegistry:
        """Enregistre la trajectoire climatique d'une zone/faction et un éventuel choc discret.

        Garantit `dormant_ticks_computed` inchangé : AUCUN calcul n'est effectué sur les PNJ dormants.
        """
        delta = drift_delta or {}
        new_cells = dict(self.cells)
        for cid, cell in self.cells.items():
            if cell.zone_id == zone_id and (faction_id is None or cell.faction_id == faction_id):
                updated_climate = {
                    g: round(float(np.clip(cell.climate_drift.get(g, 0.0) + float(delta.get(g, 0.0)), -1.0, 1.0)), 6)
                    for g in ("narrative", "social", "alignment")
                }
                new_cells[cid] = cell.model_copy(
                    update={"climate_drift": updated_climate, "last_climate_turn": max(cell.last_climate_turn, current_turn)}
                )

        new_shocks = list(self.milestone_shocks)
        if shock is not None:
            new_shocks.append(shock)

        return self.model_copy(
            update={
                "cells": new_cells,
                "milestone_shocks": new_shocks,
                "current_turn": max(self.current_turn, current_turn),
                # Explicitement inchangé : zéro calcul par tour mort sur les PNJ dormants !
                "dormant_ticks_computed": self.dormant_ticks_computed,
            }
        )

    # ------------------------------------------------------------------ Déclencheurs de Réveil
    def evaluate_wake_triggers(
        self,
        *,
        zone_id: str | None = None,
        event_tags: list[str] | None = None,
        event_salience: float = 0.5,
        mentioned_entity_ids: set[str] | list[str] | None = None,
        mobilized_cells: set[str] | list[str] | None = None,
        semantic_resonance_by_entity: dict[str, float] | None = None,
        wake_threshold: float = 0.55,
    ) -> list[WakeCandidate]:
        """Détecte quels PNJ `dormant` doivent se réveiller (`dormant -> active`).

        Couvre 4 déclencheurs complémentaires :
        1. Mention explicite (`explicit_mention`),
        2. Croisement d'une arête relationnelle (`relational_edge_trigger`),
        3. Mobilisation de la strate avec arête / lien fort (`stratum_mobilization`),
        4. Résonance pure / mobilisation de strate SANS arête directe (`stratum_resonance_no_edge`) —
           exerce directement `lazy_wake_threshold` en OFAT.
        """
        norm_tags = {_normalize_tag(t) for t in (event_tags or []) if t.strip()}
        if zone_id:
            norm_tags.add(_normalize_tag(zone_id))
        mentioned = set(mentioned_entity_ids or ())
        mob_cells = set(mobilized_cells or ())
        sem_res = semantic_resonance_by_entity or {}
        candidates: list[WakeCandidate] = []

        for rec in sorted(self.dormant_records(), key=lambda r: r.entity_id):
            reasons: list[str] = []
            matched_edges: list[str] = []
            score = 0.0

            # 1. Mention explicite
            if rec.entity_id in mentioned:
                reasons.append("explicit_mention")
                score = max(score, 0.95)

            # 2. Croisement d'une arête relationnelle / dette / secret avec les tags ou le lieu
            strongest_edge = 0.0
            for edge in rec.edges:
                strongest_edge = max(strongest_edge, edge.strength)
                e_tags = {_normalize_tag(t) for t in edge.tags}
                if norm_tags & e_tags:
                    matched_edges.append(edge.edge_id)
                    edge_score = float(np.clip(0.50 + 0.35 * edge.strength + 0.20 * edge.tension + 0.15 * event_salience, 0.0, 1.0))
                    score = max(score, edge_score)
            if matched_edges:
                reasons.append("relational_edge_trigger")

            # 3. Mobilisation de la strate de sa cellule `(zone, faction, stratum)`
            cid = f"{rec.zone_id}::{rec.faction_id}::{rec.stratum}"
            in_mob_zone = (cid in mob_cells) or (zone_id == rec.zone_id)
            if in_mob_zone:
                if matched_edges or strongest_edge >= 0.45:
                    mob_score = float(np.clip(0.42 + 0.35 * event_salience + 0.25 * strongest_edge, 0.0, 1.0))
                    if mob_score >= wake_threshold or matched_edges:
                        reasons.append("stratum_mobilization")
                        score = max(score, mob_score)
                else:
                    # 4. Réveil sans arête relationnelle directe : résonance pure / mobilisation de strate
                    mean_w = sum(a.weight for a in rec.entity.axes) / max(1, len(rec.entity.axes))
                    sem_bonus = float(np.clip(sem_res.get(rec.entity_id, 0.0), 0.0, 1.0))
                    pure_score = float(
                        np.clip(
                            0.22 + 0.48 * event_salience + 0.18 * mean_w + 0.22 * sem_bonus,
                            0.0,
                            1.0,
                        )
                    )
                    if pure_score >= wake_threshold:
                        reasons.append("stratum_resonance_no_edge")
                        score = max(score, pure_score)

            if reasons and score >= wake_threshold:
                candidates.append(
                    WakeCandidate(
                        entity_id=rec.entity_id,
                        entity_name=rec.entity.name,
                        reasons=reasons,
                        matched_edge_ids=sorted(set(matched_edges)),
                        resonance_score=round(score, 4),
                    )
                )

        candidates.sort(key=lambda c: (-c.resonance_score, c.entity_id))
        return candidates

    # ------------------------------------------------------------------ Rattrapage Paresseux au Réveil
    def wake_with_lazy_catchup(
        self,
        entity_id: str,
        *,
        current_turn: int,
        hp: SimulationHyperparams | None = None,
        seed: int = 42,
    ) -> tuple[LatentPopulationRegistry, DormantLifecycleRecord, LazyCatchUpReport]:
        """Réveille un PNJ `dormant` et applique en UNE passe CPU déterministe :
        1. Dérive climatique continue depuis `T_sommeil`, freinée par `(1 - rho_k)` (alignement très ancré).
        2. Chocs discrets (`MacroMilestoneShock`) survenus pendant le sommeil + tension sur les arêtes touchées.
        """
        rec = self.records.get(entity_id)
        if rec is None:
            raise KeyError(f"Unknown crystallized entity: {entity_id}")

        hp_obj = hp or SimulationHyperparams()
        sleep_t = rec.sleep_turn if rec.sleep_turn is not None else current_turn
        elapsed = max(0, current_turn - sleep_t)
        cid = f"{rec.zone_id}::{rec.faction_id}::{rec.stratum}"
        cell = self.cells.get(cid)
        cur_climate = cell.climate_drift if cell else {"narrative": 0.0, "social": 0.0, "alignment": 0.0}

        # Delta climatique accumulé entre T_sommeil et T_réveil, modulé par l'horizon écoulé
        time_factor = 1.0 - math.exp(-elapsed / 35.0) if elapsed > 0 else 0.0
        climate_diff = {
            g: float(cur_climate.get(g, 0.0)) - float(rec.sleep_climate_snapshot.get(g, 0.0))
            for g in ("narrative", "social", "alignment")
        }

        # Sélection déterministe des chocs discrets pertinents pendant le sommeil
        edge_tags_all = {_normalize_tag(t) for e in rec.edges for t in e.tags}
        relevant_shocks = [
            sh
            for sh in sorted(self.milestone_shocks, key=lambda s: (s.turn, s.shock_id))
            if sleep_t < sh.turn <= current_turn
            and (
                sh.zone_id == rec.zone_id
                or (sh.faction_id is not None and sh.faction_id == rec.faction_id)
                or bool(edge_tags_all & {_normalize_tag(t) for t in sh.tags})
            )
        ]

        rng = random.Random(seed ^ (elapsed * 97 + len(relevant_shocks) * 31))
        climate_deltas: dict[str, float] = {}
        align_delta = 0.0
        new_axes: list[AxisState] = []

        for ax in rec.entity.axes:
            # 1. Dérive climatique continue, freinée par (1 - rho_k)
            lr = hp_obj.alignment_lr if ax.grid == "alignment" else hp_obj.weight_lr
            hysteresis = 1.0 - ax.density
            raw_clim = climate_diff.get(ax.grid, 0.0)
            clim_step = raw_clim * (0.35 + 0.65 * time_factor) * hysteresis * (lr / 0.12)

            # 2. Chocs discrets survenus pendant le sommeil
            shock_step = 0.0
            for sh in relevant_shocks:
                imp = float(sh.axis_impulse.get(ax.coord_id, sh.axis_impulse.get(ax.grid, 0.0)))
                if imp == 0.0:
                    # Impulsion par défaut orientée par la colonne de l'axe
                    imp = (0.35 if ax.col == 2 else -0.30) * sh.intensity
                shock_step += imp * sh.intensity * hysteresis * lr

            # Micro-jitter déterministe borné (CRN)
            jitter = rng.gauss(0.0, 0.002) * hysteresis if elapsed > 0 else 0.0
            total_delta = float(np.clip(clim_step + shock_step + jitter, -0.35, 0.35))
            if ax.grid == "alignment":
                # L'alignement reste fortement ancré (plafonnement strict)
                total_delta = float(np.clip(total_delta, -0.06, 0.06))
                align_delta = round(total_delta, 6)

            new_w = round(float(np.clip(ax.weight + total_delta, 0.05, 0.99)), 6)
            climate_deltas[ax.coord_id] = round(new_w - ax.weight, 6)
            new_axes.append(ax.model_copy(update={"weight": new_w, "satiety": 0.0}))

        # Cicatrices & mise sous tension des arêtes relationnelles touchées par les chocs
        added_scars: list[str] = []
        existing_scars = list(rec.entity.historical_scars)
        updated_edges: list[RelationalEdge] = []
        strained_edge_ids: list[str] = []

        for sh in relevant_shocks:
            if sh.intensity >= 0.55:
                scar = f"T{sh.turn} ({sh.label_fr} à {sh.zone_id})"
                if scar not in existing_scars:
                    existing_scars.append(scar)
                    added_scars.append(scar)

        for edge in rec.edges:
            e_tags = {_normalize_tag(t) for t in edge.tags}
            extra_tension = 0.0
            for sh in relevant_shocks:
                # Seuls les chocs notables (intensity >= 0.40) tendent une arête ; un choc mineur la laisse détendue
                if sh.intensity < 0.40:
                    continue
                sh_tags = {_normalize_tag(t) for t in sh.tags} | {_normalize_tag(sh.zone_id)}
                if e_tags & sh_tags:
                    extra_tension += 0.25 * sh.intensity
            if extra_tension > 0.0:
                strained_edge_ids.append(edge.edge_id)
                updated_edges.append(
                    edge.model_copy(
                        update={
                            "tension": round(float(np.clip(edge.tension + extra_tension, 0.0, 1.0)), 4),
                            "strength": round(float(np.clip(edge.strength + 0.10 * extra_tension, 0.0, 1.0)), 4),
                        }
                    )
                )
            else:
                updated_edges.append(edge)

        next_entity = rec.entity.model_copy(
            update={
                "axes": new_axes,
                "historical_scars": existing_scars[-6:],
                "dissonance_load": round(
                    float(np.clip(rec.entity.dissonance_load + 0.08 * len(strained_edge_ids), 0.0, 2.0)),
                    4,
                ),
            }
        )
        next_rec = rec.model_copy(
            update={
                "status": "active",
                "sleep_turn": None,
                "last_wake_turn": current_turn,
                "sleep_climate_snapshot": dict(cur_climate),
                "edges": updated_edges,
                "entity": next_entity,
            }
        )
        next_registry = self.model_copy(
            update={
                "records": {**self.records, entity_id: next_rec},
                "current_turn": max(self.current_turn, current_turn),
            }
        )

        digest_payload = {
            "entity_id": entity_id,
            "sleep_turn": sleep_t,
            "wake_turn": current_turn,
            "climate_weight_deltas": climate_deltas,
            "applied_shock_ids": [s.shock_id for s in relevant_shocks],
            "strained_edge_ids": strained_edge_ids,
        }
        sha = hashlib.sha256(
            json.dumps(digest_payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

        report = LazyCatchUpReport(
            entity_id=entity_id,
            sleep_turn=sleep_t,
            wake_turn=current_turn,
            elapsed_turns=elapsed,
            climate_weight_deltas=climate_deltas,
            alignment_weight_delta=align_delta,
            applied_shock_ids=[s.shock_id for s in relevant_shocks],
            added_scars=added_scars,
            strained_edge_ids=strained_edge_ids,
            catchup_sha256=sha,
        )
        return next_registry, next_rec, report
