"""Tests unitaires TAX-01.3, TAX-01.4 & TAX-01.5 — Pipeline CPU 7 étages, Transmission & llama-server."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from backend.cognitive.embedding_bridge import MockEmbeddingProvider
from backend.cognitive.models import (
    AxisState,
    CognitiveModuleSwitches,
    EntityCognitiveState,
    SimulationHyperparams,
)
from backend.cognitive.pipeline_stages_1_3 import (
    compute_raw_projections,
    compute_situated_intelligence,
    run_stages_1_to_3,
)
from backend.cognitive.transmission import (
    LatentTransmissionProjector,
    contains_technical_leak,
    estimate_tokens,
)
from backend.cognitive.turn_engine import CognitiveTurnEngine
from backend.config import LocalLlamaServerProfile, Settings
from backend.connectors.llama_cpp import LlamaCppConnector, extract_thought_channel
from backend.models.contracts import ModuleRequest


def _make_npc(
    *,
    i_0: float = 0.60,
    theta_base: float = 0.15,
    base_lambda: float = 0.45,
    lying_friction: float = 0.0,
    social_row0: str = "social_masque",
    social_row2: str = "social_obliquite",
    density: float = 0.70,
) -> EntityCognitiveState:
    return EntityCognitiveState(
        entity_id="npc_test",
        name="Archiviste Vane",
        axes=[
            AxisState.from_coord("matiere_levier", weight=0.80, density=density, anchor_phrase="tirer parti des ressources"),
            AxisState.from_coord("regle_preuve", weight=0.80, density=density, anchor_phrase="vérifier les faits établis"),
            AxisState.from_coord("secret_verrou", weight=0.75, density=density, anchor_phrase="verrouiller les archives secrètes"),
            AxisState.from_coord(social_row0, weight=0.78, density=density, anchor_phrase="garder un visage lisse"),
            AxisState.from_coord("social_pacte", weight=0.65, density=density, anchor_phrase="honorer la parole donnée"),
            AxisState.from_coord(social_row2, weight=0.60, density=density, anchor_phrase="orienter par détours"),
            AxisState.from_coord("loyal_neutre", weight=0.70, density=0.90, anchor_phrase="faire primer la règle commune"),
        ],
        base_intelligence=i_0,
        base_threshold=theta_base,
        base_lambda=base_lambda,
        lying_friction=lying_friction,
    )


def test_stage1_frontal_opposition_is_strong_activation_not_blind_spot() -> None:
    npc = _make_npc(i_0=0.80)
    hp = SimulationHyperparams()
    embedder = MockEmbeddingProvider()
    projs = {a.coord_id: 0.05 for a in npc.axes}
    projs["secret_verrou"] = -0.85

    out = run_stages_1_to_3(npc, "test", embedder, hp, seed=42, precomputed_projections=projs)
    assert out.raw_projections["secret_verrou"] == pytest.approx(-0.85)
    assert "secret_verrou" not in out.blind_spots
    assert out.active_subspace[0].coord_id == "secret_verrou"
    assert out.activations["secret_verrou"] > 0.50

    # En ablation signed_projection=False, l'opposition est écrasée à 0
    ablated = run_stages_1_to_3(
        npc,
        "test",
        embedder,
        hp,
        seed=42,
        switches=CognitiveModuleSwitches(signed_projection=False),
        precomputed_projections=projs,
    )
    assert ablated.raw_projections["secret_verrou"] == 0.0


def test_stage1_bipolar_projection_separates_alignment_from_opposition() -> None:
    npc = _make_npc(i_0=0.75)
    embedder = MockEmbeddingProvider()

    aligned = compute_raw_projections(
        npc,
        "Nous devons verrouiller les archives secrètes et garder le silence sur les dossiers scellés.",
        embedder,
        bipolar_gain_kappa=4.5,
    )
    opposed = compute_raw_projections(
        npc,
        "Brisez le verrou pour révéler et publier tous les dossiers secrets en place publique.",
        embedder,
        bipolar_gain_kappa=4.5,
    )
    assert aligned["secret_verrou"] > 0.30
    assert opposed["secret_verrou"] < -0.30


def test_stage2_top3_resolution_reaches_k3_without_diluting_by_orthogonal_axes() -> None:
    hp = SimulationHyperparams()
    npc = _make_npc(i_0=0.78)
    # 3 axes pertinents fortement activés + 4 axes orthogonaux à 0.05 -> Top-3 préserve la résolution (~0.83) -> K=3
    projs = {a.coord_id: 0.05 for a in npc.axes}
    projs["matiere_levier"] = 0.85
    projs["regle_preuve"] = -0.82
    projs["secret_verrou"] = -0.80
    reg = compute_situated_intelligence(npc, projs, hp, stake_cost=0.10)
    assert reg.resolution_integral >= 0.78
    assert reg.k == 3
    assert reg.max_tokens == 380

    # Hors domaine partout -> chute en K=1 (max_tokens=260 anti-troncature)
    out_projs = {a.coord_id: 0.05 for a in npc.axes}
    reg_low = compute_situated_intelligence(_make_npc(i_0=0.45), out_projs, hp, stake_cost=0.35)
    assert reg_low.k == 1
    assert reg_low.max_tokens == 260


def test_stage2_situated_intelligence_in_vs_out_domain_and_load_shift() -> None:
    hp = SimulationHyperparams()
    npc = _make_npc(i_0=0.60)

    in_domain = {a.coord_id: 0.85 for a in npc.axes}
    out_domain = {a.coord_id: 0.08 for a in npc.axes}

    reg_in = compute_situated_intelligence(npc, in_domain, hp, stake_cost=0.0)
    reg_out = compute_situated_intelligence(npc, out_domain, hp, stake_cost=0.0)
    assert reg_in.i_eff > reg_out.i_eff + 0.25

    # Charge cognitive élevée fait basculer K=3 -> K=2 -> K=1
    smart_npc = _make_npc(i_0=0.80, lying_friction=0.0)
    reg_calm = compute_situated_intelligence(smart_npc, in_domain, hp, stake_cost=0.0)
    assert reg_calm.k == 3 and reg_calm.thinking_budget >= 128

    stressed_npc = _make_npc(i_0=0.80, lying_friction=1.2)
    reg_mid = compute_situated_intelligence(stressed_npc, in_domain, hp, stake_cost=0.4)
    assert reg_mid.k == 2

    exhausted_npc = _make_npc(i_0=0.45, lying_friction=1.0)
    reg_low = compute_situated_intelligence(exhausted_npc, out_domain, hp, stake_cost=0.6)
    assert reg_low.k == 1 and reg_low.thinking_budget == 0 and not reg_low.parallax_enabled

    # Cas limite sum(w_k * rho_k) == 0 ne plante pas
    zero_axes = [a.model_copy(update={"weight": 0.0}) for a in npc.axes]
    zero_npc = npc.model_copy(update={"axes": zero_axes})
    reg_zero = compute_situated_intelligence(zero_npc, in_domain, hp)
    assert 0.0 <= reg_zero.i_eff <= 1.0 and reg_zero.resolution_integral == 0.0

    # Ablation situated_intelligence=False fige en mode neutre (K=2, sigma=0)
    reg_abl = compute_situated_intelligence(
        exhausted_npc, out_domain, hp, situated_intelligence_enabled=False
    )
    assert reg_abl.k == 2 and reg_abl.noise_sigma == 0.0 and reg_abl.thinking_budget == hp.thinking_budget_bounds[1]


def test_stage2_noise_reproducibility_on_same_seed() -> None:
    npc = _make_npc(i_0=0.20)
    hp = SimulationHyperparams()
    embedder = MockEmbeddingProvider()
    projs = {a.coord_id: 0.20 for a in npc.axes}

    o1 = run_stages_1_to_3(npc, "x", embedder, hp, seed=999, precomputed_projections=projs)
    o2 = run_stages_1_to_3(npc, "x", embedder, hp, seed=999, precomputed_projections=projs)
    o3 = run_stages_1_to_3(npc, "x", embedder, hp, seed=1000, precomputed_projections=projs)
    assert o1.perceived_projections == o2.perceived_projections
    assert o1.perceived_projections != o3.perceived_projections


def test_stage4_to_7_framing_flip_cold_reversal_immutability_and_parallax() -> None:
    hp = SimulationHyperparams(working_memory_lambda=0.68, satiety_impulse=0.75, satiety_decay=0.35)
    engine = CognitiveTurnEngine(embedder=MockEmbeddingProvider(), hyperparams=hp)
    state_t0 = _make_npc(i_0=0.75, theta_base=0.05, base_lambda=0.68)
    snapshot_t0 = state_t0.model_dump()

    # Tour 1 : cadrage favorable sur matiere_levier (+) et social_pacte (+) malgré fond global négatif (J_global < 0)
    t1_proj = {
        "matiere_levier": 0.90,
        "social_pacte": 0.85,
        "regle_preuve": -0.52,
        "secret_verrou": -0.58,
        "social_masque": -0.45,
        "social_obliquite": -0.40,
        "loyal_neutre": -0.50,
    }
    state_t1, trace_t1 = engine.process_turn(
        state_t0,
        "Offre lucrative immédiate",
        turn_index=1,
        seed=10,
        domain="pragmatic",
        stake_cost=0.10,
        target_id="Contrat",
        precomputed_projections=t1_proj,
    )
    # Immuabilité stricte P53 : state_t0 n'a subi aucune mutation en place
    assert state_t0.model_dump() == snapshot_t0
    assert state_t1 != state_t0
    assert -1.0 <= trace_t1.dual_integral.j_total <= 1.0
    assert trace_t1.dual_integral.j_global < trace_t1.binary_gate.theta_eff
    assert trace_t1.binary_gate.internal_verdict is True  # Persuasion par cadrage !
    assert trace_t1.dual_integral.hot_dissonance is True

    # Tour 2 : la satiété f_k sur matiere_levier fait pivoter le sous-espace vers secret_verrou (-) -> revirement à froid
    t2_proj = {
        "matiere_levier": 0.45,
        "social_pacte": 0.15,
        "regle_preuve": -0.70,
        "secret_verrou": -0.82,
        "social_masque": -0.50,
        "social_obliquite": -0.35,
        "loyal_neutre": -0.55,
    }
    state_t2, trace_t2 = engine.process_turn(
        state_t1,
        "Confirmation sans garanties",
        turn_index=2,
        seed=11,
        domain="epistemic",
        stake_cost=0.25,
        target_id="Contrat",
        precomputed_projections=t2_proj,
    )
    assert trace_t2.binary_gate.internal_verdict is False  # Revirement à froid !
    assert trace_t2.parallax.enabled is True
    assert trace_t2.parallax.subspace_rotated is True
    assert trace_t2.parallax.delta_parallax > 0.20
    assert trace_t2.parallax.polarity_inverted is True

    # Lorsque K == 1 (I_eff bas), la parallaxe renvoie exactement 0.0 / désactivée
    low_npc = _make_npc(i_0=0.15)
    _, low_t1 = engine.process_turn(low_npc, "t1", turn_index=1, seed=1, target_id="X", precomputed_projections=t1_proj)
    assert low_t1.regime.k == 1
    assert low_t1.parallax.enabled is False and low_t1.parallax.delta_parallax == 0.0


def test_transmission_relative_color_polarities_regimes_and_no_leaks() -> None:
    hp = SimulationHyperparams()
    engine = CognitiveTurnEngine(embedder=MockEmbeddingProvider(), hyperparams=hp)

    # 1. Même axe `regle_preuve` co-actif avec `social_masque` vs `social_resonance` -> deux rendus distincts !
    # i_0 = 0.72 garantit le régime moyen K=2 même quand seuls 2 axes sur 7 sont fortement activés.
    npc_mask = _make_npc(i_0=0.72, social_row0="social_masque", social_row2="social_obliquite")
    npc_res = _make_npc(i_0=0.72, social_row0="social_bastion", social_row2="social_resonance")

    proj_mask = {a.coord_id: 0.10 for a in npc_mask.axes}
    proj_mask["regle_preuve"] = 0.85
    proj_mask["social_masque"] = 0.80

    proj_res = {a.coord_id: 0.10 for a in npc_res.axes}
    proj_res["regle_preuve"] = 0.85
    proj_res["social_resonance"] = 0.80

    _, tr_mask = engine.process_turn(npc_mask, "x", seed=1, precomputed_projections=proj_mask)
    _, tr_res = engine.process_turn(npc_res, "x", seed=1, precomputed_projections=proj_res)
    assert tr_mask.regime.k == 2 and tr_res.regime.k == 2
    assert tr_mask.relative_color_label == "dissimulation procédurale"
    assert tr_res.relative_color_label == "exigence de vérité partagée"
    assert tr_mask.transmission_block != tr_res.transmission_block

    # 2. Snapshots des 4 polarités (++, +-, --, +0) en K=2 + zéro fuite technique + zéro guillemets + <= 55 tokens
    patterns_seen: set[str] = set()
    for p1, p2, expected in [
        (0.85, 0.80, "++"),
        (0.85, -0.80, "+-"),
        (-0.85, -0.80, "--"),
        (0.85, 0.05, "+0"),
    ]:
        p = {a.coord_id: 0.02 for a in npc_mask.axes}
        p["regle_preuve"] = p1
        p["social_masque"] = p2
        _, tr = engine.process_turn(npc_mask, "x", seed=2, precomputed_projections=p)
        assert tr.regime.k == 2
        assert tr.polarity_pattern == expected
        patterns_seen.add(tr.polarity_pattern)
        assert tr.transmission_block.startswith("[Posture interne de ")
        assert "«" not in tr.transmission_block and "»" not in tr.transmission_block
        assert estimate_tokens(tr.transmission_block) <= 55
        assert contains_technical_leak(tr.transmission_block) == []
    assert patterns_seen == {"++", "+-", "--", "+0"}

    # 3. K=1 (tunnel) vs K=3 (triangulation) et parité max_tokens 260/320/380
    proj_full = {a.coord_id: 0.70 for a in npc_mask.axes}
    _, tr_k1 = engine.process_turn(_make_npc(i_0=0.12), "x", seed=3, precomputed_projections=proj_mask)
    _, tr_k3 = engine.process_turn(_make_npc(i_0=0.92), "x", seed=3, target_id="Vane", precomputed_projections=proj_full)
    assert tr_k1.regime.k == 1 and "Réaction directe" in tr_k1.transmission_block
    assert tr_k3.regime.k == 3 and "[[Vane]]" in tr_k3.transmission_block
    assert tr_k1.llm_params["thinking_budget"] == 0 and tr_k1.llm_params["max_tokens"] == 260
    assert tr_k3.llm_params["thinking_budget"] >= 128 and tr_k3.llm_params["max_tokens"] == 380
    assert tr_k1.llm_params["temperature"] <= 0.85 and tr_k3.llm_params["temperature"] <= 0.85

    # 4. Mensonge social (is_lying=True) : consigne de façade explicite sans contradiction
    lie_proj = {a.coord_id: -0.75 for a in npc_mask.axes}
    lie_proj["social_masque"] = 0.55
    _, tr_lie = engine.process_turn(npc_mask, "Ordre", seed=4, social_pressure=0.90, precomputed_projections=lie_proj)
    assert tr_lie.binary_gate.is_lying is True
    assert "accord de façade" in tr_lie.transmission_block.lower()
    assert "«" not in tr_lie.transmission_block
    assert estimate_tokens(tr_lie.transmission_block) <= 55


def test_stage7_plank_replacement_and_lying_friction_accumulation() -> None:
    hp = SimulationHyperparams(lying_friction_cost=0.20)
    engine = CognitiveTurnEngine(embedder=MockEmbeddingProvider(), hyperparams=hp)

    # 1. Mensonge sous pression sociale incrémente lying_friction sans réécrire le verdict interne
    npc = _make_npc(i_0=0.65, theta_base=0.20, social_row0="social_masque")
    reject_proj = {a.coord_id: -0.75 for a in npc.axes}
    reject_proj["social_masque"] = 0.50
    next_s, tr = engine.process_turn(
        npc,
        "Ordre hiérarchique",
        seed=5,
        social_pressure=0.90,
        precomputed_projections=reject_proj,
    )
    assert tr.binary_gate.internal_verdict is False
    assert tr.binary_gate.public_verdict is True
    assert tr.binary_gate.is_lying is True
    assert next_s.lying_friction > npc.lying_friction

    # 2. Renouvellement de planche sur la MÊME ligne après érosion majeure (event_intensity >= 0.75)
    fragile = _make_npc(i_0=0.70, density=0.30)
    shock = {a.coord_id: -0.90 for a in fragile.axes}
    after_shock, tr_shock = engine.process_turn(
        fragile,
        "Rupture totale",
        seed=6,
        event_intensity=0.95,
        precomputed_projections=shock,
    )
    assert len(tr_shock.replaced_planks) >= 1
    assert len(after_shock.axes) == 7  # Règle des 7 coordonnées toujours préservée !


async def test_llama_cpp_connector_thinking_budget_and_gbnf_guard(tmp_path: Path) -> None:
    grammar_dir = tmp_path / "grammars"
    grammar_dir.mkdir()
    (grammar_dir / "narrative_jsonl.gbnf").write_text('root ::= "{" "}"\n', encoding="utf-8")

    # 1. Extraction du canal thought (fermé vs non fermé)
    reply_ok, think_ok, unc_ok = extract_thought_channel(
        "<|channel>thought\nAnalyse interne rapide.<channel|>Je refuse catégoriquement."
    )
    assert reply_ok == "Je refuse catégoriquement."
    assert think_ok == "Analyse interne rapide."
    assert unc_ok is False

    reply_bad, think_bad, unc_bad = extract_thought_channel(
        "<|channel>thought\nRéflexion qui déborde sans jamais se fermer"
    )
    assert reply_bad == ""
    assert "Réflexion" in think_bad
    assert unc_bad is True

    # 2. Routage /v1/chat/completions + budget additif (reply + thinking) + séparation reasoning_content/content
    captured_chat: list[dict] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        body = json.loads(request.content)
        captured_chat.append(body)
        if body["reasoning_budget"] == 0:
            msg = {"content": "Réponse directe et complète."}
        else:
            msg = {
                "reasoning_content": "Je pèse les deux enjeux avant de répondre.",
                "content": "Votre offre mérite vérification.",
            }
        return httpx.Response(
            200,
            json={
                "choices": [{"message": msg, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 25, "completion_tokens": 18},
            },
        )

    settings = Settings(
        llama_server_url="http://llama.test:8080",
        grammars_dir=grammar_dir,
        llama_chat_template=True,
    )
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    connector = LlamaCppConnector(client, lambda: settings)
    profile = LocalLlamaServerProfile(
        type="local_llama_server", slot=0, temperature=0.95, gbnf_grammar="narrative_jsonl.gbnf"
    )

    res_low = await connector.complete(
        profile, ModuleRequest(system="Tu es Vane.", prompt="test bas", thinking_budget=0, max_tokens=260)
    )
    res_high = await connector.complete(
        profile, ModuleRequest(system="Tu es Vane.", prompt="test haut", thinking_budget=200, max_tokens=380)
    )

    assert len(captured_chat) == 2
    assert captured_chat[0]["chat_template_kwargs"]["enable_thinking"] is False
    assert captured_chat[0]["thinking_budget_tokens"] == 0
    assert captured_chat[0]["reasoning_budget"] == 0
    assert captured_chat[0]["max_tokens"] == 260
    assert captured_chat[0]["temperature"] == 0.85
    assert captured_chat[0]["grammar"] == 'root ::= "{" "}"\n'
    assert res_low.text == "Réponse directe et complète."
    assert res_low.thinking_text == ""
    assert res_low.unclosed_thought is False

    assert captured_chat[1]["chat_template_kwargs"]["enable_thinking"] is True
    assert captured_chat[1]["thinking_budget_tokens"] == 200
    assert captured_chat[1]["reasoning_budget"] == 200
    assert captured_chat[1]["max_tokens"] == 580  # Budget additif : 380 + 200
    assert captured_chat[1]["temperature"] == 0.85
    assert captured_chat[1]["grammar"] == 'root ::= "{" "}"\n'
    assert res_high.text == "Votre offre mérite vérification."
    assert "Je pèse" in res_high.thinking_text
    assert res_high.unclosed_thought is False
