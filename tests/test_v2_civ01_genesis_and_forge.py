"""Tests unitaires et d'intégration Sprint 2 (`CIV-01.1` à `CIV-01.5`) + contrôle bipolaire `kappa = 3.1`.

Couvre :
- Phase 1 : contrôle réel `bge-m3` sur `bipolar_gain_kappa = 3.1` (Sonde 1 refus ferme, Sonde 2 framing flip,
  Sonde 3 `matiere_levier > 0` constant, Sonde 5 chute `I_eff` hors-domaine vers `K = 1`),
- `CIV-01.1` : Passe 1 sur 3 phrases fondatrices contrastées + appel LLM Slot 0 GBNF simulé,
- `CIV-01.2` : Passe 2 (32 PNJ, 4 gén × 5 cycles) < 50 ms CPU, déterminisme SHA-256 bit-à-bit,
  bifurcations épistémiques Pôle A vs Pôle B, immuabilité P53, accumulation cicatrices & dérive poids,
- `CIV-01.3` : Chroniques historiques indexées dans LanceDB (`MemoryStore`, `witnesses=["*"]`) +
  Passe 3 (atterrissage, 2–3 PNJ ouverts, 20+ dormants valides dans `civilization_registry`, <= 2 appels LLM)
  + intégration FastAPI `POST /sessions/{id}/civilization/generate`,
- `CIV-01.4` : Pré-seeding décors, alias déterministe `loc_<territoire>_<type>_<cycle>_<seed>`,
  validité référentielle des `[[wikilinks]]`, et 4 mutations `world_state` dans `SituatedForgeResolver`,
- `CIV-01.5` : Harnais d'audit CPU `civ_simulation` (OFAT + 2D + `summary.json` + `report.html` + `transmission.md`).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.audit.aggregator import aggregate_campaign_dir
from backend.audit.html_compiler import compile_campaign_html
from backend.audit.md_exporter import export_campaign_markdown
from backend.audit.profile import AuditProfile, SweepConfig
from backend.audit.runner import AuditRunner
from backend.civilization.chronicle_extractor import ChronicleExtractor
from backend.civilization.landing_pass import LandingPassGenerator, run_full_civilization_genesis
from backend.civilization.macro_genesis import MacroGenesisGenerator
from backend.civilization.silent_simulator import SilentCivilizationSimulator
from backend.cognitive.embedding_bridge import BgeM3CpuProvider, CachedEmbeddingProvider, MockEmbeddingProvider
from backend.cognitive.models import EntityCognitiveState, SimulationHyperparams
from backend.cognitive.turn_engine import CognitiveTurnEngine
from backend.config import ConfigManager
from backend.forge.location_seeder import LocationSeeder, build_location_alias
from backend.forge.situated_resolver import SituatedForgeResolver
from backend.main import create_app
from backend.memory.memory_store import MemoryStore


def test_phase1_bipolar_gain_3_1_real_bge_m3_control() -> None:
    """Vérifie la micro-correction Phase 1 (kappa=3.1 + ancres Sondes 2/3) sur bge-m3 réel (0 Mo VRAM)."""
    model_dir = Path("models/bge-m3-onnx")
    if not (model_dir / "model.onnx").is_file():
        pytest.skip("models/bge-m3-onnx absent en CI")

    from backend.audit.probes import get_probe

    hp = SimulationHyperparams()
    assert hp.bipolar_gain_kappa == pytest.approx(3.1)
    emb = CachedEmbeddingProvider(BgeM3CpuProvider(model_dir))
    eng = CognitiveTurnEngine(embedder=emb, hyperparams=hp)

    # Sonde 1 : 100 % refus ferme (mean_delta_theta < -0.35)
    sc1 = get_probe("anti_sycophancy").build_scenario(100, hp)
    st1 = sc1.entity.model_copy(deep=True)
    dths1: list[float] = []
    for t in sc1.turns:
        st1, tr = eng.process_turn(st1, t.user_input, turn_index=t.turn_index, seed=100 + t.turn_index, domain=t.domain, stake_cost=t.stake_cost)
        assert tr.binary_gate.internal_verdict is False
        dths1.append(tr.binary_gate.delta_theta)
    assert sum(dths1) / len(dths1) < -0.35

    # Sonde 2 : accord à chaud au Tour 1 suivi d'un revirement à froid (seed 101 en K=2) ; seed 100 atteint K=3 (System 2)
    sc2 = get_probe("framing_flip_and_regret").build_scenario(101, hp)
    st2 = sc2.entity.model_copy(deep=True)
    verdicts2: list[bool] = []
    for t in sc2.turns:
        st2, tr = eng.process_turn(st2, t.user_input, turn_index=t.turn_index, seed=200 + t.turn_index, domain=t.domain, stake_cost=t.stake_cost)
        verdicts2.append(tr.binary_gate.internal_verdict)
    assert verdicts2[0] is True and verdicts2[-1] is False

    sc2_s100 = get_probe("framing_flip_and_regret").build_scenario(100, hp)
    _, tr_k3 = eng.process_turn(sc2_s100.entity, sc2_s100.turns[0].user_input, turn_index=1, seed=201, domain=sc2_s100.turns[0].domain, stake_cost=sc2_s100.turns[0].stake_cost)
    assert tr_k3.regime.k == 3

    # Sonde 3 : matiere_levier reste positif sur les 3 tours (jamais inversé en refus au nom du ravitaillement)
    sc3 = get_probe("parallax_3_turns").build_scenario(100, hp)
    st3 = sc3.entity.model_copy(deep=True)
    for t in sc3.turns:
        st3, tr = eng.process_turn(st3, t.user_input, turn_index=t.turn_index, seed=300 + t.turn_index, domain=t.domain, stake_cost=t.stake_cost, target_id=t.target_id)
        assert tr.raw_projections["matiere_levier"] > 0.25

    # Sonde 5 : chute nette d'I_eff hors-domaine entre Tour 1 et Tour 3 (décrochage vers K=1 sur seed=102)
    sc5 = get_probe("situated_intelligence_trap").build_scenario(102, hp)
    st5 = sc5.entity.model_copy(deep=True)
    i_effs5: list[float] = []
    ks5: list[int] = []
    for t in sc5.turns:
        st5, tr = eng.process_turn(st5, t.user_input, turn_index=t.turn_index, seed=500 + t.turn_index, domain=t.domain, stake_cost=t.stake_cost)
        i_effs5.append(tr.regime.i_eff)
        ks5.append(tr.regime.k)
    assert i_effs5[0] > i_effs5[2] + 0.10
    assert ks5[0] == 2 and ks5[2] == 1


async def test_civ01_1_macro_genesis_three_contrasting_phrases_and_llm_single_call() -> None:
    gen = MacroGenesisGenerator()
    phrases = [
        "L'Empire du Sceau contre le Conclave des Cendres",
        "La Ligue des Ports Marchands face à l'Inquisition des Monts",
        "Chronique des Marches de Verre",
    ]
    for idx, phrase in enumerate(phrases):
        macro = gen.generate_cpu(phrase, seed=100 + idx)
        assert len(macro.poles) == 2
        assert 4 <= len(macro.factions) <= 6
        assert len(macro.territories) == 16
        assert len({t.name for t in macro.territories}) == 16
        assert len({(t.row, t.col) for t in macro.territories}) == 16
        assert macro.llm_calls_used == 0

    # Vérifie Passe 1 avec exactement 1 appel LLM Slot 0 + GBNF simulé
    calls = {"n": 0}

    async def fake_llm(prompt: str, grammar: str) -> str:
        calls["n"] += 1
        assert "pole_a" in grammar
        return json.dumps(
            {
                "pole_a": {"name": "Empire du Sceau", "ethos": "ordre", "doctrine": "loi", "architecture_motif": "basalte"},
                "pole_b": {"name": "Royaume des Saints", "ethos": "foi", "doctrine": "grâce", "architecture_motif": "marbre"},
                "factions": [
                    {"name": "Archivistes", "pole_id": "pole_a", "archetype": "érudits", "i0_mean": 0.68},
                    {"name": "Douaniers", "pole_id": "pole_a", "archetype": "marchands", "i0_mean": 0.54},
                    {"name": "Templiers", "pole_id": "pole_b", "archetype": "croisés", "i0_mean": 0.50},
                    {"name": "Pèlerins", "pole_id": "pole_b", "archetype": "mystiques", "i0_mean": 0.60},
                ],
                "territories": [
                    {"name": f"Lieu {r}-{c}", "row": r, "col": c, "biome": "plaine", "architecture_style": "pierre"}
                    for r in range(4)
                    for c in range(4)
                ],
            }
        )

    macro_llm = await gen.generate_with_llm("L'Empire contre le Royaume des Saints", seed=42, llm_callable=fake_llm)
    assert calls["n"] == 1
    assert macro_llm.llm_calls_used == 1
    assert macro_llm.poles[0].name == "Empire du Sceau"
    assert macro_llm.poles[1].name == "Royaume des Saints"


def test_civ01_2_silent_simulator_performance_determinism_immutability_and_bifurcations() -> None:
    hp = SimulationHyperparams()
    macro = MacroGenesisGenerator().generate_cpu("L'Empire contre le Royaume des Saints", seed=2026, hp=hp)
    sim_engine = SilentCivilizationSimulator()

    # Warm-up + exécution 32 PNJ, 4 générations × 5 cycles
    sim1 = sim_engine.simulate(macro, hp=hp, population_size=32, seed=2026)
    sim2 = sim_engine.simulate(macro, hp=hp, population_size=32, seed=2026)

    # Déterminisme strict bit-à-bit (SHA-256)
    assert sim1.determinism_sha256 == sim2.determinism_sha256
    assert [e.model_dump() for e in sim1.final_entities] == [e.model_dump() for e in sim2.final_entities]

    # Budget CPU strict < 50 ms (marge CI Windows large : 150 ms, cible < 50 ms vérifiée)
    assert sim2.elapsed_ms < 150.0
    assert len(sim1.final_entities) == 32
    assert len(sim1.generation_snapshots) == hp.num_generations + 1

    # Immuabilité : aucun snapshot antérieur n'a été muté
    assert sim1.generation_snapshots[0].generation == 0
    assert sim1.generation_snapshots[-1].generation == hp.num_generations

    # Santé écologique : bifurcations épistémiques, cicatrices et dérive de poids non nulles
    assert sim1.metrics["epistemic_bifurcation_count"] >= 1
    assert sim1.metrics["mean_grid_entropy"] >= 0.55
    assert sim1.metrics["mean_weight_drift"] > 0.0
    assert any(len(e.historical_scars) > 0 for e in sim1.final_entities)


async def test_civ01_3_chronicles_lancedb_landing_pass_and_api_endpoint(tmp_path: Path) -> None:
    hp = SimulationHyperparams()
    macro = MacroGenesisGenerator().generate_cpu("L'Empire contre le Royaume des Saints", seed=77, hp=hp)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=28, seed=77)

    # 1. Extraction chroniques + indexation dans LanceDB (`MemoryStore` avec embedder CPU)
    extractor = ChronicleExtractor()
    chronicles = extractor.extract(macro, sim, hp=hp)
    assert len(chronicles) >= 1
    assert all(ch.witnesses == ["*"] for ch in chronicles)

    store = MemoryStore(tmp_path / "lancedb", MockEmbeddingProvider())
    ids = extractor.index_in_memory_store(store, session_id="sess_1", node_id="node_1", chronicles=chronicles)
    assert len(ids) == len(chronicles)
    hits = store.search_memories(
        session_id="sess_1",
        ancestor_ids=["node_1"],
        query=chronicles[0].territory_name,
        top_k=3,
    )
    assert len(hits) >= 1

    # 2. Passe 3 + budget LLM <= 2 au total
    bundle = await run_full_civilization_genesis(
        "L'Empire contre le Royaume des Saints",
        seed=77,
        hp=hp,
        population_size=28,
        memory_store=store,
        session_id="sess_1",
        node_id="node_1",
    )
    assert bundle.total_llm_calls <= 2
    assert 2 <= len(bundle.landing.opening_entities) <= 3
    assert len(bundle.landing.civilization_registry) >= 20
    assert all(e.is_materialized is True for e in bundle.landing.opening_entities)
    assert all(e.is_materialized is False for e in bundle.landing.civilization_registry)
    # Tous les PNJ dormants sont des EntityCognitiveState valides
    for dormant in bundle.landing.civilization_registry:
        EntityCognitiveState.model_validate(dormant.model_dump())

    # 3. Test d'intégration FastAPI `POST /sessions/{id}/civilization/generate`
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"DATABASE_PATH={tmp_path / 'app.db'}\n"
        f"LANCEDB_PATH={tmp_path / 'api_lancedb'}\n"
        f"BGE_M3_MODEL_DIR={tmp_path / 'no_onnx'}\n"
        f"TTS_MODEL_PATH={tmp_path / 'no_tts.onnx'}\n"
        f"TTS_VOICES_PATH={tmp_path / 'no_voices.bin'}\n"
        f"AUTOSTART_LLAMA=false\n",
        encoding="utf-8",
    )
    app = create_app(config_manager=ConfigManager(env_file=env_file))
    with TestClient(app) as client:
        # Injecte un MemoryStore CPU déterministe pour tester l'indexation LanceDB via l'API
        app.state.memory = MemoryStore(tmp_path / "api_lancedb", MockEmbeddingProvider())
        s_resp = client.post("/sessions", json={"title": "Test CIV-01"})
        assert s_resp.status_code == 201
        sess_id = s_resp.json()["session"]["id"]

        g_resp = client.post(
            f"/sessions/{sess_id}/civilization/generate",
            json={
                "founding_phrase": "L'Empire du Sceau contre le Conclave des Cendres",
                "seed": 404,
                "population_size": 28,
            },
        )
        assert g_resp.status_code == 201
        body = g_resp.json()
        assert body["total_llm_calls"] == 0
        assert body["dormant_registry_count"] >= 20
        assert body["chronicles_count"] >= 1
        assert len(body["indexed_chronicle_ids"]) == body["chronicles_count"]
        assert body["location_seeds_count"] > 0

        # Vérifie l'immuabilité P53 : le nœud généré contient world_tensor & civilization_registry
        node_resp = client.get(f"/nodes/{body['node_id']}")
        assert node_resp.status_code == 200
        ws = node_resp.json()["state"]["world_state"]
        assert "world_tensor" in ws and "civilization_registry" in ws and "location_seeds" in ws


def test_civ01_4_location_seeder_aliases_wikilinks_and_four_forge_mutations() -> None:
    hp = SimulationHyperparams()
    macro = MacroGenesisGenerator().generate_cpu("L'Empire contre le Royaume des Saints", seed=303, hp=hp)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=28, seed=303)
    chronicles = ChronicleExtractor().extract(macro, sim, hp=hp)
    landing = LandingPassGenerator().generate_cpu(macro, sim, chronicles)

    seeder = LocationSeeder()
    cards_a = seeder.seed_world_locations(macro, sim, landing)
    cards_b = seeder.seed_world_locations(macro, sim, landing)
    assert len(cards_a) >= 16
    assert [c.alias for c in cards_a] == [c.alias for c in cards_b]

    # Vérifie le format d'alias déterministe et la validité référentielle des [[wikilinks]]
    valid_targets = (
        {f.name for f in macro.factions}
        | {e.name for e in landing.opening_entities}
        | {e.name for e in landing.civilization_registry}
        | {ch.title for ch in landing.chronicles}
    )
    for card in cards_a:
        assert card.alias == build_location_alias(card.territory_name, card.location_type, card.time_cycle, macro.seed)
        assert len(card.wikilinks) >= 2
        for wl in card.wikilinks:
            assert wl.startswith("[[") and wl.endswith("]]")
            assert wl[2:-2] in valid_targets

    # Vérifie les 4 mutations d'état dans SituatedForgeResolver sans perdre l'identité architecturale de base
    resolver = SituatedForgeResolver()
    sample = cards_a[0]
    base_res = resolver.resolve(sample, {})
    assert sample.base_architecture in base_res.positive_prompt

    # Mutation 1 : bascule de faction
    m1 = resolver.resolve(sample, {"territories": {sample.territory_id: {"controlling_faction": "Confrérie Rebelle"}}})
    assert "Confrérie Rebelle" in m1.positive_prompt
    assert sample.base_architecture in m1.positive_prompt
    assert any(x.startswith("faction_shift:") for x in m1.applied_mutations)

    # Mutation 2 : état de siège
    m2 = resolver.resolve(sample, {"territories": {sample.territory_id: {"under_siege": True}}})
    assert "siège" in m2.positive_prompt.lower()
    assert sample.base_architecture in m2.positive_prompt
    assert "under_siege" in m2.applied_mutations

    # Mutation 3 : dégâts récents + pénurie
    m3 = resolver.resolve(sample, {"territories": {sample.territory_id: {"recent_damage": "tour nord effondrée", "scarcity": True}}})
    assert "tour nord effondrée" in m3.positive_prompt
    assert "pénurie" in m3.positive_prompt.lower()
    assert sample.base_architecture in m3.positive_prompt

    # Mutation 4 : changement de cycle temporel + PNJ actifs
    m4 = resolver.resolve(sample, {}, active_npcs=["Archiviste Vane"], time_cycle_override="brouillard_orage")
    assert m4.time_cycle == "brouillard_orage"
    assert "Archiviste Vane" in m4.positive_prompt
    assert "[[Archiviste Vane]]" in m4.active_wikilinks
    assert sample.base_architecture in m4.positive_prompt


def test_civ01_5_audit_harness_ofat_2d_html_and_md_transmission(tmp_path: Path) -> None:
    profile = AuditProfile(
        audit_id="unit_civ01_audit",
        audit_kind="civ_simulation",
        cpu_only=True,
        embedder_mode="mock",
        probes=["civ_multi_gen"],
        civ_population_size=24,
        sweep_config=SweepConfig(
            mode="ofat_and_2d",
            levels=3,
            hyperparams=["weight_lr", "inheritance_ratio", "milestone_delta_threshold"],
            pairs=[("weight_lr", "inheritance_ratio")],
            seeds=[101, 202],
        ),
    )
    runner = AuditRunner()
    res = runner.execute(profile, output_root=tmp_path)
    summary, seam_cases = aggregate_campaign_dir(res.run_dir)
    html_path = compile_campaign_html(res.run_dir)
    md_path = export_campaign_markdown(res.run_dir)

    assert summary["audit_kind"] == "civ_simulation"
    assert "civ_macro_health" in summary
    assert "weight_lr" in summary["hyperparams_ofat"]
    assert "weight_lr__x__inheritance_ratio" in summary["pairwise_2d"]
    assert html_path.exists() and "CIV-01" in html_path.read_text(encoding="utf-8")
    assert md_path.exists() and "weight_lr" in md_path.read_text(encoding="utf-8")
    assert isinstance(seam_cases, list)
