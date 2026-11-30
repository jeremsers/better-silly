"""Tests unitaires et d'intégration Sprint 4 — Micro-dettes V2-J3 & UI-02 (endpoints, Low-Input, Forge, SFX)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.civilization.chronicle_extractor import ChronicleExtractor
from backend.civilization.macro_genesis import MacroGenesisGenerator
from backend.civilization.silent_simulator import SilentCivilizationSimulator
from backend.cognitive.embedding_bridge import MockEmbeddingProvider
from backend.cognitive.low_input import generate_weighted_choices, refine_player_input_once
from backend.cognitive.models import SimulationHyperparams
from backend.cognitive.solver import ConstrainedEntitySolver
from backend.cognitive.transmission import contains_technical_leak
from backend.cognitive.world_tensor import WorldProbabilityTensor
from backend.config import ConfigManager
from backend.database import SCHEMA_VERSION
from backend.main import create_app
from backend.memory.latent_population import (
    LatentPopulationCell,
    LatentPopulationRegistry,
    MacroMilestoneShock,
    RelationalEdge,
)
from backend.memory.lazy_hydrator import LazyHydrator
from backend.memory.memory_store import MemoryStore


def test_v2_j3_micro_debts_minor_shock_no_edge_wake_encart_cap_and_french_capitalization() -> None:
    """Vérifie l'apurement complet des 3 micro-dettes V2-J3."""
    hp = SimulationHyperparams()
    solver = ConstrainedEntitySolver(WorldProbabilityTensor(), hp)
    ent_edge = solver.sample_one(seed=42, entity_id="garde_orin", name="Garde Orin", faction="intendance")
    ent_no_edge = solver.sample_one(seed=43, entity_id="citoyen_milo", name="Milo des Basses-Terres", faction="intendance")

    cell = LatentPopulationCell(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        initial_count=5,
        remaining_count=5,
    )
    reg = LatentPopulationRegistry.from_cells([cell], current_turn=1)
    reg, _ = reg.crystallize_from_pool(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        entity_id="garde_orin",
        name="Garde Orin",
        solver=solver,
        seed=42,
        current_turn=1,
        initial_edges=[
            RelationalEdge(
                edge_id="edge_pot_de_vin",
                source_id="garde_orin",
                target_id="pj",
                edge_kind="compromission",
                tags=["porte_nord", "contrebande", "audit_garde"],
                strength=0.80,
                tension=0.20,
                created_turn=1,
            )
        ],
    )
    reg, milo_rec = reg.crystallize_from_pool(
        zone_id="porte_nord",
        faction_id="intendance",
        stratum="garde",
        entity_id="citoyen_milo",
        name="Milo des Basses-Terres",
        solver=solver,
        seed=43,
        current_turn=1,
        initial_edges=[],  # AUCUNE arête directe
    )
    ent_no_edge = milo_rec.entity
    reg = reg.put_to_sleep("garde_orin", current_turn=5)
    reg = reg.put_to_sleep("citoyen_milo", current_turn=5)

    # 1. Choc mineur (< 0.40) laisse l'arête détendue ; choc majeur (>= 0.40) la met sous tension
    reg_minor = reg.advance_macro_climate(
        current_turn=10,
        zone_id="porte_nord",
        faction_id="intendance",
        drift_delta={"narrative": -0.05},
        shock=MacroMilestoneShock(
            shock_id="sh_minor",
            turn=10,
            zone_id="porte_nord",
            faction_id="intendance",
            tags=["porte_nord", "contrebande"],
            event_kind="trade",
            label_fr="rumeur mineure sur le port",
            intensity=0.25,
            axis_impulse={"narrative": -0.10},
        ),
    )
    _, _, rep_minor = reg_minor.wake_with_lazy_catchup("garde_orin", current_turn=12, hp=hp, seed=42)
    assert rep_minor.strained_edge_ids == []  # arête NON mise sous tension sur choc mineur

    reg_major = reg.advance_macro_climate(
        current_turn=10,
        zone_id="porte_nord",
        faction_id="intendance",
        drift_delta={"narrative": -0.30},
        shock=MacroMilestoneShock(
            shock_id="sh_major",
            turn=10,
            zone_id="porte_nord",
            faction_id="intendance",
            tags=["porte_nord", "audit_garde", "contrebande"],
            event_kind="purge",
            label_fr="saisie armée des greniers",
            intensity=0.82,
            axis_impulse={"narrative": -0.55},
        ),
    )
    _, _, rep_major = reg_major.wake_with_lazy_catchup("garde_orin", current_turn=12, hp=hp, seed=42)
    assert "edge_pot_de_vin" in rep_major.strained_edge_ids

    # 2. Réveil sans arête relationnelle directe (`stratum_resonance_no_edge`) sensible à `lazy_wake_threshold`
    wakes_low = reg.evaluate_wake_triggers(
        zone_id="porte_nord",
        event_tags=["rationnement"],
        event_salience=0.45,
        wake_threshold=0.25,
        semantic_resonance_by_entity={"citoyen_milo": 0.62},
    )
    wakes_high = reg.evaluate_wake_triggers(
        zone_id="porte_nord",
        event_tags=["rationnement"],
        event_salience=0.45,
        wake_threshold=0.80,
        semantic_resonance_by_entity={"citoyen_milo": 0.62},
    )
    milo_low = next((w for w in wakes_low if w.entity_id == "citoyen_milo"), None)
    milo_high = next((w for w in wakes_high if w.entity_id == "citoyen_milo"), None)
    assert milo_low is not None and "stratum_resonance_no_edge" in milo_low.reasons
    assert milo_high is None

    # 3. Sécurité encart Niveau 1 (<= 40 tokens même sur noms/factions/cicatrices très longs)
    long_ent = ent_no_edge.model_copy(
        update={
            "is_materialized": False,
            "name": "Archiviste-Général Maximilien de la Haute-Citadelle Septentrionale des Cendres",
            "faction": "conclave_imperial_des_archives_souveraines_et_du_sceau_perpetuel",
            "historical_scars": [
                "Cicatrice politique interminable issue du grand blocus hivernal des greniers du nord " * 3,
                "Exil prolongé après la révolte des artisans et la chute de la tour orientale " * 3,
            ],
        }
    )
    hydrator = LazyHydrator()
    encarts = hydrator.resolve_indirect_mentions(
        "On évoque l'Archiviste-Général Maximilien de la Haute-Citadelle Septentrionale des Cendres au conseil.",
        registry_entities=[long_ent],
    )
    assert len(encarts) == 1
    assert encarts[0].approx_tokens <= 40

    # 4. Majuscule de début de phrase dans les récits de pôles (`silent_simulator` & `chronicle_extractor`)
    macro = MacroGenesisGenerator().generate_cpu("L'Empire du Sceau contre le Conclave des Cendres", seed=77, hp=hp)
    sim = SilentCivilizationSimulator().simulate(macro, hp=hp, population_size=24, seed=77)
    chronicles = ChronicleExtractor().extract(macro, sim, hp=hp)
    assert len(chronicles) >= 1
    for ch in chronicles:
        for narrative in (ch.pole_a_interpretation, ch.pole_b_interpretation):
            assert narrative[0].isupper(), f"Pole narrative should start with uppercase: {narrative!r}"


def test_ui02_low_input_choices_zero_jargon_and_one_click_refine() -> None:
    hp = SimulationHyperparams()
    ent = ConstrainedEntitySolver(WorldProbabilityTensor(), hp).sample_one(
        seed=12, entity_id="npc_maren", name="Intendante Maren", faction="ordre_du_sceau"
    )
    choices = generate_weighted_choices(ent, scene_context="Quais du Sceau", seed=12)
    assert len(choices) == 4
    assert [c.axis for c in choices] == ["raison", "empathie", "audace", "detour"]
    for c in choices:
        assert contains_technical_leak(c.text) == []
        assert contains_technical_leak(c.label) == []
        assert 0.0 < c.priority_weight <= 1.0

    r = refine_player_input_once("verifier les caisses", scene_cue="Quais du Sceau", active_npc_name="Intendante Maren")
    assert r.changed is True
    assert r.refined_text[0].isupper()
    assert r.refined_text.endswith((".", "»", "!", "?"))
    assert "Intendante Maren" in r.refined_text


def test_ui02_fastapi_endpoints_preserve_schema_v4_and_dag_immutability(tmp_path: Path) -> None:
    assert SCHEMA_VERSION == 4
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
        app.state.memory = MemoryStore(tmp_path / "api_lancedb", MockEmbeddingProvider())

        # 1. Création session + genèse civilisationnelle
        s_resp = client.post("/sessions", json={"title": "Test UI-02"})
        assert s_resp.status_code == 201
        sess_id = s_resp.json()["session"]["id"]

        g_resp = client.post(
            f"/sessions/{sess_id}/civilization/generate",
            json={
                "founding_phrase": "L'Empire du Sceau contre le Conclave des Cendres",
                "seed": 505,
                "population_size": 24,
            },
        )
        assert g_resp.status_code == 201
        gen_body = g_resp.json()
        gen_node_id = gen_body["node_id"]

        # Lit l'état du nœud de genèse pour récupérer un PNJ dormant et un alias de lieu
        gen_state = app.state.db.get_node_state(gen_node_id)
        assert gen_state is not None
        dormant_list = gen_state.world_state["civilization_registry"]
        assert len(dormant_list) >= 15
        target_dormant_id = dormant_list[0]["entity_id"]
        loc_alias = gen_state.world_state["location_seeds"][0]["alias"]
        parent_registry_count_before = len(dormant_list)

        # 2. Matérialisation LAZY-01 sur un nouveau nœud immuable (P53 : le nœud parent reste intact)
        mat_resp = client.post(
            f"/sessions/{sess_id}/civilization/materialize",
            json={"entity_id": target_dormant_id, "parent_node_id": gen_node_id, "seed": 505},
        )
        assert mat_resp.status_code == 201
        mat_body = mat_resp.json()
        assert mat_body["entity"]["entity_id"] == target_dormant_id
        assert mat_body["entity"]["is_materialized"] is True
        assert target_dormant_id in mat_body["active_cast"]
        assert mat_body["node_id"] != gen_node_id

        # Vérifie l'immuabilité P53 du nœud parent
        parent_after = app.state.db.get_node_state(gen_node_id)
        assert parent_after is not None
        assert len(parent_after.world_state["civilization_registry"]) == parent_registry_count_before

        # 3. Forge située au clic manuel (architecture de base conservée + mutations)
        forge_resp = client.post(
            f"/sessions/{sess_id}/forge/resolve",
            json={
                "alias": loc_alias,
                "node_id": mat_body["node_id"],
                "controlling_faction": "Conclave des Cendres",
                "siege_active": True,
                "damage_level": 0.6,
            },
        )
        assert forge_resp.status_code == 200
        forge_payload = forge_resp.json()["comfyui_payload"]
        assert forge_payload["alias"] == loc_alias
        assert "Conclave des Cendres" in forge_payload["positive_prompt"]

        # 4. Low-Input 4 choix pondérés zéro jargon
        ch_resp = client.post(
            f"/sessions/{sess_id}/ui/low-input-choices",
            json={"node_id": mat_body["node_id"], "entity_id": target_dormant_id, "seed": 505},
        )
        assert ch_resp.status_code == 200
        ch_items = ch_resp.json()["items"]
        assert len(ch_items) == 4
        assert all(contains_technical_leak(it["text"]) == [] for it in ch_items)

        # 5. Raffinement 1-clic
        ref_resp = client.post(
            f"/sessions/{sess_id}/ui/refine",
            json={"text": "j'ouvre la caisse scellee", "active_npc_name": mat_body["entity"]["name"]},
        )
        assert ref_resp.status_code == 200
        assert ref_resp.json()["changed"] is True

        # 6. SFX stricts (silence par défaut sur cue abstrait, jeu sur cue physique)
        sfx_abs = client.post(f"/sessions/{sess_id}/ui/sfx-dispatch", json={"cue": "frisson_du_destin"})
        assert sfx_abs.status_code == 200
        assert sfx_abs.json()["played"] is False

        sfx_phys = client.post(f"/sessions/{sess_id}/ui/sfx-dispatch", json={"cue": "porte_bois"})
        assert sfx_phys.status_code == 200
        assert sfx_phys.json()["played"] is True
        assert sfx_phys.json()["event"]["tag"] == "porte_bois"
