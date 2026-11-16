"""COG-03 — « Sommeil profond » de lignée (défragmentation CPU & évolution d'arbitrage) + observabilité X-Ray."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from backend.database import Database
from backend.memory.defragmenter import ARBITRAGE_TAG, LineageDefragmenter, cosine_similarity
from backend.models.dag import NodeCreate, NodeType, SessionCreate
from backend.orchestrator.campaign import build_archive, import_archive, read_archive

from .cog_support import (
    CogLlama,
    ControlledEmbedder,
    at_cosine,
    axis,
    dialogue,
    narration,
    play,
    stage,
    start_app,
    store,
)
from .conftest import drain_sidecar


def _row(memory, node_id: str) -> dict:
    return memory.table.search().where(f"node_id = '{node_id}'").limit(1).to_list()[0]


def test_cosine_similarity_is_pure_python_and_safe() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 2.0]) == pytest.approx(0.0)
    assert cosine_similarity([3.0, 4.0], [4.0, 3.0]) == pytest.approx(24 / 25)
    assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
    v1, v2 = at_cosine(0.8).tolist(), axis(0).tolist()
    assert cosine_similarity(v1, v2) == pytest.approx(0.8, abs=1e-6)


def _pair(tmp_path: Path, old: tuple, new: tuple, cos: float) -> tuple:
    """Deux souvenirs n1 (ancien) et n2 (courant) d'une même lignée, au cosinus imposé.

    old / new = (résumé, importance, témoins, projections).
    """
    embedder = ControlledEmbedder()
    memory = store(tmp_path, embedder)
    embedder.set(old[0], axis(0))
    embedder.set(new[0], at_cosine(cos, 0, 1))
    memory.add_memory("s", "n1", old[0], old[1], witnesses=old[2], perspective_notes=old[3])
    new_id = memory.add_memory("s", "n2", new[0], new[1], witnesses=new[2], perspective_notes=new[3])
    return memory, embedder, new_id


def test_case_a_redundant_memories_are_merged_without_mutating_the_past(tmp_path: Path) -> None:
    """Gate 3 : fusion (cos ≥ 0,85 + token partagé) ; en aval une seule entrée, en amont l'original intact."""
    old = ("Julien cache le poison dans la réserve, derrière les tonneaux.", 0.6, ["Julien"],
           {"Julien": "Il se croit à l'abri."})
    new = ("Julien cache encore le poison dans la [[Réserve]].", 0.7, ["Julien", "Mara"],
           {"Mara": "Elle a tout vu."})
    memory, _, new_id = _pair(tmp_path, old, new, 0.90)
    result = LineageDefragmenter(memory).consolidate_branch_memories("s", "n2", ["n0", "n1", "n2"],
                                                                     {"memory_id": new_id})
    assert result["status"] == "consolidated" and [m["node_id"] for m in result["merged"]] == ["n1"]
    assert result["merged"][0]["cosine"] == pytest.approx(0.90, abs=1e-4)

    consolidated, original = _row(memory, "n2"), _row(memory, "n1")
    assert json.loads(original["superseded_by_json"]) == ["n2"]
    assert original["summary_text"] == old[0]  # l'ancien souvenir n'est jamais réécrit (P53)
    assert consolidated["summary_text"].startswith(new[0]) and "Rappel :" in consolidated["summary_text"]
    assert "tonneaux" in consolidated["summary_text"]  # détail complémentaire conservé
    assert consolidated["importance_score"] == pytest.approx(0.75)  # max(0,6 ; 0,7) + 0,05
    assert json.loads(consolidated["witnesses_json"]) == ["julien", "mara"]
    assert json.loads(consolidated["perspective_json"]) == {"julien": "Il se croit à l'abri.", "mara": "Elle a tout vu."}
    assert "Réserve" in json.loads(consolidated["wikilinks_json"])

    downstream = memory.search_memories("s", ["n0", "n1", "n2", "n3"], "poison réserve", top_k=10)
    assert [h.node_id for h in downstream] == ["n2"]
    # Embranchement antérieur au nœud de consolidation : le souvenir d'origine redevient actif, intact.
    fork = memory.search_memories("s", ["n0", "n1", "f2"], "poison réserve", top_k=10)
    assert [(h.node_id, h.summary_text) for h in fork] == [("n1", old[0])]
    trace = memory.recall("s", ["n0", "n1", "n2", "n3"], "poison réserve", exclude_node_ids={"n3"}).trace
    assert trace["defragmented_skipped_count"] == 1


@pytest.mark.parametrize("case", ["no_shared_token", "no_shared_witness", "below_threshold"])
def test_case_a_guards(tmp_path: Path, case: str) -> None:
    old = ("Julien cache le poison dans la réserve.", 0.6, ["Julien"], None)
    new = {"no_shared_token": ("Une pluie fine tombe sur les quais.", 0.6, ["Julien"], None),
           "no_shared_witness": ("Mara cache le poison dans la réserve.", 0.6, ["Mara"], None),
           "below_threshold": ("Julien cache le poison au grenier.", 0.6, ["Julien"], None)}[case]
    cos = 0.80 if case == "below_threshold" else 0.95
    memory, _, new_id = _pair(tmp_path, old, new, cos)
    result = LineageDefragmenter(memory).consolidate_branch_memories("s", "n2", ["n1", "n2"], {"memory_id": new_id})
    assert result["status"] == "unchanged" and json.loads(_row(memory, "n1")["superseded_by_json"]) == []


@pytest.mark.parametrize("importance, expected", [(0.75, True), (0.65, False)])
def test_case_b_arbitration_evolution_is_annotated(tmp_path: Path, importance: float, expected: bool) -> None:
    """Gate 3 : bascule de posture (cos ∈ [0,72 ; 0,85[, importance ≥ 0,70) annotée et slot consolidé."""
    old = ("Julien fait confiance au joueur.", 0.7, ["Julien"], {"Julien": "Le joueur est un allié sûr."})
    new = ("Julien se méfie désormais du joueur.", importance, ["Julien"],
           {"Julien": "Le joueur l'a trahi au marché."})
    memory, _, new_id = _pair(tmp_path, old, new, 0.78)
    result = LineageDefragmenter(memory).consolidate_branch_memories("s", "n2", ["n1", "n2"], {"memory_id": new_id})
    notes = json.loads(_row(memory, "n2")["perspective_json"])
    if expected:
        assert result["status"] == "consolidated" and result["arbitrage"][0]["witnesses"] == ["julien"]
        assert notes["julien"] == (f"{ARBITRAGE_TAG} (Avant : Le joueur est un allié sûr.) -> "
                                   "Maintenant : Le joueur l'a trahi au marché.")
        assert json.loads(_row(memory, "n1")["superseded_by_json"]) == ["n2"]
        hits = memory.search_memories("s", ["n1", "n2"], "confiance", active_witnesses=["Julien"])
        assert [h.node_id for h in hits] == ["n2"] and ARBITRAGE_TAG in hits[0].active_perspectives["julien"]
    else:
        assert result["status"] == "unchanged" and notes["julien"] == "Le joueur l'a trahi au marché."


def test_arbitration_chain_does_not_nest_markers(tmp_path: Path) -> None:
    old = ("Julien hésite.", 0.8, ["Julien"],
           {"Julien": f"{ARBITRAGE_TAG} (Avant : allié) -> Maintenant : suspect"})
    new = ("Julien accuse le joueur.", 0.8, ["Julien"], {"Julien": "ennemi déclaré"})
    memory, _, new_id = _pair(tmp_path, old, new, 0.75)
    LineageDefragmenter(memory).consolidate_branch_memories("s", "n2", ["n1", "n2"], {"memory_id": new_id})
    note = json.loads(_row(memory, "n2")["perspective_json"])["julien"]
    assert note == f"{ARBITRAGE_TAG} (Avant : suspect) -> Maintenant : ennemi déclaré"


def test_memory_consolidated_in_two_branches_stays_correct_in_each(tmp_path: Path) -> None:
    embedder = ControlledEmbedder()
    memory = store(tmp_path, embedder)
    texts = {"n1": "Julien cache le poison dans la réserve.", "a2": "Julien cache le poison dans la cave.",
             "b2": "Julien cache le poison sous le comptoir."}
    embedder.set(texts["n1"], axis(0))
    embedder.set(texts["a2"], at_cosine(0.9, 0, 1))
    embedder.set(texts["b2"], at_cosine(0.9, 0, 2))
    memory.add_memory("s", "n1", texts["n1"], 0.5, witnesses=["Julien"])
    defrag = LineageDefragmenter(memory)
    for branch in ("a2", "b2"):
        memory_id = memory.add_memory("s", branch, texts[branch], 0.5, witnesses=["Julien"])
        defrag.consolidate_branch_memories("s", branch, ["n1", branch], {"memory_id": memory_id})
    assert json.loads(_row(memory, "n1")["superseded_by_json"]) == ["a2", "b2"]
    for lineage, expected in ((["n1", "a2"], ["a2"]), (["n1", "b2"], ["b2"]), (["n1"], ["n1"])):
        assert [h.node_id for h in memory.search_memories("s", lineage, "poison", top_k=10)] == expected


# --------------------------------------------------------------------------- Sidecar & API X-Ray
def test_sidecar_defragments_and_get_node_exposes_the_memory_trace(config_env: Path, tmp_path: Path) -> None:
    fake = CogLlama()
    memory = store(tmp_path)
    client, boot = start_app(config_env, fake, memory, extra_env="HISTORY_MAX_TURNS=1\n")
    try:
        parent, nodes = boot["root_node"]["node_id"], []
        summaries = ["[[Julien]] cache le poison dans la réserve.",
                     "[[Julien]] cache encore le poison dans la réserve.",
                     "[[Julien]] referme la boutique.",
                     "[[Julien]] compte la recette."]
        for i, summary in enumerate(summaries):
            fake.turns.append([stage("Julien"), dialogue("Julien", "Hmm."), narration(f"Tour {i}.")])
            fake.updates.append({"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": False,
                                 "new_scene_cue": None, "episodic_summary": summary, "importance": 0.8,
                                 "witnesses": ["Julien"], "perspective_notes": {"Julien": f"Note {i}."}})
            node = play(client, parent, "Où est le poison de la réserve ?")
            drain_sidecar(client)
            nodes.append(node["node_id"])
            parent = node["node_id"]

        second = client.get(f"/nodes/{nodes[1]}").json()
        defrag = second["state"]["sidecar_metadata"]["memory"]["defrag"]
        assert defrag["status"] == "consolidated" and [m["node_id"] for m in defrag["merged"]] == [nodes[0]]
        assert json.loads(_row(memory, nodes[0])["superseded_by_json"]) == [nodes[1]]

        fourth = client.get(f"/nodes/{nodes[3]}").json()
        view = fourth["memory"]
        assert view["rag_trace"] == fourth["node"]["rag_trace"]
        # Le 1er souvenir, consolidé au 2e nœud, est masqué ; seul le consolidé est rappelé (hors Bloc 4).
        assert view["rag_trace"]["defragmented_skipped_count"] == 1
        assert view["rag_trace"]["injected_node_ids"] == [nodes[1]]
        injected = view["rag_trace"]["memories"][0]
        assert injected["hop"] == 0 and injected["summary"].startswith("[[Julien]] cache encore le poison")
        assert injected["perspectives"] == {"julien": "Note 1."}
        assert view["epistemic"]["witnesses"] == ["julien"]
        assert second["memory"]["consolidation"]["merged"][0]["node_id"] == nodes[0]
    finally:
        client.__exit__(None, None, None)


def test_campaign_reimport_remaps_consolidation_pointers(tmp_path: Path) -> None:
    db = Database(tmp_path / "dag.sqlite").initialize()
    boot = db.create_session(SessionCreate(title="Archive", entities=[{"name": "Julien"}]), {})
    sid, parent = boot.session.id, boot.root_node.node_id
    ids = []
    for text in ("a", "b"):
        node, _ = db.create_node_with_state(
            NodeCreate(session_id=sid, parent_id=parent, node_type=NodeType.TURN, user_raw_input=text,
                       assistant_output=text), boot.root_state.world_state, boot.root_state.npc_agendas, {})
        ids.append(node.node_id)
        parent = node.node_id
    embedder = ControlledEmbedder()
    memory = store(tmp_path, embedder)
    embedder.set("Julien cache le poison.", axis(0))
    embedder.set("Julien cache encore le poison.", at_cosine(0.95, 0, 1))
    memory.add_memory(sid, ids[0], "Julien cache le poison.", 0.5, witnesses=["Julien"])
    new_id = memory.add_memory(sid, ids[1], "Julien cache encore le poison.", 0.5, witnesses=["Julien"])
    LineageDefragmenter(memory).consolidate_branch_memories(sid, ids[1], db.get_ancestor_ids(ids[1]),
                                                            {"memory_id": new_id})

    archive = read_archive(build_archive(db, memory.table, tmp_path / "assets", sid))
    result = import_archive(db, memory.table, tmp_path / "assets", archive)
    new_first, new_second = result.mapping[ids[0]], result.mapping[ids[1]]
    assert json.loads(_row(memory, new_first)["superseded_by_json"]) == [new_second]
    assert [h.node_id for h in memory.search_memories(result.session_id, db.get_ancestor_ids(new_second),
                                                      "poison", top_k=10)] == [new_second]
    assert not math.isnan(_row(memory, new_second)["importance_score"])
