"""Tests unitaires STEER-01.3 — Couplage Déterministe CPU -> `alpha_steer`, Monotonie & Sécurité GBNF (0 Mo VRAM)."""

from __future__ import annotations

from packages.cognitive_core.transmission import contains_technical_leak
from packages.llm_runtime.llama_cpp import LlamaCppConnector
from packages.llm_runtime.steering_mapper import (
    CpuSteeringSignals,
    compute_steering_gains,
    render_steering_modulation_hint,
)
from packages.schemas.contracts import ModuleRequest
from packages.schemas.runtime import LlamaRuntimeProfile, LlamaRuntimeSettings


def test_steering_mapper_budget_cap_and_determinism_under_stress() -> None:
    """sum(|alpha_i|) <= alpha_budget strict même sous stress extrême, et déterminisme exact."""
    stress = CpuSteeringSignals(
        delta_theta=-0.95,
        hot_dissonance=True,
        is_seam_zone=True,
        delta_act=-1.20,
        lying_friction_cost=0.30,
        is_lying=True,
        k=3,
        cognitive_mode="AMPLIFICATION",
        cumulative_load=1.80,
    )
    for budget in (0.10, 0.25, 0.50, 0.80, 1.00):
        p1 = compute_steering_gains(stress, alpha_budget=budget)
        p2 = compute_steering_gains(stress, alpha_budget=budget)
        assert p1 is not None and p2 is not None
        assert p1 == p2
        assert p1.l1_norm() <= budget + 1e-9

    # Budget nul -> None (NullSteerer)
    assert compute_steering_gains(stress, alpha_budget=0.0) is None


def test_steering_mapper_monotonicity_across_cpu_variables() -> None:
    """Monotonie prouvée vis-à-vis de delta_theta, hot_dissonance, delta_act et lying_friction_cost."""
    budget = 1.50  # assez large pour observer la monotonie brute sans saturation L1

    # 1. Monotonie de v_defensive_restraint vis-à-vis de -delta_theta
    s_mild = compute_steering_gains(CpuSteeringSignals(delta_theta=-0.10), alpha_budget=budget)
    s_hard = compute_steering_gains(CpuSteeringSignals(delta_theta=-0.75), alpha_budget=budget)
    assert s_mild is not None and s_hard is not None
    assert s_hard.gains["v_defensive_restraint"] > s_mild.gains["v_defensive_restraint"]

    # 2. Monotonie de v_cognitive_tension vis-à-vis de hot_dissonance et delta_act négatif
    t_calm = compute_steering_gains(CpuSteeringSignals(hot_dissonance=False, delta_act=0.0), alpha_budget=budget)
    t_hot = compute_steering_gains(CpuSteeringSignals(hot_dissonance=True, delta_act=0.0), alpha_budget=budget)
    t_shock = compute_steering_gains(CpuSteeringSignals(hot_dissonance=True, delta_act=-0.80), alpha_budget=budget)
    assert t_calm is not None and t_hot is not None and t_shock is not None
    assert t_shock.gains["v_cognitive_tension"] > t_hot.gains["v_cognitive_tension"] > t_calm.gains["v_cognitive_tension"]

    # 3. Monotonie de v_oblique_subtext vis-à-vis de lying_friction_cost
    l_none = compute_steering_gains(CpuSteeringSignals(is_lying=False, lying_friction_cost=0.0), alpha_budget=budget)
    l_low = compute_steering_gains(CpuSteeringSignals(is_lying=True, lying_friction_cost=0.10), alpha_budget=budget)
    l_high = compute_steering_gains(CpuSteeringSignals(is_lying=True, lying_friction_cost=0.28), alpha_budget=budget)
    assert l_none is not None and l_low is not None and l_high is not None
    assert l_high.gains["v_oblique_subtext"] > l_low.gains["v_oblique_subtext"] > l_none.gains["v_oblique_subtext"]


def test_steering_preserves_gbnf_grammar_and_zero_technical_leak_in_hint() -> None:
    """Zéro contournement GBNF sur les runs de stress et zéro fuite technique dans le hint stylistique."""
    stress = CpuSteeringSignals(
        delta_theta=-0.65,
        hot_dissonance=True,
        is_seam_zone=True,
        delta_act=-0.60,
        lying_friction_cost=0.22,
        is_lying=True,
        k=3,
    )
    payload = compute_steering_gains(stress, alpha_budget=0.45, mode="control_vector")
    assert payload is not None

    hint = render_steering_modulation_hint(payload)
    assert hint
    assert contains_technical_leak(hint) == []

    # Vérifie que LlamaCppConnector conserve intacte une grammaire GBNF lorsqu'un steering_payload est actif
    class _GbnfProfile(LlamaRuntimeProfile):
        gbnf_grammar: str | None = None

    # Utilise une vraie grammaire existante si présente, sinon vérifie via surcharge load_grammar
    settings = LlamaRuntimeSettings(llama_server_url="http://127.0.0.1:8080")
    conn = LlamaCppConnector(None, lambda: settings)  # type: ignore[arg-type]
    conn.load_grammar = lambda name: f"root ::= \"{name}\""  # type: ignore[method-assign]
    profile = _GbnfProfile(type="local_llama_server", slot=0, temperature=0.80, max_tokens=200, gbnf_grammar="json_strict.gbnf")
    req = ModuleRequest(prompt="Test JSON", steering_payload=payload.model_dump(mode="json"))
    body = conn.build_chat_body(profile, req)
    assert body["grammar"] == 'root ::= "json_strict.gbnf"'
    assert body["temperature"] <= 0.85
    assert len(body["control_vectors"]) >= 1
