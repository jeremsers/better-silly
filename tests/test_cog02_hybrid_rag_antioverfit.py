"""COG-02 — Moteur anti-bruit hybride (lexical + vecteur + GraphRAG 1-Hop) & anti-overfitting
(éviction du Bloc 4, période réfractaire P38, trace `nodes.rag_trace_json`)."""

from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

import pytest

from backend.config import Settings
from backend.database import SCHEMA_VERSION, Database
from backend.memory.graph_rag import (
    COOLDOWN_PENALTY,
    STOPWORDS_SIGNIFICANT,
    admitted,
    compute_lexical_overlap,
    hybrid_score,
    strip_wikilinks,
    tokenize_significant,
)
from backend.models.dag import NodeCreate, NodeType, SessionCreate
from backend.orchestrator.prompt_builder import PromptBuilder

from .cog_support import CogLlama, ControlledEmbedder, at_cosine, axis, dialogue, narration, play, stage, start_app, store
from .conftest import drain_sidecar
from .test_prompt_builder import WordCounter


# --------------------------------------------------------------------------- graph_rag : fonctions pures
def test_tokenize_significant_drops_stopwords_and_ubiquitous_narrative_words() -> None:
    assert {"joueur", "regarde", "dit", "dans", "avec", "vers", "tour", "scene", "the", "quelle"} <= STOPWORDS_SIGNIFICANT
    tokens = tokenize_significant("Le joueur regarde Julien dans la Boutique et lui dit : « l'Épée ! »")
    assert tokens == {"julien", "boutique", "epee"}
    assert tokenize_significant("Les fioles de poisons") == tokenize_significant("la fiole du poison")


def test_lexical_overlap_formula_with_wikilink_bonus() -> None:
    query = tokenize_significant("Je cherche la fiole de poison")          # {cherche, fiole, poison}
    doc = "Mara cache la [[fiole]] de poison."                              # T_d = {mara, cache, fiole, poison}
    expected = (2 + 2 * 1) / math.sqrt(3 * 4)                               # |Tq∩Td| = 2, |Tq∩Wd| = 1
    assert compute_lexical_overlap(query, doc, ["fiole"]) == pytest.approx(min(1.0, expected))
    assert compute_lexical_overlap(query, doc, []) == pytest.approx(2 / math.sqrt(12))
    # Le nom d'une entité active mentionné dans le souvenir compte comme un lien.
    assert compute_lexical_overlap({"mara"}, doc, [], entity_names=["Mara"]) == pytest.approx(min(1.0, 3 / 2))
    assert compute_lexical_overlap(set(), doc, ["fiole"]) == 0.0
    assert strip_wikilinks("[[Mara]] cache la [[fiole de poison|fiole]].") == "Mara cache la fiole."


def test_hybrid_score_and_strict_admission_rule() -> None:
    assert hybrid_score(0.80, 0.50, 0.60) == pytest.approx(0.70 * 0.80 + 0.30 * 0.50 + 0.10 * 0.60)
    # Zone de bruit bge-m3 (cos < 0,62) sans aucun token significatif partagé : rejet, même avec un score élevé.
    assert not admitted(cosine=0.61, shared_tokens=0, score=0.90)
    assert admitted(cosine=0.61, shared_tokens=1, score=0.60)
    assert admitted(cosine=0.70, shared_tokens=0, score=0.60)
    assert not admitted(cosine=0.90, shared_tokens=3, score=0.519)  # sous le seuil hybride 0,52
    assert COOLDOWN_PENALTY == 0.25


# --------------------------------------------------------------------------- MemoryStore : recall hybride
def _vec_store(tmp_path: Path, query: str, memories: list[tuple[str, str, float, float, list[str] | None]],
               **query_axis) -> tuple:
    """Souvenirs dont le cosinus avec la requête est imposé : (node_id, résumé, cosinus, importance, témoins)."""
    embedder = ControlledEmbedder()
    embedder.set(query, axis(0))
    memory = store(tmp_path, embedder)
    for index, (node_id, summary, cos, importance, witnesses) in enumerate(memories):
        embedder.set(summary, at_cosine(cos, 0, 10 + index))
        memory.add_memory("s", node_id, summary, importance, witnesses=witnesses)
    return memory, embedder


def test_off_topic_query_returns_no_memory(tmp_path: Path) -> None:
    """Gate 2 : le bruit 0,45–0,58 de bge-m3 sans recouvrement lexical ne franchit jamais le garde-fou."""
    query = "Quelle heure est-il ?"
    memory, _ = _vec_store(tmp_path, query, [
        ("n1", "Mara cache une fiole de poison dans la réserve.", 0.58, 0.9, None),
        ("n2", "Le capitaine Valer confisque la clé rouillée.", 0.52, 0.8, None),
        ("n3", "Une pluie fine tombe sur les quais du port.", 0.45, 0.3, None),
    ])
    lineage = ["n0", "n1", "n2", "n3"]
    # Recherche vectorielle nue (CORE-04) : le bruit remonte…
    assert len(memory.search_memories("s", lineage, query, top_k=3)) == 3
    # … le moteur hybride le bloque intégralement.
    result = memory.recall("s", lineage, query, top_k=3)
    assert result.hits == [] and result.trace["injected_node_ids"] == []
    assert result.trace["rejected_count"] == 3
    assert memory.search_memories("s", lineage, query, top_k=3, hybrid=True) == []


def test_shared_significant_token_rescues_a_moderate_cosine(tmp_path: Path) -> None:
    query = "Où est cachée la fiole de poison ?"
    memory, _ = _vec_store(tmp_path, query, [
        ("n1", "Mara cache la [[fiole]] de poison sous le comptoir.", 0.58, 0.8, None),
        ("n2", "Une pluie fine tombe sur les quais du port.", 0.58, 0.8, None),
    ])
    result = memory.recall("s", ["n1", "n2"], query, top_k=3)
    assert [h.node_id for h in result.hits] == ["n1"]
    hit = result.hits[0]
    assert (hit.hop, hit.cosine) == (0, pytest.approx(0.58, abs=1e-5))
    assert hit.score == pytest.approx(hybrid_score(hit.cosine, hit.lexical, 0.8))


def test_hop1_wikilink_neighbor_respects_lineage_witnesses_and_rarity(tmp_path: Path) -> None:
    query = "Je demande à Julien où est le poison."
    memory, _ = _vec_store(tmp_path, query, [
        ("n1", "[[Julien]] trouve le poison dans la [[Réserve]].", 0.80, 0.7, ["Julien"]),   # Hop 0
        ("n2", "La [[Réserve]] est fermée par une grille neuve.", 0.10, 0.4, ["Julien"]),  # voisin Hop 1
        ("n3", "Mara force la [[Réserve]] une nuit sans lune.", 0.12, 0.9, ["Mara"]),      # témoin absent
        ("b1", "La [[Réserve]] brûle entièrement.", 0.15, 0.9, None),                     # autre branche
        ("n4", "[[Julien]] compte la recette.", 0.05, 0.3, ["Julien"]),                   # lien trop commun
        ("n5", "[[Julien]] salue un client.", 0.05, 0.3, ["Julien"]),
        ("n6", "[[Julien]] ferme la boutique.", 0.05, 0.3, ["Julien"]),
    ])
    lineage = ["n0", "n1", "n2", "n3", "n4", "n5", "n6"]
    result = memory.recall("s", lineage, query, top_k=3, active_witnesses=["Julien"])
    assert [(h.node_id, h.hop) for h in result.hits] == [("n1", 0), ("n2", 1)]
    assert result.trace["hop0_ids"] == ["n1"] and result.trace["hop1_ids"] == ["n2"]
    assert result.trace["memories"][1]["via"] == "Réserve"
    assert "b1" not in result.trace["injected_node_ids"]  # isolation DAG : jamais de rebond hors lignée


def test_exclusion_and_cooldown_in_search_memories(tmp_path: Path) -> None:
    query = "Je cherche le poison."
    memory, embedder = _vec_store(tmp_path, query, [
        ("n1", "Mara cache la [[fiole]] de poison.", 0.80, 0.5, None),
        ("n2", "Julien soupçonne un poison dans la réserve.", 0.75, 0.5, None),
    ])
    embedder.set("Je cherche la fiole.", axis(0))
    lineage = ["n0", "n1", "n2"]
    assert [h.node_id for h in memory.recall("s", lineage, query).hits] == ["n1", "n2"]
    # Éviction : un nœud exclu n'est jamais rendu, quel que soit son score.
    excluded = memory.recall("s", lineage, query, exclude_node_ids={"n1"})
    assert [h.node_id for h in excluded.hits] == ["n2"] and excluded.trace["evicted_bloc4_count"] == 1
    # Cooldown P38 : n1 injecté au tour précédent retourne en dormance (0,716 − 0,25 < 0,52).
    cooled = memory.recall("s", lineage, query, cooldown_node_ids={"n1"})
    assert [h.node_id for h in cooled.hits] == ["n2"]
    assert cooled.trace["cooldown_penalized_ids"] == ["n1"]
    assert [h.node_id for h in memory.search_memories("s", lineage, query, hybrid=True,
                                                      cooldown_node_ids={"n1"})] == ["n2"]
    # Rappel lexical explicite d'un de ses wikilinks : la pénalité est levée.
    recalled = memory.recall("s", lineage, "Je cherche la fiole.", cooldown_node_ids={"n1"})
    assert recalled.hits[0].node_id == "n1" and recalled.trace["cooldown_penalized_ids"] == []


# --------------------------------------------------------------------------- PromptBuilder : Bloc 3 ∩ Bloc 4 = ∅
@pytest.fixture
def lineage_world(tmp_path: Path) -> dict:
    db = Database(tmp_path / "dag.sqlite").initialize()
    boot = db.create_session(SessionCreate(title="Ruelle", entities=[{"name": "Julien"}, {"name": "Mara"}]), {})
    embedder = ControlledEmbedder()
    memory = store(tmp_path, embedder)
    return {"db": db, "boot": boot, "sid": boot.session.id, "memory": memory, "embedder": embedder}


def _chain(world: dict, turns: list[dict]) -> list[str]:
    """Tours enchaînés depuis la racine : {input, output, events?, rag_trace?, memory?: (résumé, cos, témoins…)}."""
    db, parent = world["db"], world["boot"].root_node.node_id
    state = world["boot"].root_state
    ids = []
    for turn in turns:
        node, _ = db.create_node_with_state(
            NodeCreate(session_id=world["sid"], parent_id=parent, node_type=NodeType.TURN,
                       user_raw_input=turn["input"], assistant_output=turn["output"],
                       xray_metadata={"events": turn.get("events", [])}, rag_trace=turn.get("rag_trace", {})),
            state.world_state, state.npc_agendas, {})
        if "memory" in turn:
            summary, cos, witnesses, notes = (*turn["memory"], None, None)[:4]
            world["embedder"].set(summary, at_cosine(cos, 0, 20 + len(ids)))
            world["memory"].add_memory(world["sid"], node.node_id, summary, 0.8, witnesses=witnesses,
                                       perspective_notes=notes)
        ids.append(node.node_id)
        parent = node.node_id
    return ids


def _builder(world: dict, **settings) -> PromptBuilder:
    return PromptBuilder(world["db"], WordCounter(), Settings(_env_file=None, **settings), world["memory"])


async def test_bloc4_nodes_never_reinjected_in_bloc3(lineage_world: dict) -> None:
    """Gate 2 : les nœuds présents dans l'historique récent (Bloc 4) n'apparaissent jamais au Bloc 3."""
    query = "Je cherche le poison."
    lineage_world["embedder"].set(query, axis(0))
    ids = _chain(lineage_world, [
        {"input": f"Action {i}", "output": f"Réponse {i}", "memory": (f"Indice {i} sur le poison caché.", 0.9)}
        for i in range(5)
    ])
    prefix = await _builder(lineage_world, history_max_turns=2).build_prefix(ids[-1], query)
    trace = prefix.rag_trace
    bloc4_ids = set(ids[-2:])
    assert set(trace["injected_node_ids"]).isdisjoint(bloc4_ids)
    assert trace["injected_node_ids"] == [ids[0], ids[1], ids[2]] or len(trace["injected_node_ids"]) == 3
    assert trace["evicted_bloc4_count"] == 2
    bloc3, bloc4 = prefix.blocks[2].text, prefix.blocks[3].text
    for i in (3, 4):
        assert f"Indice {i} " not in bloc3 and f"Réponse {i}" in bloc4
    assert bloc3.count("- [Souvenir (Hop 0)] ") == 3  # plafond top_k = 3 (RAG_TOP_K par défaut)


async def test_budget_evicted_turns_become_recallable(lineage_world: dict) -> None:
    """Un tour évincé du Bloc 4 par le budget de contexte n'est plus « récent » : il redevient rappelable."""
    query = "Je cherche le poison."
    lineage_world["embedder"].set(query, axis(0))
    long = " ".join(["mot"] * 150)
    ids = _chain(lineage_world, [
        {"input": "Action 0", "output": long, "memory": ("Indice zéro sur le poison caché.", 0.9)},
        {"input": "Action 1", "output": "Réponse brève.", "memory": ("Indice un sur le poison caché.", 0.9)},
    ])
    builder = _builder(lineage_world, history_max_turns=5, context_tokens_per_slot=230,
                       generation_reserve_tokens=10, tail_reserve_tokens=10)
    prefix = await builder.build_prefix(ids[-1], query)
    assert prefix.evicted_turns == 1 and prefix.history_turns == 1
    assert prefix.rag_trace["injected_node_ids"] == [ids[0]]  # évincé par le budget : rappelé en Bloc 3
    assert "Indice un" not in prefix.blocks[2].text            # toujours visible en Bloc 4 : jamais réinjecté


async def test_cooldown_reads_traces_of_the_two_last_lineage_nodes(lineage_world: dict) -> None:
    """Gate 2 : un souvenir injecté au tour T-1 est pénalisé au tour T et cède sa place."""
    query = "Je cherche le poison."
    lineage_world["embedder"].set(query, axis(0))
    lineage_world["embedder"].set("Je cherche la fiole.", axis(0))
    ids = _chain(lineage_world, [
        {"input": "a", "output": "x", "memory": ("Mara cache la [[fiole]] de poison.", 0.80)},
        {"input": "b", "output": "y", "memory": ("Julien soupçonne un poison dans la réserve.", 0.75)},
        {"input": "c", "output": "z"}, {"input": "d", "output": "w"},
    ])
    builder = _builder(lineage_world, history_max_turns=2, rag_top_k=1)
    fresh = await builder.build_prefix(ids[-1], query)
    assert fresh.rag_trace["injected_node_ids"] == [ids[0]]

    # Le nœud suivant a été généré avec cette trace : au tour d'après, ids[0] est en période réfractaire.
    (next_id,) = _chain_from(lineage_world, ids[-1], [{"input": "e", "output": "v", "rag_trace": fresh.rag_trace}])
    cooled = await builder.build_prefix(next_id, query)
    assert cooled.rag_trace["cooldown_penalized_ids"] == [ids[0]]
    assert cooled.rag_trace["injected_node_ids"] == [ids[1]]
    # Explicite : nommer [[fiole]] lève la pénalité.
    explicit = await builder.build_prefix(next_id, "Je cherche la fiole.")
    assert explicit.rag_trace["injected_node_ids"] == [ids[0]]


def _chain_from(world: dict, parent: str, turns: list[dict]) -> list[str]:
    db = world["db"]
    state = db.get_node_state(parent)
    ids = []
    for turn in turns:
        node, _ = db.create_node_with_state(
            NodeCreate(session_id=world["sid"], parent_id=parent, node_type=NodeType.TURN,
                       user_raw_input=turn["input"], assistant_output=turn["output"],
                       rag_trace=turn.get("rag_trace", {})),
            state.world_state, state.npc_agendas, {})
        ids.append(node.node_id)
        parent = node.node_id
    return ids


async def test_bloc3_shows_projections_of_present_characters_only(lineage_world: dict) -> None:
    query = "Je parle de la fiole."
    lineage_world["embedder"].set(query, axis(0))
    ids = _chain(lineage_world, [
        {"input": "a", "output": "x", "events": [{"event": "stage_cue", "data": {"char": "Julien", "action": "enter"}}],
         "memory": ("[[Mara]] cache la [[fiole]] devant [[Julien]].", 0.85, ["Julien", "Mara"],
                    {"Julien": "Il croit que Mara le protège.", "Mara": "Elle prépare sa vengeance."})},
        {"input": "b", "output": "y"}, {"input": "c", "output": "z"},
    ])
    prefix = await _builder(lineage_world, history_max_turns=2).build_prefix(ids[-1], query)
    bloc3 = prefix.blocks[2].text
    assert "- [Souvenir (Hop 0)] Mara cache la fiole devant Julien." in bloc3
    assert "  └─ [Projection de Julien] : Il croit que Mara le protège." in bloc3
    assert "Mara :" not in bloc3 and "vengeance" not in bloc3  # Mara absente de la scène : opacité


async def test_bloc3_stays_clean_when_nothing_passes_the_guard(lineage_world: dict) -> None:
    query = "Quelle heure est-il ?"
    lineage_world["embedder"].set(query, axis(0))
    ids = _chain(lineage_world, [{"input": "a", "output": "x", "memory": ("Une pluie fine tombe.", 0.5)},
                                 {"input": "b", "output": "y"}, {"input": "c", "output": "z"}])
    prefix = await _builder(lineage_world, history_max_turns=2).build_prefix(ids[-1], query)
    assert "Souvenirs pertinents (lignée active) :\n(aucun)" in prefix.blocks[2].text
    assert prefix.rag_trace["injected_node_ids"] == [] and prefix.rag_trace["rejected_count"] == 1


def test_default_top_k_is_three() -> None:
    assert Settings(_env_file=None).rag_top_k == 3


# --------------------------------------------------------------------------- SQLite : rag_trace_json
def test_rag_trace_column_migration_is_idempotent_and_immutable(tmp_path: Path) -> None:
    path = tmp_path / "old.sqlite"
    db = Database(path).initialize()
    assert SCHEMA_VERSION == 4
    with sqlite3.connect(path) as conn:  # simulation d'une base v3 : colonne et trigger d'avant M8
        conn.execute("DROP TRIGGER trg_nodes_immutable")
        conn.execute("ALTER TABLE nodes DROP COLUMN rag_trace_json")
        conn.execute("PRAGMA user_version = 3")
    Database(path).initialize()
    Database(path).initialize()  # idempotent
    with sqlite3.connect(path) as conn:
        columns = {row[1]: row for row in conn.execute("PRAGMA table_info(nodes)")}
        assert columns["rag_trace_json"][3] == 1 and columns["rag_trace_json"][4] == "'{}'"
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 4
    boot = db.create_session(SessionCreate(title="t", entities=[]), {})
    node = db.create_node(NodeCreate(session_id=boot.session.id, parent_id=boot.root_node.node_id,
                                     user_raw_input="x", assistant_output="y", rag_trace={"injected_node_ids": []}))
    assert db.get_node(node.node_id).rag_trace == {"injected_node_ids": []}
    with sqlite3.connect(path) as conn, pytest.raises(sqlite3.IntegrityError, match="IMMUTABLE_NODE"):
        conn.execute("UPDATE nodes SET rag_trace_json = '{\"x\": 1}' WHERE node_id = ?", (node.node_id,))


def test_rag_trace_is_persisted_on_every_generated_node(config_env: Path, tmp_path: Path) -> None:
    """Gate 2 : `nodes.rag_trace_json` est écrit à chaque tour (pipeline réel, embedder CPU contrôlé)."""
    fake = CogLlama()
    memory = store(tmp_path)
    client, boot = start_app(config_env, fake, memory, extra_env="HISTORY_MAX_TURNS=1\n")
    try:
        parent = boot["root_node"]["node_id"]
        nodes = []
        # Résumés distincts : aucun n'est redondant (pas de fusion par le défragmenteur COG-03).
        summaries = ["[[Julien]] parle du poison caché sous le comptoir.",
                     "[[Julien]] évoque sa sœur disparue au marché.",
                     "[[Julien]] allume une lanterne."]
        for i, text in enumerate(["J'entre chez Julien.", "Je parle du marché à Julien.",
                                  "Où est le poison caché sous le comptoir ?"]):
            fake.turns.append([stage("Julien"), dialogue("Julien", "Bonsoir."), narration(f"Tour {i}.")])
            fake.updates.append({"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": False,
                                 "new_scene_cue": None, "episodic_summary": summaries[i],
                                 "importance": 0.7, "witnesses": ["Julien"], "perspective_notes": {}})
            node = play(client, parent, text)
            drain_sidecar(client)
            nodes.append(node["node_id"])
            parent = node["node_id"]
        with sqlite3.connect(tmp_path / "orchestrator.sqlite") as conn:
            stored = dict(conn.execute("SELECT node_id, rag_trace_json FROM nodes").fetchall())
        for node_id in nodes:
            trace = json.loads(stored[node_id])
            assert {"injected_node_ids", "hop0_ids", "hop1_ids", "evicted_bloc4_count", "cooldown_penalized_ids",
                    "defragmented_skipped_count"} <= set(trace)
            assert client.get(f"/nodes/{node_id}").json()["node"]["rag_trace"] == trace
        # 3e tour : le 1er tour (hors Bloc 4) est rappelé ; le 2e, encore visible en Bloc 4, ne l'est pas.
        third = json.loads(stored[nodes[2]])
        assert third["injected_node_ids"] == [nodes[0]] and nodes[1] not in third["injected_node_ids"]
        assert "[Souvenir (Hop 0)] Julien parle du poison caché sous le comptoir." in fake.narrator_prompts[2]
    finally:
        client.__exit__(None, None, None)
