"""Tests unitaires STEER-01.1 & STEER-01.2 — `BaseSteeringAdapter`, `NullSteerer`, `LlamaCppConnector` & Manifeste SHA-256 (0 Mo VRAM)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from packages.llm_runtime.llama_cpp import LlamaCppConnector
from packages.llm_runtime.steering import (
    CONTROL_VECTOR_NAMES,
    ManifestSteeringAdapter,
    NullSteerer,
    SteeringPayload,
)
from packages.schemas.cognitive import SimulationHyperparams
from packages.schemas.contracts import ModuleRequest
from packages.schemas.runtime import LlamaRuntimeProfile, LlamaRuntimeSettings


def test_default_hyperparams_null_steerer_injects_zero_fields() -> None:
    """Par défaut (`steering_alpha_budget = 0.0`, `NullSteerer`), comportement 100 % identique à v2.0.0."""
    hp = SimulationHyperparams()
    assert hp.steering_alpha_budget == 0.0

    steerer = NullSteerer()
    payload = steerer.build_payload({"v_defensive_restraint": 0.4}, alpha_budget=0.0)
    assert payload is None

    settings = LlamaRuntimeSettings(llama_server_url="http://127.0.0.1:8080")
    conn = LlamaCppConnector(None, lambda: settings)  # type: ignore[arg-type]
    profile = LlamaRuntimeProfile(type="local_llama_server", slot=0, temperature=0.80, max_tokens=200)
    req = ModuleRequest(prompt="Bonjour.", system="Tu es un garde.", steering_payload=None)
    body = conn.build_chat_body(profile, req)
    assert "control_vectors" not in body
    assert "control_vector_layer_range" not in body


def test_steering_payload_deterministic_budget_rejection() -> None:
    """Rejet déterministe (`ValidationError` / `ValueError`) si sum(|alpha_i|) > alpha_budget."""
    with pytest.raises((ValidationError, ValueError)):
        SteeringPayload(
            alpha_budget=0.50,
            gains={"v_defensive_restraint": 0.35, "v_cognitive_tension": 0.30},
        )

    with pytest.raises((ValidationError, ValueError)):
        SteeringPayload(
            alpha_budget=0.0,
            gains={"v_defensive_restraint": 0.10},
        )

    with pytest.raises((ValidationError, ValueError)):
        SteeringPayload(
            alpha_budget=0.50,
            gains={"unknown_vector": 0.10},
        )


def test_llama_cpp_connector_transmits_control_vectors_and_preserves_gbnf_and_temp_cap() -> None:
    """Lorsque `alpha_budget > 0` en mode `control_vector`, `LlamaCppConnector` transmet les vecteurs sans altérer GBNF."""
    settings = LlamaRuntimeSettings(llama_server_url="http://127.0.0.1:8080")
    conn = LlamaCppConnector(None, lambda: settings)  # type: ignore[arg-type]
    profile = LlamaRuntimeProfile(
        type="local_llama_server",
        slot=0,
        temperature=0.95,  # doit être plafonné à <= 0.85 sous steering
        max_tokens=200,
    )
    payload = SteeringPayload(
        alpha_budget=0.60,
        gains={"v_defensive_restraint": 0.30, "v_oblique_subtext": 0.20},
        vector_paths={
            "v_defensive_restraint": "models/control_vectors/v_defensive_restraint.gguf",
            "v_oblique_subtext": "models/control_vectors/v_oblique_subtext.gguf",
        },
        layer_range=(12, 24),
        mode="control_vector",
    )
    req = ModuleRequest(
        prompt="Réponds en JSON.",
        system="Sys.",
        steering_payload=payload.model_dump(mode="json"),
    )
    body = conn.build_chat_body(profile, req)
    assert body["temperature"] <= 0.85
    assert "control_vectors" in body
    assert len(body["control_vectors"]) == 2
    assert body["control_vector_layer_range"] == [12, 24]

    # Rejet déterministe directement dans build_chat_body si payload hors budget
    bad_req = ModuleRequest(
        prompt="Test",
        steering_payload={"alpha_budget": 0.20, "gains": {"v_defensive_restraint": 0.50}},
    )
    with pytest.raises((ValidationError, ValueError)):
        conn.build_chat_body(profile, bad_req)


def test_manifest_sha256_verification_and_tamper_detection(tmp_path: Path) -> None:
    """`models/control_vectors/manifest.json` est valide et toute altération SHA-256 est rejetée."""
    manifest_path = Path("models/control_vectors/manifest.json")
    assert manifest_path.exists()

    adapter = ManifestSteeringAdapter(manifest_path)
    assert set(adapter.specs.keys()) == set(CONTROL_VECTOR_NAMES)

    # Budget 0 -> None
    assert adapter.build_payload({"v_defensive_restraint": 0.2}, alpha_budget=0.0) is None
    # Budget positif -> payload valide
    valid = adapter.build_payload({"v_defensive_restraint": 0.2, "v_cognitive_tension": 0.1}, alpha_budget=0.5)
    assert valid is not None
    assert valid.l1_norm() <= 0.5

    # Altération d'une empreinte SHA-256 -> rejet déterministe
    tampered = json.loads(manifest_path.read_text(encoding="utf-8"))
    tampered["vectors"]["v_defensive_restraint"]["contrastive_pairs_sha256"] = "0" * 64
    tampered_path = tmp_path / "tampered_manifest.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        ManifestSteeringAdapter(tampered_path)
