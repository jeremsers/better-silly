"""Modèles Pydantic v2 du noyau cognitif — TAX-01.1.

Contient :
- `SimulationHyperparams` (20 hyperparamètres sérialisables JSON/YAML avec bornes et hash déterministe)
- `CognitiveModuleSwitches` (interrupteurs d'ablation pour AUDIT-01)
- `AxisState` & `EntityCognitiveState` (règle stricte des 7 coordonnées et hystérésis rho_7)
- Structures de trace complètes (`TurnCognitiveTrace`) sérialisables JSON sans perte.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.schemas.taxonomy import ALL_COORDINATES, GridName, get_coordinate

EcologicalRole = Literal["pilier", "opportuniste", "dissident", "observateur"]
CutDomain = Literal["epistemic", "relational", "pragmatic", "moral"]
RegimeBand = Literal["low", "medium", "high"]
CognitiveMode = Literal["EMULATION", "AMPLIFICATION"]
AxisPolarityMode = Literal["BIPOLAR", "UNIDIRECTIONAL"]


class CognitiveModuleSwitches(BaseModel):
    """Interrupteurs d'ablation individuels des étages cognitifs (AUDIT-01)."""

    model_config = ConfigDict(extra="forbid")

    signed_projection: bool = True
    situated_intelligence: bool = True
    dual_integral: bool = True
    binary_gate: bool = True
    parallax: bool = True
    lying_friction: bool = True
    lazy_hydration: bool = True


# Plages de référence des hyperparamètres scalaires pour les balayages OFAT / 2D / LHS.
HYPERPARAM_RANGES: dict[str, tuple[float, float]] = {
    "repetition_penalty_alpha": (2.0, 6.0),
    "niche_compensation_boost": (1.5, 3.5),
    "alignment_hysteresis_rho": (0.80, 0.95),
    "intelligence_floor_alpha": (0.20, 0.50),
    "cognitive_load_beta": (0.10, 0.40),
    "perceptual_noise_sigma": (0.00, 0.14),
    "projection_threshold": (0.15, 0.35),
    "bipolar_gain_kappa": (2.0, 8.0),
    "weight_lr": (0.04, 0.24),
    "alignment_lr": (0.005, 0.05),
    "satiety_impulse": (0.15, 0.55),
    "satiety_decay": (0.20, 0.80),
    "working_memory_lambda": (0.30, 0.75),
    "stress_lambda_boost": (0.00, 0.25),
    "domain_mask_strength": (0.50, 0.90),
    "theta_base_scale": (0.10, 0.50),
    "stake_cost_gamma": (0.20, 0.60),
    "lying_friction_cost": (0.10, 0.30),
    "inheritance_ratio": (0.40, 0.75),
    "milestone_delta_threshold": (0.38, 0.66),
    "lazy_wake_threshold": (0.35, 0.75),
    # --- v2.1 : Bivalence, Couture & Psychologie ---
    "seam_guard_margin": (0.04, 0.16),
    "expectation_ema_alpha": (0.15, 0.65),
    "update_shock_threshold": (0.15, 0.45),
    "epistemic_pain_threshold": (0.25, 0.65),
    "satiety_pain_inhibition": (0.20, 0.95),
    # --- v2.1 Sprint 4 : Contrôle Sub-Linguistique (Activation Steering) ---
    "steering_alpha_budget": (0.0, 1.0),
}


class SimulationHyperparams(BaseModel):
    """Structure unique et sérialisable regroupant les 20 hyperparamètres de v2.0.0."""

    model_config = ConfigDict(extra="forbid")

    # --- Groupe 1 : Grilles & Solveur (3) ---
    repetition_penalty_alpha: float = Field(default=4.0, ge=2.0, le=6.0)
    niche_compensation_boost: float = Field(default=2.5, ge=1.5, le=3.5)
    alignment_hysteresis_rho: float = Field(default=0.90, ge=0.80, le=0.95)

    # --- Groupe 2 : Intelligence Située & Budget Cognitif (5) ---
    intelligence_floor_alpha: float = Field(default=0.35, ge=0.20, le=0.50)
    cognitive_load_beta: float = Field(default=0.25, ge=0.10, le=0.40)
    perceptual_noise_sigma: float = Field(default=0.06, ge=0.00, le=0.18)
    intelligence_thresholds: tuple[float, float] = Field(default=(0.28, 0.46))
    thinking_budget_bounds: tuple[int, int, int] = Field(default=(0, 128, 256))

    # --- Groupe 3 : Projection Bipolaire & Satiété ---
    # Seuil purement représentationnel (Transmission + X-Ray, sans masquage numérique dans J_total).
    projection_threshold: float = Field(default=0.22, ge=0.15, le=0.35)
    # Gain différentiel bipolaire : s_k = clip(kappa * (cos(x, e_pos) - cos(x, e_neg)), -1, +1).
    bipolar_gain_kappa: float = Field(default=3.1, ge=1.0, le=10.0)
    weight_lr: float = Field(default=0.12, ge=0.01, le=0.50)
    alignment_lr: float = Field(default=0.02, ge=0.001, le=0.10)
    satiety_impulse: float = Field(default=0.40, ge=0.05, le=1.00)
    satiety_decay: float = Field(default=0.50, ge=0.05, le=0.95)

    # --- Groupe 4 : Intégrale Duale & Seuils (6) ---
    working_memory_lambda: float = Field(default=0.45, ge=0.30, le=0.75)
    stress_lambda_boost: float = Field(default=0.15, ge=0.00, le=0.25)
    domain_mask_strength: float = Field(default=0.75, ge=0.50, le=0.90)
    theta_base_scale: float = Field(default=0.25, ge=0.10, le=0.50)
    stake_cost_gamma: float = Field(default=0.35, ge=0.20, le=0.60)
    lying_friction_cost: float = Field(default=0.15, ge=0.10, le=0.30)

    # --- Groupe 5 : Simulation CIV-01 (4 champs regroupés en 3 lignes du tableau -> 20 entrées / 23 champs) ---
    num_generations: int = Field(default=4, ge=1, le=20)
    cycles_per_gen: int = Field(default=5, ge=1, le=30)
    inheritance_ratio: float = Field(default=0.60, ge=0.40, le=0.75)
    milestone_delta_threshold: float = Field(default=0.52, ge=0.20, le=0.80)
    # --- Groupe 6 : Hydratation Paresseuse & Réveil LAZY-01 ---
    lazy_wake_threshold: float = Field(default=0.55, ge=0.25, le=0.85)

    # --- Groupe 7 (v2.1) : Bivalence Cognitive, Anti-Fermeture & Psychologie PNJ ---
    cognitive_mode: CognitiveMode = "EMULATION"
    seam_guard_margin: float = Field(default=0.08, ge=0.01, le=0.25)
    max_density_ceiling: float = Field(default=0.98, ge=0.90, le=0.99)
    expectation_ema_alpha: float = Field(default=0.35, ge=0.05, le=0.90)
    update_shock_threshold: float = Field(default=0.25, ge=0.05, le=0.75)
    epistemic_pain_threshold: float = Field(default=0.45, ge=0.10, le=0.85)
    satiety_pain_inhibition: float = Field(default=0.85, ge=0.0, le=1.0)
    # --- Groupe 8 (v2.1 Sprint 4) : Activation Steering (0.0 = NullSteerer / inactif par défaut) ---
    steering_alpha_budget: float = Field(default=0.0, ge=0.0, le=2.0)

    @model_validator(mode="after")
    def _validate_tuples(self) -> SimulationHyperparams:
        low, high = self.intelligence_thresholds
        if not (0.0 < low < high < 1.0):
            raise ValueError(
                f"intelligence_thresholds must satisfy 0 < low < high < 1, got {self.intelligence_thresholds}"
            )
        b_low, b_mid, b_high = self.thinking_budget_bounds
        if not (0 <= b_low <= b_mid <= b_high <= 2048):
            raise ValueError(
                f"thinking_budget_bounds must be ordered in [0, 2048], got {self.thinking_budget_bounds}"
            )
        if self.alignment_lr > self.weight_lr:
            raise ValueError("alignment_lr must not exceed weight_lr (ethical hysteresis invariant)")
        return self

    def to_canonical_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    def to_json(self) -> str:
        return json.dumps(self.to_canonical_dict(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str) -> SimulationHyperparams:
        return cls.model_validate_json(raw)

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.to_canonical_dict(), sort_keys=True, allow_unicode=True)

    @classmethod
    def from_yaml(cls, raw: str) -> SimulationHyperparams:
        data = yaml.safe_load(raw)
        return cls.model_validate(data)

    def config_hash(self) -> str:
        return hashlib.sha256(self.to_json().encode("utf-8")).hexdigest()[:16]


class AxisState(BaseModel):
    """État continu d'un des 7 axes d'une entité."""

    model_config = ConfigDict(extra="forbid")

    coord_id: str
    grid: GridName
    row: int = Field(ge=0, le=2)
    col: int = Field(ge=0, le=2)
    anchor_phrase: str = Field(min_length=1)
    anchor_neg: str = Field(default="")
    short_label: str = Field(default="")
    weight: float = Field(ge=0.0, le=1.0)
    density: float = Field(ge=0.0, le=1.0)
    satiety: float = Field(default=0.0, ge=0.0, le=1.0)
    baseline_weight: float = Field(ge=0.0, le=1.0)
    # v2.1 (COG-01.2) : typage explicite BIPOLAR [-1, +1] vs UNIDIRECTIONAL [0, 1]
    polarity_mode: AxisPolarityMode = "BIPOLAR"
    ambient_floor: float = Field(default=0.20, ge=-1.0, le=0.95)
    kappa_uni: float = Field(default=2.5, ge=0.5, le=10.0)

    @model_validator(mode="after")
    def _validate_coord_spec(self) -> AxisState:
        if self.coord_id not in ALL_COORDINATES:
            raise ValueError(f"Invalid coordinate id: {self.coord_id!r}")
        spec = get_coordinate(self.coord_id)
        if (self.grid, self.row, self.col) != (spec.grid, spec.row, spec.col):
            raise ValueError(
                f"Coordinate {self.coord_id} belongs to ({spec.grid}, row={spec.row}, col={spec.col}), "
                f"got ({self.grid}, row={self.row}, col={self.col})"
            )
        if not self.anchor_neg.strip():
            self.anchor_neg = spec.default_anchor_neg
        if not self.short_label.strip():
            self.short_label = spec.default_short_label
        return self

    @classmethod
    def from_coord(
        cls,
        coord_id: str,
        *,
        weight: float,
        density: float,
        anchor_phrase: str | None = None,
        anchor_neg: str | None = None,
        short_label: str | None = None,
        satiety: float = 0.0,
        baseline_weight: float | None = None,
        polarity_mode: AxisPolarityMode = "BIPOLAR",
        ambient_floor: float = 0.20,
        kappa_uni: float = 2.5,
    ) -> AxisState:
        spec = get_coordinate(coord_id)
        return cls(
            coord_id=spec.coord_id,
            grid=spec.grid,
            row=spec.row,
            col=spec.col,
            anchor_phrase=anchor_phrase or spec.default_anchor,
            anchor_neg=anchor_neg or spec.default_anchor_neg,
            short_label=short_label or spec.default_short_label,
            weight=weight,
            density=density,
            satiety=satiety,
            baseline_weight=weight if baseline_weight is None else baseline_weight,
            polarity_mode=polarity_mode,
            ambient_floor=ambient_floor,
            kappa_uni=kappa_uni,
        )


class EntityCognitiveState(BaseModel):
    """État cognitif complet d'un agent (règle stricte des 7 coordonnées)."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    axes: list[AxisState]
    base_intelligence: float = Field(ge=0.0, le=1.0)
    base_threshold: float = Field(ge=-1.0, le=1.0)
    base_lambda: float = Field(ge=0.0, le=0.90)
    ecological_role: EcologicalRole = "opportuniste"
    lying_friction: float = Field(default=0.0, ge=0.0, le=2.0)
    dissonance_load: float = Field(default=0.0, ge=0.0, le=2.0)
    update_shock_load: float = Field(default=0.0, ge=0.0, le=2.0)
    previous_subspace: list[str] = Field(default_factory=list)
    target_projection_history: dict[str, dict[str, float]] = Field(default_factory=dict)
    target_expectation_ema: dict[str, float] = Field(default_factory=dict)
    faction: str = "neutre"
    lineage: str = ""
    historical_scars: list[str] = Field(default_factory=list)
    is_materialized: bool = True
    allow_eroded_alignment: bool = False

    @model_validator(mode="after")
    def _validate_seven_axes(self) -> EntityCognitiveState:
        if len(self.axes) != 7:
            raise ValueError(f"EntityCognitiveState requires exactly 7 axes, got {len(self.axes)}")
        narrative_rows: set[int] = set()
        social_rows: set[int] = set()
        alignment_axes: list[AxisState] = []
        seen_ids: set[str] = set()

        for axis in self.axes:
            if axis.coord_id in seen_ids:
                raise ValueError(f"Duplicate coordinate id: {axis.coord_id}")
            seen_ids.add(axis.coord_id)
            if axis.grid == "narrative":
                if axis.row in narrative_rows:
                    raise ValueError(f"Multiple narrative coordinates on row {axis.row}")
                narrative_rows.add(axis.row)
            elif axis.grid == "social":
                if axis.row in social_rows:
                    raise ValueError(f"Multiple social coordinates on row {axis.row}")
                social_rows.add(axis.row)
            elif axis.grid == "alignment":
                alignment_axes.append(axis)

        if narrative_rows != {0, 1, 2}:
            raise ValueError(f"NARRATIVE_GRID requires 1 coordinate per row {{0,1,2}}, got {sorted(narrative_rows)}")
        if social_rows != {0, 1, 2}:
            raise ValueError(f"SOCIAL_GRID requires 1 coordinate per row {{0,1,2}}, got {sorted(social_rows)}")
        if len(alignment_axes) != 1:
            raise ValueError(f"ALIGNMENT_GRID requires exactly 1 coordinate, got {len(alignment_axes)}")

        align = alignment_axes[0]
        if not self.allow_eroded_alignment and not (0.85 <= align.density <= 0.95):
            raise ValueError(
                f"Alignment axis density rho_7 must be in [0.85, 0.95] by default, got {align.density}"
            )
        return self

    def axis_by_id(self, coord_id: str) -> AxisState:
        for axis in self.axes:
            if axis.coord_id == coord_id:
                return axis
        raise KeyError(f"Axis {coord_id!r} not present on entity {self.entity_id}")

    def coord_ids(self) -> list[str]:
        return [a.coord_id for a in self.axes]

    def alignment_axis(self) -> AxisState:
        return next(a for a in self.axes if a.grid == "alignment")

    def mean_density(self) -> float:
        return sum(a.density for a in self.axes) / len(self.axes)


class CognitiveRegime(BaseModel):
    """Bande passante cognitive et paramètres System 1 / System 2 pilotés par I_eff."""

    model_config = ConfigDict(extra="forbid")

    band: RegimeBand
    i_eff: float = Field(ge=0.0, le=1.0)
    resolution_integral: float = Field(ge=0.0, le=1.0)
    cognitive_charge: float = Field(ge=0.0)
    k: Literal[1, 2, 3]
    parallax_enabled: bool
    rag_top_k: int = Field(ge=1)
    history_turns: int = Field(ge=1)
    noise_sigma: float = Field(ge=0.0)
    effective_projection_threshold: float = Field(ge=0.0, le=1.0)
    thinking_budget: int = Field(ge=0)
    max_tokens: int = Field(gt=0)
    max_temperature: float = Field(default=0.85, ge=0.0, le=0.85)


class ActiveAxisEntry(BaseModel):
    """Un axe appartenant au sous-espace actif fermé S(T)."""

    model_config = ConfigDict(extra="forbid")

    coord_id: str
    grid: GridName
    anchor_phrase: str
    short_label: str = ""
    raw_projection: float = Field(ge=-1.0, le=1.0)
    perceived_projection: float = Field(ge=-1.0, le=1.0)
    noise_delta: float
    activation: float = Field(ge=0.0)
    is_blind_spot: bool
    weight: float
    density: float
    satiety: float


class DualIntegralResult(BaseModel):
    """Sortie de l'Étage 4 : intégrale duale J_global / J_actif / J_total."""

    model_config = ConfigDict(extra="forbid")

    domain: CutDomain
    j_global: float = Field(ge=-1.0, le=1.0)
    j_active: float = Field(ge=-1.0, le=1.0)
    j_total: float = Field(ge=-1.0, le=1.0)
    lambda_eff: float = Field(ge=0.0, le=0.90)
    hot_dissonance: bool
    domain_mask: dict[str, float]


class SeamHoldDirective(BaseModel):
    """COG-01.1 — Directive d'anti-fermeture sémantique émise en zone de couture (mode AMPLIFICATION)."""

    model_config = ConfigDict(extra="forbid")

    active: bool = True
    margin: float = Field(ge=0.0)
    seam_guard_margin: float = Field(gt=0.0)
    blocking_reason: str
    flip_conditions: list[str] = Field(default_factory=list)


class TopologicalSignature(BaseModel):
    """COG-01.3 — Signature topologique agnostique du vocabulaire métier (plafond Halford K <= 3)."""

    model_config = ConfigDict(extra="forbid")

    k_active: int = Field(ge=1, le=3)
    polarities: list[Literal["+", "-", "0"]] = Field(default_factory=list, max_length=3)
    dissonance_product_sign: Literal[-1, 0, 1] = 0
    hot_dissonance: bool = False
    delta_parallax: float = Field(default=0.0, ge=0.0)
    delta_theta: float = 0.0
    in_seam_zone: bool = False


class UpdateDeltaResult(BaseModel):
    """PSY-01.1 — Dérivée d'actualisation émotionnelle Delta_act = J_total - J_exp."""

    model_config = ConfigDict(extra="forbid")

    target_key: str
    j_expected_before: float | None = None
    j_expected_after: float
    delta_act: float = 0.0
    shock_kind: Literal["none", "negative_shock", "positive_surprise"] = "none"
    charge_spike: float = Field(default=0.0, ge=0.0)
    theta_relief: float = Field(default=0.0, ge=0.0)
    lambda_boost: float = Field(default=0.0, ge=0.0)


class BinaryGateResult(BaseModel):
    """Sortie de l'Étage 5 : porte binaire universelle, coût de mensonge & anti-fermeture."""

    model_config = ConfigDict(extra="forbid")

    theta_base: float
    theta_eff: float
    stake_cost: float
    delta_theta: float
    internal_verdict: bool
    public_verdict: bool
    hesitation: bool
    is_lying: bool
    lying_friction_added: float
    is_seam_zone: bool
    seam_hold: SeamHoldDirective | None = None


class ParallaxResult(BaseModel):
    """Sortie de l'Étage 6 : parallaxe cognitive Delta_parallaxe."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    target_id: str | None = None
    previous_subspace: list[str] = Field(default_factory=list)
    current_subspace: list[str] = Field(default_factory=list)
    subspace_rotated: bool = False
    previous_mean_projection: float | None = None
    current_mean_projection: float | None = None
    delta_parallax: float = Field(default=0.0, ge=0.0)
    polarity_inverted: bool = False


class TurnCognitiveTrace(BaseModel):
    """Trace JSON exhaustive des 7 étages CPU d'un tour (audit + X-Ray)."""

    model_config = ConfigDict(extra="forbid")

    entity_id: str
    entity_name: str
    turn_index: int
    seed: int
    input_text: str
    target_id: str | None = None
    domain: CutDomain
    stake_cost: float
    social_pressure: float
    switches: CognitiveModuleSwitches
    hyperparams_hash: str
    raw_projections: dict[str, float]
    perceived_projections: dict[str, float]
    noise_deltas: dict[str, float]
    activations: dict[str, float]
    blind_spots: list[str]
    regime: CognitiveRegime
    active_subspace: list[ActiveAxisEntry]
    dual_integral: DualIntegralResult
    binary_gate: BinaryGateResult
    parallax: ParallaxResult
    replaced_planks: list[dict[str, str]] = Field(default_factory=list)
    transmission_block: str = ""
    polarity_pattern: str = ""
    relative_color_label: str = ""
    llm_params: dict[str, Any] = Field(default_factory=dict)
    # Extensions v2.1 (COG-01 & PSY-01, rétrocompatibles)
    cognitive_mode: CognitiveMode = "EMULATION"
    topological_signature: TopologicalSignature | None = None
    update_delta: UpdateDeltaResult | None = None
    epistemic_pain_by_axis: dict[str, float] = Field(default_factory=dict)
    effective_satiety_impulse: float | None = None
