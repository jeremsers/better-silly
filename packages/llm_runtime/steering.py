"""Interface de Contrôle Sub-Linguistique (`BaseSteeringAdapter` & `NullSteerer`) — STEER-01.1.

Garanties :
- `NullSteerer` par défaut (`steering_alpha_budget = 0.0`, `0 Mo` VRAM, coût nul, zéro champ injecté).
- Zéro modification des poids GGUF : orientation pure par vecteurs de contrôle externes validés par SHA-256.
- Rejet déterministe (`ValueError`) si `sum(|alpha_i|) > alpha_budget`.
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CONTROL_VECTOR_NAMES: tuple[str, ...] = (
    "v_defensive_restraint",
    "v_cognitive_tension",
    "v_analytical_precision",
    "v_oblique_subtext",
)

SteeringMode = Literal["null", "control_vector", "prompt_modulation_fallback"]


class SteeringVectorSpec(BaseModel):
    """Spécification versionnée d'un vecteur de contrôle dans `models/control_vectors/manifest.json`."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str = ""
    layer_start: int = Field(default=12, ge=0)
    layer_end: int = Field(default=24, ge=0)
    file_path: str = ""
    sha256: str = Field(min_length=16)
    contrastive_pairs_sha256: str = Field(default="")
    status: Literal["extracted_binary", "manifest_ready_fallback"] = "manifest_ready_fallback"


class SteeringPayload(BaseModel):
    """Enveloppe validée transmise à `LlamaCppConnector` lorsque `steering_alpha_budget > 0`."""

    model_config = ConfigDict(extra="forbid")

    alpha_budget: float = Field(ge=0.0, le=2.0)
    gains: dict[str, float] = Field(default_factory=dict)
    vector_paths: dict[str, str] = Field(default_factory=dict)
    layer_range: tuple[int, int] | None = None
    mode: SteeringMode = "control_vector"

    @model_validator(mode="after")
    def _validate_budget_and_names(self) -> SteeringPayload:
        for name in self.gains:
            if name not in CONTROL_VECTOR_NAMES:
                raise ValueError(f"Unknown control vector {name!r}. Allowed: {CONTROL_VECTOR_NAMES}")
        l1_norm = sum(abs(float(v)) for v in self.gains.values())
        if self.alpha_budget <= 0.0 and l1_norm > 0.0:
            raise ValueError(
                f"Non-zero steering gains ({l1_norm:.4f}) forbidden when steering_alpha_budget == 0.0"
            )
        if l1_norm > self.alpha_budget + 1e-9:
            raise ValueError(
                f"Steering L1 norm {l1_norm:.6f} exceeds alpha_budget {self.alpha_budget:.6f}"
            )
        return self

    def l1_norm(self) -> float:
        return round(sum(abs(float(v)) for v in self.gains.values()), 6)

    def active_gains(self, eps: float = 1e-6) -> dict[str, float]:
        return {k: round(float(v), 6) for k, v in self.gains.items() if abs(float(v)) > eps}

    def to_llama_server_entries(self) -> list[dict[str, object]]:
        """Sérialise les entrées `control_vectors` compatibles `llama-server`."""
        entries: list[dict[str, object]] = []
        for name, scale in sorted(self.active_gains().items()):
            path = self.vector_paths.get(name, f"models/control_vectors/{name}.gguf")
            entries.append({"name": name, "path": path, "scale": scale})
        return entries


class BaseSteeringAdapter(ABC):
    """Contrat abstrait d'un adaptateur de contrôle sub-linguistique (`packages/llm_runtime`)."""

    @abstractmethod
    def build_payload(
        self,
        gains: dict[str, float],
        *,
        alpha_budget: float,
    ) -> SteeringPayload | None:
        """Construit un `SteeringPayload` validé ou `None` si le steering est désactivé."""

    @staticmethod
    def compute_file_sha256(path: Path | str) -> str:
        h = hashlib.sha256()
        with Path(path).open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()


class NullSteerer(BaseSteeringAdapter):
    """Implémentation par défaut (`0 Mo` VRAM, coût nul) : n'injecte jamais aucun champ steering."""

    def build_payload(
        self,
        gains: dict[str, float],
        *,
        alpha_budget: float,
    ) -> SteeringPayload | None:
        return None


class ManifestSteeringAdapter(BaseSteeringAdapter):
    """Adaptateur vérifiant les empreintes SHA-256 du manifeste avant toute activation steering."""

    def __init__(self, manifest_path: Path | str = "models/control_vectors/manifest.json") -> None:
        self.manifest_path = Path(manifest_path)
        self.specs: dict[str, SteeringVectorSpec] = {}
        self.server_per_request_supported: bool = False
        self.load_and_verify_manifest()

    def load_and_verify_manifest(self) -> dict[str, SteeringVectorSpec]:
        """Charge `manifest.json` et vérifie l'intégrité SHA-256 de chaque entrée avant chargement."""
        if not self.manifest_path.exists():
            raise FileNotFoundError(f"Control vectors manifest not found: {self.manifest_path}")
        raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self.server_per_request_supported = bool(
            (raw.get("llama_server_compatibility") or {}).get("per_request_http_control_vectors", False)
        )
        vectors = raw.get("vectors") or {}
        verified: dict[str, SteeringVectorSpec] = {}
        for name, spec_data in vectors.items():
            spec = SteeringVectorSpec.model_validate(spec_data)
            if spec.name != name:
                raise ValueError(f"Manifest key {name!r} does not match spec.name {spec.name!r}")
            if spec.status == "extracted_binary":
                bin_path = Path(spec.file_path)
                if not bin_path.exists():
                    raise FileNotFoundError(f"Control vector binary missing: {bin_path}")
                actual_sha = self.compute_file_sha256(bin_path)
                if actual_sha != spec.sha256:
                    raise ValueError(
                        f"SHA-256 mismatch for control vector {name!r}: expected {spec.sha256}, got {actual_sha}"
                    )
            else:
                # Vérifie l'intégrité SHA-256 déterministe des paires contrastives versionnées dans le manifeste
                pairs_blob = (raw.get("contrastive_pairs") or {}).get(name)
                if pairs_blob is not None:
                    expected_pairs_sha = hashlib.sha256(
                        json.dumps(pairs_blob, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                    ).hexdigest()
                    if spec.contrastive_pairs_sha256 and spec.contrastive_pairs_sha256 != expected_pairs_sha:
                        raise ValueError(
                            f"SHA-256 mismatch for contrastive pairs of {name!r}: "
                            f"expected {spec.contrastive_pairs_sha256}, got {expected_pairs_sha}"
                        )
            verified[name] = spec
        self.specs = verified
        return verified

    def build_payload(
        self,
        gains: dict[str, float],
        *,
        alpha_budget: float,
    ) -> SteeringPayload | None:
        if alpha_budget <= 0.0:
            return None
        # Rejet déterministe immédiat si sum(|alpha_i|) > alpha_budget
        mode: SteeringMode = (
            "control_vector"
            if self.server_per_request_supported
            and all(s.status == "extracted_binary" for s in self.specs.values())
            else "prompt_modulation_fallback"
        )
        vector_paths = {name: spec.file_path for name, spec in self.specs.items()}
        layer_range = (
            (min(s.layer_start for s in self.specs.values()), max(s.layer_end for s in self.specs.values()))
            if self.specs
            else None
        )
        return SteeringPayload(
            alpha_budget=alpha_budget,
            gains=gains,
            vector_paths=vector_paths,
            layer_range=layer_range,
            mode=mode,
        )
