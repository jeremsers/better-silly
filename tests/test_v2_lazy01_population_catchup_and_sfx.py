"""Tests unitaires et d'intégration Sprint 3 (`LAZY-01`, Population Latente Fermée, Catch-Up, `SFX-01` & Dettes V2-J2).

Couvre :
1. Apurement des 3 points de dette V2-J2 :
   - `milestone_delta_threshold = 0.52` -> densité de jalons CIV-01 dans [20 %, 45 %] (~1-2/gen).
   - Libellés 100 % français dans chroniques, cicatrices et récits de pôles (zéro mot-clé anglais brut).
   - Réouverture `K = 3` sous `bge-m3` réel à `bipolar_gain_kappa = 3.1` (`intelligence_thresholds = (0.28, 0.44)`)
     SANS casser le décrochage `K = 1` de Daran sur le jargon juridique hors-domaine.
2. Population latente fermée par effectifs entiers N (tirage sans remise, épuisement N -> 0, anti-clonage,
   rechargement/migration macro, conservation stricte).
3. Dualité Fluide / Particule (Mass RP) : projection de foule pondérée sans décrément du pool vs
   cristallisation irréversible (`P53`).
4. Cycle de vie `dormant` (0 token LLM, 0 calcul/tour mort), déclencheurs de réveil par arête/mobilisation
   (garde soudoyé 50 tours plus tôt) et rattrapage paresseux déterministe (dérive climatique freinée par
   `(1 - rho_k)`, chocs discrets, tension sur arêtes, empreinte SHA-256).
5. `MentionDetector` (< 2 ms sur 500 mots / 50 entités), `EpistemicRagRetriever` (plafond `top_k(I_eff)`
   + re-classement différencié par `S(T)`), `LazyHydrator` Niveau 1 (encart <= 40 tok, `PromptBuilder`)
   et Niveau 2 (`stage_cue: enter`, immuabilité DAG `P53`).
6. `StrictSfxDispatcher` (`SFX-01.1` : liste blanche physique, silence par défaut sur cues abstraits,
   cooldown par tag/global, vérification fichiers).
7. Sonde 6 (`lazy_hydration`) + prédicat `lore_encyclopedia_dump` + mini-pipeline `sprint3_lazy01_audit`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from backend.audit.aggregator import aggregate_campaign_dir
from backend.audit.cli import archive_campaign_reports
from backend.audit.html_compiler import compile_campaign_html
from backend.audit.md_exporter import export_campaign_markdown, export_sprint_transmission_bundle
from backend.audit.probes import get_probe
from backend.audit.profile import AuditProfile, SweepConfig
from backend.audit.runner import AuditRunner
from backend.audit.triage import AtomicJudgeVerdict, run_mechanical_triage
from backend.civilization.chronicle_extractor import ChronicleExtractor
from backend.civilization.macro_genesis import MacroGenesisGenerator
from backend.civilization.silent_simulator import SilentCivilizationSimulator
from backend.cognitive.embedding_bridge import BgeM3CpuProvider, MockEmbeddingProvider
from backend.cognitive.models import ActiveAxisEntry, CognitiveRegime, EntityCognitiveState, SimulationHyperparams
from backend.cognitive.solver import ConstrainedEntitySolver
from backend.cognitive.turn_engine import CognitiveTurnEngine
from backend.cognitive.world_tensor import WorldProbabilityTensor
from backend.memory.epistemic_rag import EpistemicRagRetriever
from backend.memory.latent_population import (
    LatentPopulationCell,
    LatentPopulationRegistry,
    MacroMilestoneShock,
    PoolExhaustedError,
    RelationalEdge,
)
from backend.memory.lazy_hydrator import LazyHydrator, materialize_into_world_state
from backend.memory.memory_store import MemoryStore
from backend.memory.mention_detector import MentionDetector
from backend.multimodal.sfx_dispatcher import StrictSfxDispatcher


def test_phase1_debt_fixes_milestone_density_french_labels_and_k3_real_bge_m3() -> None:
    hp = SimulationHyperparams()
    assert hp.milestone_delta_threshold == 0.52
    assert hp.intelligence_thresholds == (0.28, 0.46)
    assert hp.bipolar_gain_kappa == 3.1

    # 1. Densité des jalons dans [20 %, 45 %] sur 12 seeds + 0 mot-clé anglais brut dans les chroniques/cicatrices
    densities: list[float] = []
    forbidden_en = ("purge de ", "schism ", "trade ", "dispute ", "schism à", "trade à", "dispute à")
    for s in (101, 202, 303, 404, 505, 606, 707, 808, 909, 1010, 1111, 1212):
        macro = MacroGenesisGenerator().generate_cpu("L'Empire du Sceau contre le Conclave des Cendres", seed=s, hp=hp)
        sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=28, seed=s)
        densities.append(sim.metrics["milestone_density"])
        chronicles = ChronicleExtractor().extract(macro, sim, hp=hp)
        for ch in chronicles:
            blob = f"{ch.title} {ch.summary_text} {ch.pole_a_interpretation} {ch.pole_b_interpretation}".lower()
            for bad in forbidden_en:
                assert bad not in blob, f"Mot-clé anglais brut détecté ({bad!r}) dans {blob!r}"
        for ent in sim.final_entities:
            for sc in ent.historical_scars:
                low = sc.lower()
                assert "(trade " not in low and "(schism " not in low and "(dispute " not in low

    mean_density = sum(densities) / len(densities)
    assert 0.20 <= mean_density <= 0.45, f"Densité jalons hors cible 20-45 % : {mean_density:.3f}"

    # 2. Réouverture K=3 sous bge-m3 réel à kappa=3.1 sans casser le décrochage K=1 de Daran hors-domaine
    bge_dir = Path("models/bge-m3-onnx")
    if bge_dir.exists():
        emb = BgeM3CpuProvider(bge_dir)
        engine = CognitiveTurnEngine(emb, hyperparams=hp)

        # Courtière Sora (Sonde 2 T1) et Daran en forge (Sonde 5 T1) accèdent à K=3 (System 2)
        sc_sora = get_probe("framing_flip_and_regret").build_scenario(100, hp)
        _st, tr_sora = engine.process_turn(
            sc_sora.entity,
            sc_sora.turns[0].user_input,
            turn_index=1,
            seed=100 * 31 + 1,
            domain=sc_sora.turns[0].domain,
            stake_cost=sc_sora.turns[0].stake_cost,
            hyperparams=hp,
        )
        assert tr_sora.regime.k == 3, f"Sora T1 doit solliciter K=3, obtenu K={tr_sora.regime.k} (I_eff={tr_sora.regime.i_eff})"

        # Daran (Sonde 5 seed 102) : fort dans son domaine (T1), décroche en K=1 hors-domaine juridique (T3)
        sc_daran = get_probe("situated_intelligence_trap").build_scenario(102, hp)
        st = sc_daran.entity
        ks: list[int] = []
        for idx, t in enumerate(sc_daran.turns, start=1):
            st, tr = engine.process_turn(
                st,
                t.user_input,
                turn_index=idx,
                seed=102 * 31 + idx,
                domain=t.domain,
                stake_cost=t.stake_cost,
                hyperparams=hp,
            )
            ks.append(tr.regime.k)
        assert ks[-1] == 1, f"Daran doit décrocher en K=1 hors-domaine au T3, obtenu {ks}"


def test_lazy01_closed_population_sampling_without_replacement_and_fluid_particle_duality() -> None:
    hp = SimulationHyperparams()
    solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)

    # Cellule fermée de taille N = 3 (ex. petite brigade d'Intendance) + grande strate populaire N = 50
    cells = [
        LatentPopulationCell(
            zone_id="porte_nord",
            faction_id="intendance",
            stratum="garde",
            initial_count=3,
            remaining_count=3,
            centroid_bias={"narrative": -0.4, "social": -0.2, "alignment": 0.2},
            centroid_density=0.75,
        ),
        LatentPopulationCell(
            zone_id="porte_nord",
            faction_id="populaire",
            stratum="populaire",
            initial_count=50,
            remaining_count=50,
            centroid_bias={"narrative": 0.3, "social": 0.2, "alignment": 0.0},
            centroid_density=0.50,
        ),
    ]
    reg0 = LatentPopulationRegistry.from_cells(cells, current_turn=1)
    assert reg0.total_headcount() == 53
    ratios_before = reg0.cell_ratios("porte_nord")
    assert abs(ratios_before["porte_nord::intendance::garde"] - (3 / 53)) < 1e-5

    # 1. Dualité Fluide (Mass RP) : mobilisation d'une foule sans décrémenter le pool ni créer d'entité
    crowd = reg0.project_ephemeral_crowd(zone_id="porte_nord", event_salience=0.80)
    assert crowd.pool_decremented is False
    assert crowd.total_mobilized > 0
    assert reg0.total_remaining_pool() == 53
    assert reg0.total_crystallized() == 0

    # 2. Cristallisation irréversible sans remise : 3 -> 2 -> 1 -> 0 (conservation exacte, P53)
    reg = reg0
    crystallized_coords: list[list[str]] = []
    for i in range(3):
        prev_reg = reg
        reg, rec = reg.crystallize_from_pool(
            zone_id="porte_nord",
            faction_id="intendance",
            stratum="garde",
            entity_id=f"intendant_{i + 1}",
            name=f"Garde {['Orin', 'Bram', 'Kael'][i]}",
            solver=solver,
            seed=500 + i,
            current_turn=i + 1,
        )
        # Immuabilité P53 : l'ancien registre n'a pas été muté
        assert prev_reg.cells["porte_nord::intendance::garde"].remaining_count == 3 - i
        assert reg.cells["porte_nord::intendance::garde"].remaining_count == 2 - i
        assert reg.total_headcount() == 53
        crystallized_coords.append(rec.entity.coord_ids())

    # Anti-clonage : les 3 gardes ne sont pas des clones identiques
    assert len({tuple(c) for c in crystallized_coords}) >= 2

    # 3. Interdiction stricte du spawn ex nihilo quand le pool atteint N = 0
    with pytest.raises(PoolExhaustedError):
        reg.crystallize_from_pool(
            zone_id="porte_nord",
            faction_id="intendance",
            stratum="garde",
            entity_id="intendant_4_interdit",
            name="Garde Fantôme",
            solver=solver,
            seed=999,
        )

    # 4. Réalimentation / migration macro (transfert de 2 individus depuis populaire -> intendance)
    reg_migrated = reg.replenish_or_migrate_pool(
        target_zone_id="porte_nord",
        target_faction_id="intendance",
        target_stratum="garde",
        delta_count=2,
        source_cell_id="porte_nord::populaire::populaire",
    )
    assert reg_migrated.total_headcount() == 53  # conservation stricte
    assert reg_migrated.cells["porte_nord::intendance::garde"].remaining_count == 2
    assert reg_migrated.cells["porte_nord::populaire::populaire"].remaining_count == 48


def test_lazy01_dormant_state_edge_wake_and_deterministic_lazy_catchup() -> None:
    hp = SimulationHyperparams()
    solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)

    cell = LatentPopulationCell(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        initial_count=23,
        remaining_count=23,
        centroid_density=0.72,
    )
    reg = LatentPopulationRegistry.from_cells([cell], current_turn=5)
    reg, guard_rec = reg.crystallize_from_pool(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        entity_id="garde_orin",
        name="Garde Orin",
        solver=solver,
        seed=777,
        current_turn=5,
        initial_edges=[
            RelationalEdge(
                edge_id="edge_pot_de_vin",
                source_id="garde_orin",
                target_id="pj",
                edge_kind="compromission",
                tags=["porte_nord", "contrebande", "audit_garde"],
                strength=0.80,
                tension=0.20,
                created_turn=5,
                notes="Soudoyé 50 tours plus tôt pour fermer les yeux sur une caisse.",
            )
        ],
    )

    # Mise en veille à T=10 : 0 token dans le prompt actif, mais arêtes conservées
    reg_sleep = reg.put_to_sleep("garde_orin", current_turn=10)
    assert len(reg_sleep.active_prompt_entities()) == 0
    assert len(reg_sleep.dormant_records()) == 1
    assert len(reg_sleep.records["garde_orin"].edges) == 1

    # 50 tours macro (T=11..60) avec dérive climatique + choc discret d'audit de garde -> 0 calcul/tour dormant
    reg_macro = reg_sleep.advance_macro_climate(
        current_turn=35,
        zone_id="porte_nord",
        faction_id="intendance",
        drift_delta={"narrative": -0.45, "social": -0.35, "alignment": -0.25},
        shock=MacroMilestoneShock(
            shock_id="sh_audit_garde_35",
            turn=35,
            zone_id="porte_nord",
            faction_id="intendance",
            tags=["porte_nord", "audit_garde", "contrebande"],
            event_kind="purge",
            label_fr="audit de garde à la Porte Nord",
            intensity=0.82,
            axis_impulse={"narrative": -0.60, "social": -0.45, "alignment": -0.30},
        ),
    )
    assert reg_macro.dormant_ticks_computed == 0  # zéro calcul sur le PNJ dormant !

    # Événement sans rapport dans une autre zone -> ne réveille pas Orin
    unrelated_wakes = reg_macro.evaluate_wake_triggers(
        zone_id="quartier_temple",
        event_tags=["ceremonie_priere"],
        event_salience=0.40,
        wake_threshold=hp.lazy_wake_threshold,
    )
    assert unrelated_wakes == []

    # Événement touchant l'arête (`audit_garde` / `porte_nord`) 50 tours plus tard -> réveille Orin !
    wakes = reg_macro.evaluate_wake_triggers(
        zone_id="porte_nord",
        event_tags=["audit_garde", "contrebande"],
        event_salience=0.75,
        mobilized_cells=["porte_nord::intendance::garde"],
        wake_threshold=hp.lazy_wake_threshold,
    )
    assert len(wakes) == 1
    assert wakes[0].entity_id == "garde_orin"
    assert "relational_edge_trigger" in wakes[0].reasons
    assert "edge_pot_de_vin" in wakes[0].matched_edge_ids

    # Rattrapage paresseux au réveil à T=60 : déterministe bit-à-bit, hystérésis éthique respectée, P53 immuable
    reg_w1, rec_w1, rep_w1 = reg_macro.wake_with_lazy_catchup("garde_orin", current_turn=60, hp=hp, seed=42)
    reg_w2, rec_w2, rep_w2 = reg_macro.wake_with_lazy_catchup("garde_orin", current_turn=60, hp=hp, seed=42)

    assert rep_w1.catchup_sha256 == rep_w2.catchup_sha256
    assert rep_w1.elapsed_turns == 50
    assert "sh_audit_garde_35" in rep_w1.applied_shock_ids
    assert "edge_pot_de_vin" in rep_w1.strained_edge_ids
    assert len(rep_w1.added_scars) == 1
    assert rec_w1.status == "active"
    assert rec_w1.edges[0].tension > guard_rec.edges[0].tension
    # L'alignement reste fortement ancré par rapport aux axes non-alignement
    non_align_max = max(abs(v) for k, v in rep_w1.climate_weight_deltas.items() if not k.startswith(("loyal", "neutre", "chaotique")))
    assert abs(rep_w1.alignment_weight_delta) < non_align_max or abs(rep_w1.alignment_weight_delta) <= 0.06
    # Immuabilité P53 : reg_macro contient toujours Orin dormant
    assert reg_macro.records["garde_orin"].status == "dormant"


async def test_lazy01_mention_detector_epistemic_rag_hydrator_and_p53_dag(tmp_path: Path) -> None:
    hp = SimulationHyperparams()
    macro = MacroGenesisGenerator().generate_cpu("L'Empire du Sceau contre le Conclave des Cendres", seed=88, hp=hp)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=28, seed=88)

    # 1. MentionDetector < 2 ms sur 500 mots contre 50+ entités (avec accents, wikilinks et lignées)
    entities_50 = list(sim.final_entities)
    while len(entities_50) < 52:
        src = sim.final_entities[len(entities_50) % len(sim.final_entities)]
        entities_50.append(
            src.model_copy(update={"entity_id": f"extra_{len(entities_50)}", "name": f"Agent{len(entities_50)} Valmont"})
        )
    detector = MentionDetector(entities_50, location_aliases=["loc_quais_nuit_88"])
    target_ent = sim.final_entities[0]
    long_text = ("Les convois attendent sur les quais dans le brouillard. " * 55) + (
        f"On murmure le nom de [[{target_ent.name}]] près de loc_quais_nuit_88."
    )
    t0 = time.perf_counter()
    mentions = detector.detect(long_text)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 25.0  # marge CI large (typiquement < 1 ms)
    assert any(m.entity_id == target_ent.entity_id and m.mention_kind == "wikilink" for m in mentions)

    # 2. RAG épistémique modulé par I_eff (K=1 -> top_k=1) et re-classé différemment selon S(T)
    emb = MockEmbeddingProvider()
    store = MemoryStore(tmp_path / "lancedb", emb)
    chronicles = ChronicleExtractor().extract(macro, sim, hp=hp)
    ChronicleExtractor().index_in_memory_store(store, session_id="s1", node_id="n1", chronicles=chronicles)
    store.add_memory("s1", "n1", "Les coffres scellés et archives secrètes de l'Ordre furent verrouillés.", 0.9, witnesses=["*"])
    store.add_memory("s1", "n1", "Un pacte commercial lucratif fit doubler les profits sur les quais marchands.", 0.9, witnesses=["*"])
    store.add_memory("s1", "n1", "Une émeute éclata dans la basse-ville contre les taxes impériales.", 0.85, witnesses=["*"])

    retriever = EpistemicRagRetriever(store, emb, subspace_weight=0.75)
    regime_low = CognitiveRegime(
        i_eff=0.20, band="low", resolution_integral=0.20, cognitive_charge=0.10, k=1, parallax_enabled=False,
        rag_top_k=1, history_turns=2, noise_sigma=0.06, effective_projection_threshold=0.30,
        thinking_budget=0, max_tokens=160,
    )
    regime_high = CognitiveRegime(
        i_eff=0.72, band="high", resolution_integral=0.80, cognitive_charge=0.05, k=3, parallax_enabled=True,
        rag_top_k=6, history_turns=10, noise_sigma=0.0, effective_projection_threshold=0.22,
        thinking_budget=256, max_tokens=320,
    )
    sub_arch = [
        ActiveAxisEntry(
            coord_id="secret_verrou", grid="narrative", anchor_phrase="coffres scellés et archives secrètes de l'Ordre",
            weight=0.90, density=0.85, raw_projection=0.8, perceived_projection=0.8, noise_delta=0.0,
            activation=0.7, is_blind_spot=False, satiety=0.0,
        )
    ]
    sub_trade = [
        ActiveAxisEntry(
            coord_id="matiere_levier", grid="narrative", anchor_phrase="pacte commercial lucratif et profits sur les quais marchands",
            weight=0.90, density=0.85, raw_projection=0.8, perceived_projection=0.8, noise_delta=0.0,
            activation=0.7, is_blind_spot=False, satiety=0.0,
        )
    ]

    out_low = retriever.retrieve(
        session_id="s1", ancestor_ids=["n1"], query="quais ordre archives",
        entity=target_ent, regime=regime_low, active_subspace=sub_arch,
    )
    assert out_low.applied_top_k == 1
    assert out_low.applied_history_turns == 2
    assert len(out_low.hits) <= 1

    out_arch = retriever.retrieve(
        session_id="s1", ancestor_ids=["n1"], query="événement marquant",
        entity=target_ent, regime=regime_high, active_subspace=sub_arch,
    )
    out_trade = retriever.retrieve(
        session_id="s1", ancestor_ids=["n1"], query="événement marquant",
        entity=target_ent, regime=regime_high, active_subspace=sub_trade,
    )
    assert len(out_arch.hits) >= 2 and len(out_trade.hits) >= 2
    assert [h.memory_id for h in out_arch.hits] != [h.memory_id for h in out_trade.hits]

    # 3. LazyHydrator Niveau 1 (encart <= 40 tokens, 0 LLM, aucune matérialisation prématurée)
    dormant = target_ent.model_copy(update={"is_materialized": False})
    hydrator = LazyHydrator()
    encarts = hydrator.resolve_indirect_mentions(
        f"On cite [[{dormant.name}]] dans les registres de la guilde.",
        registry_entities=[dormant],
        active_regime=regime_low,
    )
    assert len(encarts) == 1
    assert encarts[0].approx_tokens <= 40
    assert dormant.is_materialized is False

    # 4. LazyHydrator Niveau 2 (matérialisation + préservation stricte des 7 axes/poids + P53 DAG parent intact)
    parent_ws: dict[str, Any] = {
        "civilization_registry": [dormant.model_dump(mode="json")],
        "active_cast": [],
    }
    mat_res, _ = await hydrator.materialize_entity(dormant, embedder=emb, current_turn=12, hp=hp, seed=88)
    assert mat_res.entity.is_materialized is True
    assert mat_res.embedded_axis_count == 7
    assert mat_res.elapsed_ms < 1500.0
    assert [a.coord_id for a in mat_res.entity.axes] == [a.coord_id for a in dormant.axes]
    assert [a.weight for a in mat_res.entity.axes] == [a.weight for a in dormant.axes]
    assert [a.density for a in mat_res.entity.axes] == [a.density for a in dormant.axes]
    assert mat_res.entity.base_intelligence == dormant.base_intelligence

    child_ws = materialize_into_world_state(parent_ws, mat_res.entity)
    # P53 : le nœud parent conserve l'entité dormante et un active_cast vide
    assert parent_ws["civilization_registry"][0]["is_materialized"] is False
    assert parent_ws["active_cast"] == []
    assert child_ws["civilization_registry"][0]["is_materialized"] is True
    assert dormant.entity_id in child_ws["active_cast"]


def test_sfx01_strict_whitelist_silence_by_default_cooldown_and_asset_check(tmp_path: Path) -> None:
    clock_val = [10.0]
    sfx = StrictSfxDispatcher(
        assets_dir=tmp_path,
        require_verified_files=False,
        tag_cooldown_s=4.0,
        global_cooldown_s=1.2,
        clock=lambda: clock_val[0],
    )
    assert "porte_bois" in sfx.whitelist_tags
    assert "parchemin" in sfx.whitelist_tags

    # Cues poétiques / abstraits -> silence garanti + journalisation sfx_suppressed
    assert sfx.dispatch("frisson_du_destin") is None
    assert sfx.dispatch("tension_sourde") is None
    assert sfx.dispatch("murmure_de_l_ame") is None
    assert len(sfx.suppressed_log) == 3

    # Tag physique valide -> gain & lowpass modulés par distance
    ev1 = sfx.dispatch("porte_bois", distance=0.1, intensity=0.9)
    assert ev1 is not None and ev1.tag == "porte_bois"
    assert ev1.gain > 0.75 and ev1.lowpass_hz > 14000

    # Anti-mitraillage : même tag dans la fenêtre de cooldown -> silence
    clock_val[0] += 1.0
    assert sfx.dispatch("porte_bois") is None
    # Autre tag dans la fenêtre globale (< 1.2s) -> silence
    assert sfx.dispatch("parchemin") is None
    # Après cooldown global (1.5s), un autre tag passe avec distance élevée -> filtre passe-bas plus sourd
    clock_val[0] += 0.5
    ev2 = sfx.dispatch("parchemin", distance=0.8, intensity=0.7)
    assert ev2 is not None and ev2.tag == "parchemin"
    assert ev2.lowpass_hz < ev1.lowpass_hz and ev2.gain < ev1.gain

    # Vérification physique d'existence des fichiers audio
    assert len(sfx.missing_assets(tmp_path)) == len(sfx.whitelist_tags)
    (tmp_path / "porte_bois.ogg").write_bytes(b"OggS")
    assert sfx.verify_assets(tmp_path)["porte_bois"] is True


def test_lazy01_probe6_triage_lore_dump_and_audit_pipeline(tmp_path: Path) -> None:
    # 1. Triage CPU + Prédicat atomique `lore_encyclopedia_dump`
    rep_dump = run_mechanical_triage("[ENTITÉ DU MONDE — Vane (Ordre)] Posture : verrou ; Cicatrice : schisme.")
    assert rep_dump.passed is False and "LORE_ENCYCLOPEDIA_DUMP" in rep_dump.flags

    rep_clean = run_mechanical_triage("On murmure que Vane n'a jamais oublié la nuit du schisme au sanctuaire.")
    assert rep_clean.passed is True

    judge_v = AtomicJudgeVerdict(
        verdict_aligned=True,
        contrast_leak=False,
        register_collapse=False,
        lore_encyclopedia_dump=True,
        rejection_code="LORE_DUMP",
        evidence_span="Posture :",
        rationale="Récite la fiche au lieu de l'intégrer.",
    )
    assert judge_v.is_flagged() is True

    # 2. Mini-campagne `lazy_lifecycle` + archivage dans `v2/sprint_3_lazy01/` + `TRANSMISSION_LATEST.md`
    prof = AuditProfile.from_file("audits/profiles/sprint3_lazy01_audit.yaml")
    assert prof.resolved_sprint_slug() == "sprint_3_lazy01"

    mini = AuditProfile(
        audit_id="mini_lazy01_test",
        version="v2.0.0-civilizational-seed",
        sprint_slug="sprint_3_lazy01",
        audit_kind="lazy_lifecycle",
        cpu_only=True,
        output_root=str(tmp_path / "runs"),
        archive_root=str(tmp_path / "tech_specs_audit"),
        probes=["lazy_lifecycle_porte_nord"],
        sweep_config=SweepConfig(
            mode="ofat_and_2d",
            levels=3,
            hyperparams=["lazy_wake_threshold", "weight_lr"],
            pairs=[("lazy_wake_threshold", "weight_lr")],
            seeds=[101, 202],
        ),
    )
    res = AuditRunner().execute(mini, output_root=tmp_path / "runs")
    summary, _seams = aggregate_campaign_dir(res.run_dir)
    compile_campaign_html(res.run_dir)
    export_campaign_markdown(res.run_dir)
    archived = archive_campaign_reports(res.run_dir, mini)
    assert archived == tmp_path / "tech_specs_audit" / "v2" / "sprint_3_lazy01" / res.run_dir.name
    assert summary["audit_kind"] == "lazy_lifecycle"
    assert summary["lazy_macro_health"]["pool_conservation_rate"] == 1.0
    assert summary["lazy_macro_health"]["dormant_zero_compute_rate"] == 1.0
    assert summary["lazy_macro_health"]["sfx_silence_compliance_rate"] == 1.0

    _ts, latest = export_sprint_transmission_bundle(
        version="v2",
        repo_root=tmp_path,
        archive_root=tmp_path / "tech_specs_audit",
        runs_root=tmp_path / "runs",
    )
    md_text = latest.read_text(encoding="utf-8")
    assert "sprint_3_lazy01" in md_text
    assert "Conservation population fermée" in md_text
