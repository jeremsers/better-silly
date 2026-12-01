"""Schéma déclaratif `AuditProfile` à double interrupteur — AUDIT-01.1.

Permet d'activer/désactiver chaque étage cognitif (tests d'ablation), de verrouiller
tous les adaptateurs VN sur `NullAdapter` par défaut, et de configurer les balayages
OFAT, Pairwise 2D Grid, Latin Hypercube ou Ablation sur seeds maîtresses appariées (CRN).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.schemas.cognitive import (
    HYPERPARAM_RANGES,
    CognitiveModuleSwitches,
    SimulationHyperparams,
)

SweepMode = Literal["ofat", "pairwise_2d", "latin_hypercube", "ablation", "ofat_and_2d"]
EmbedderMode = Literal["mock", "bge_m3"]
AuditKind = Literal[
    "cognitive_probes",
    "civ_simulation",
    "lazy_lifecycle",
    "audit02_suite",
    "exocortex_topology",
    "steering_blind_ab",
]


def archive_generation(version: str) -> str:
    """Normalise un identifiant de version vers le dossier racine d'archive (`v2.0.0-*` -> `v2`)."""
    v = (version or "").strip()
    if v.startswith("v2"):
        return "v2"
    if v.startswith("v1"):
        return "v1"
    return v or "v2"


def infer_sprint_slug(
    audit_id: str,
    audit_kind: AuditKind = "cognitive_probes",
    probes: list[str] | None = None,
) -> str:
    """Déduit le dossier canonique `sprint_X_<slug>` si `sprint_slug` n'est pas explicite dans le profil."""
    aid = (audit_id or "").lower()
    plist = [p.lower() for p in (probes or [])]
    if audit_kind == "steering_blind_ab" or "v21_sprint4" in aid or "steering" in aid or "steering_ablation_ab" in plist:
        return "sprint_4_activation_steering"
    if audit_kind == "exocortex_topology" or "v21_sprint3" in aid or "exocortex" in aid or "exocortex_topology_probe" in plist:
        return "sprint_3_exocortex_compiler"
    if "v21_sprint2" in aid or "update_delta_shock" in plist or "satiety_inhibition_pain" in plist:
        return "sprint_2_bivalence_psychologie"
    if audit_kind == "civ_simulation" or aid.startswith("sprint2") or "civ" in aid:
        return "sprint_2_civ01"
    if audit_kind == "lazy_lifecycle" or aid.startswith("sprint3") or "lazy" in aid or "sfx" in aid or "lazy_hydration" in plist:
        return "sprint_3_lazy01"
    if audit_kind == "audit02_suite" or aid.startswith("sprint4") or "ui02" in aid or "audit02" in aid or "multimodal" in aid:
        return "sprint_4_ui02_audit02"
    return "sprint_1_tax01_audit01"


class VnAdapterSwitches(BaseModel):
    """Tableau d'interrupteurs VN — tous à `False` (NullAdapter) par défaut en Sprint 1."""

    model_config = ConfigDict(extra="forbid")

    comfyui_scene: bool = False
    comfyui_npc: bool = False
    tts_voice: bool = False
    bgm_music: bool = False
    sfx_triggers: bool = False

    def any_enabled(self) -> bool:
        return any(
            (
                self.comfyui_scene,
                self.comfyui_npc,
                self.tts_voice,
                self.bgm_music,
                self.sfx_triggers,
            )
        )


class AblationVariant(BaseModel):
    """Variante nommée pour comparaison appariée / Blind A/B."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    flat_prompt_baseline: bool = False
    switches: CognitiveModuleSwitches = Field(default_factory=CognitiveModuleSwitches)
    hyperparam_overrides: dict[str, Any] = Field(default_factory=dict)


class SweepConfig(BaseModel):
    """Configuration du plan d'expérience apparié (Common Random Numbers)."""

    model_config = ConfigDict(extra="forbid")

    mode: SweepMode = "ofat"
    hyperparams: list[str] = Field(
        default_factory=lambda: [
            "working_memory_lambda",
            "theta_base_scale",
            "stake_cost_gamma",
            "perceptual_noise_sigma",
            "satiety_decay",
        ]
    )
    levels: Literal[3, 5] = 5
    pairs: list[tuple[str, str]] = Field(default_factory=list)
    lhs_samples: int = Field(default=200, ge=10, le=2000)
    lhs_seed: int = 202601
    seeds: list[int] = Field(default_factory=lambda: [101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212])
    seam_llm_replicates: int = Field(default=1, ge=1, le=5)

    @model_validator(mode="after")
    def _validate_specs(self) -> SweepConfig:
        if not self.seeds:
            raise ValueError("sweep_config.seeds must contain at least one master seed")
        valid_hps = set(HYPERPARAM_RANGES.keys())
        for hp in self.hyperparams:
            if hp not in valid_hps:
                raise ValueError(f"Unknown sweepable hyperparameter: {hp!r}. Allowed: {sorted(valid_hps)}")
        for a, b in self.pairs:
            if a not in valid_hps or b not in valid_hps:
                raise ValueError(f"Unknown hyperparameter in pair ({a!r}, {b!r})")
            if a == b:
                raise ValueError(f"Pairwise 2D sweep requires two distinct hyperparameters, got ({a!r}, {b!r})")
        if self.mode in ("pairwise_2d", "ofat_and_2d") and not self.pairs:
            raise ValueError(f"mode={self.mode!r} requires at least one entry in sweep_config.pairs")
        return self


class AuditProfile(BaseModel):
    """Profil déclaratif YAML/JSON d'une campagne d'audit."""

    model_config = ConfigDict(extra="forbid")

    audit_id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9_\-]+$")
    version: str = Field(default="v2.0.0-civilizational-seed", min_length=1, pattern=r"^[a-zA-Z0-9._\-]+$")
    sprint_slug: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_\-]+$")
    audit_kind: AuditKind = "cognitive_probes"
    description: str = ""
    cpu_only: bool = True
    embedder_mode: EmbedderMode = "mock"
    bge_m3_model_dir: str = "models/bge-m3-onnx"
    llama_server_url: str = "http://127.0.0.1:8080"
    output_root: str = "audits/runs"
    archive_root: str | None = "roadmap/audit"
    civ_founding_phrases: list[str] = Field(
        default_factory=lambda: ["L'Empire du Sceau contre le Conclave des Cendres"]
    )
    civ_population_size: int = Field(default=28, ge=24, le=32)
    base_hyperparams: SimulationHyperparams = Field(default_factory=SimulationHyperparams)
    cognitive_modules: CognitiveModuleSwitches = Field(default_factory=CognitiveModuleSwitches)
    ablation_variants: list[AblationVariant] = Field(default_factory=list)
    vn_adapters: VnAdapterSwitches = Field(default_factory=VnAdapterSwitches)
    probes: list[str] = Field(
        default_factory=lambda: [
            "anti_sycophancy",
            "framing_flip_and_regret",
            "parallax_3_turns",
            "lying_under_pressure",
            "situated_intelligence_trap",
        ]
    )
    sweep_config: SweepConfig = Field(default_factory=SweepConfig)

    def resolved_archive_generation(self) -> str:
        return archive_generation(self.version)

    def resolved_sprint_slug(self) -> str:
        return self.sprint_slug or infer_sprint_slug(self.audit_id, self.audit_kind, self.probes)

    @classmethod
    def from_file(cls, path: Path | str) -> AuditProfile:
        p = Path(path)
        raw = p.read_text(encoding="utf-8")
        if p.suffix.lower() == ".json":
            return cls.model_validate_json(raw)
        data = yaml.safe_load(raw)
        return cls.model_validate(data)

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.model_dump(mode="json"), sort_keys=False, allow_unicode=True)

    def write_yaml(self, path: Path | str) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.to_yaml(), encoding="utf-8")
