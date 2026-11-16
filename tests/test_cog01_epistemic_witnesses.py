"""COG-01 — Cloisonnement épistémique (`witnesses`) & projections colorées émergentes (Contrat 3 & LanceDB)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import lancedb
import pyarrow as pa
import pytest

from backend.memory import memory_store as ms
from backend.memory.graph_rag import extract_wikilinks
from backend.memory.witnesses import active_witnesses, normalize_name, turn_witnesses
from backend.models.contracts import WorldUpdate
from backend.models.dag import EntityCreate
from backend.orchestrator.prompt_builder import ROLE_INSTRUCTIONS, Role

from .cog_support import CogLlama, ControlledEmbedder, dialogue, narration, play, stage, start_app, store
from .conftest import REPO_ROOT, drain_sidecar

# Schéma LanceDB tel qu'écrit par la v1.2.0-bgm (avant M8).
LEGACY_SCHEMA = pa.schema([
    pa.field("memory_id", pa.string(), nullable=False),
    pa.field("session_id", pa.string(), nullable=False),
    pa.field("node_id", pa.string(), nullable=False),
    pa.field("vector", pa.list_(pa.float32(), ms.EMBEDDING_DIM), nullable=False),
    pa.field("summary_text", pa.string(), nullable=False),
    pa.field("importance_score", pa.float32(), nullable=False),
    pa.field("timestamp", pa.int64(), nullable=False),
])


# --------------------------------------------------------------------------- Contrat 3 & création d'entité
def test_contract3_new_fields_are_optional_and_backward_compatible() -> None:
    legacy = WorldUpdate.model_validate({"state_merge_patch": {}, "episodic_summary": "x", "importance": 0.4})
    assert (legacy.witnesses, legacy.perspective_notes) == ([], {})
    full = WorldUpdate.model_validate({
        "state_merge_patch": {}, "importance": 0.8, "witnesses": [" Julien ", "", "Mara"],
        "perspective_notes": {"Julien": " Il croit avoir été trahi. ", " ": "vide"},
    })
    assert full.witnesses == ["Julien", "Mara"]
    assert full.perspective_notes == {"Julien": "Il croit avoir été trahi."}


def test_entity_creation_contract_is_unchanged() -> None:
    """Zéro friction : aucun champ obligatoire ajouté à la création d'entité (Contrat 4 / MOD-A1)."""
    required = {name for name, field in EntityCreate.model_fields.items() if field.is_required()}
    assert required == {"name"}
    assert set(EntityCreate.model_fields) == {"name", "invariants", "initial_state", "initial_agendas",
                                              "sprite_manifest"}


def test_world_updater_grammar_and_instructions_declare_witnesses_and_projections() -> None:
    grammar = (REPO_ROOT / "grammars" / "json_merge_patch.gbnf").read_text(encoding="utf-8")
    rules = dict(re.findall(r"^([\w-]+)\s+::=\s+(.+)$", grammar, re.M))
    root = grammar[grammar.index("root  "):grammar.index("patch-object  ::=")]
    assert '\\"witnesses\\"' in root and '\\"perspective_notes\\"' in root
    assert root.index("importance") < root.index("witnesses") < root.index("perspective_notes")
    assert rules["witnesses"].startswith('"["') and rules["perspective"].startswith("name")
    for rule in ("patch-object", "patch-member", "patch-value"):  # invariant RFC 7396 inchangé
        assert '"["' not in rules[rule]

    instructions = ROLE_INSTRUCTIONS[Role.WORLD_UPDATER]
    for expected in ('"witnesses"', '"perspective_notes"', "[[", "0.65"):
        assert expected in instructions, expected


# --------------------------------------------------------------------------- présence sur scène & normalisation
def test_normalize_name_folds_case_accents_and_spaces() -> None:
    assert normalize_name("  Élodie   de  Montfort ") == "elodie de montfort"
    assert normalize_name("JULIEN") == normalize_name("julien") == "julien"


def _node(events: list[dict]) -> dict:
    return {"xray_metadata": {"events": events}}


def _cue(char: str, action: str) -> dict:
    return {"event": "stage_cue", "data": {"char": char, "action": action}}


def _speech(char: str) -> dict:
    return {"event": "text_chunk", "data": {"kind": "dialogue", "char": char, "text": "…"}}


def test_stage_presence_is_rebuilt_from_stage_cues_and_speakers() -> None:
    lineage = [
        _node([]),                                              # racine
        _node([_cue("Julien", "enter")]),                        # T1 : Julien entre
        _node([_cue("Mara", "enter"), _speech("Mara")]),         # T2 : Mara entre et parle
        _node([_cue("Julien", "exit"), _speech("Garde")]),       # T3 : Julien sort, un garde parle
    ]
    # Témoins du tour 3 : présents pendant le tour, y compris celui qui sort.
    assert turn_witnesses(lineage) == ["garde", "julien", "mara"]
    # Témoins actifs après le tour 3 (requête du tour suivant) : la sortie est effective.
    assert active_witnesses(lineage) == ["garde", "mara"]
    assert active_witnesses(lineage[:2]) == ["julien"]


def test_stage_cues_naming_entities_by_id_resolve_to_names() -> None:
    """Défaut révélé par l'essai réel M8 : gemma-4 émet parfois `char` = identifiant d'entité (lu au Bloc 1)."""
    names = {"12df1477-dadb-4984-84f3-f01b3dad36d4": "Julien", "444031aa-17ac-4958-a75f-6b4148d10a89": "Mara"}
    lineage = [
        _node([]),
        _node([_cue("444031aa-17ac-4958-a75f-6b4148d10a89", "update"),
               _speech("444031aa-17ac-4958-a75f-6b4148d10a89")]),
        _node([_cue("444031aa-17ac-4958-a75f-6b4148d10a89", "exit"), _cue("12df1477-dadb-4984-84f3-f01b3dad36d4", "update"),
               _speech("Julien")]),  # même personnage, tantôt par id, tantôt par nom
    ]
    assert turn_witnesses(lineage[:2], names) == ["mara"]
    assert turn_witnesses(lineage, names) == ["julien", "mara"]
    assert active_witnesses(lineage, names) == ["julien"]


# --------------------------------------------------------------------------- LanceDB : migration & filtrage dur
def test_lancedb_schema_migrates_transparently_and_legacy_memories_are_public(tmp_path: Path) -> None:
    embedder = ControlledEmbedder()
    table = lancedb.connect(str(tmp_path / "lancedb")).create_table(ms.TABLE_NAME, schema=LEGACY_SCHEMA)
    table.add([{"memory_id": "legacy", "session_id": "s", "node_id": "n1",
                "vector": embedder.embed(["clé rouillée des égouts"])[0].tolist(),
                "summary_text": "Le joueur trouve la clé rouillée des égouts.", "importance_score": 0.5,
                "timestamp": 1}])

    memory = ms.MemoryStore(tmp_path / "lancedb", embedder)
    names = memory.table.schema.names
    for column in ("witnesses_json", "perspective_json", "wikilinks_json", "superseded_by_json"):
        assert column in names
    hits = memory.search_memories("s", ["n1"], "clé rouillée", active_witnesses=["Julien"])
    assert [h.memory_id for h in hits] == ["legacy"]
    assert (hits[0].witnesses, hits[0].wikilinks, hits[0].superseded_by) == (("*",), (), ())

    # Réouverture : migration idempotente ; nouvelle écriture au schéma complet.
    again = ms.MemoryStore(tmp_path / "lancedb", embedder)
    again.add_memory("s", "n2", "Mara cache [[la clé]].", 0.4, witnesses=["Mara"])
    assert again.table.count_rows() == 2


def test_upgrade_rows_completes_legacy_campaign_memories() -> None:
    legacy = LEGACY_SCHEMA.empty_table()
    upgraded = ms.upgrade_rows(legacy)
    assert upgraded.schema.names == ms.SCHEMA.names


def test_add_memory_normalizes_witnesses_and_extracts_wikilinks(tmp_path: Path) -> None:
    memory = store(tmp_path)
    memory.add_memory("s", "n1", "[[Julien]] cède [[la clé rouillée|la clé]] au joueur.", 0.8,
                      witnesses=["Julien", "JULIEN", "Élodie"],
                      perspective_notes={"Julien": "Il pense acheter la paix avec [[Mara]]."})
    row = memory.table.search().limit(1).to_list()[0]
    assert json.loads(row["witnesses_json"]) == ["elodie", "julien"]
    assert json.loads(row["perspective_json"]) == {"julien": "Il pense acheter la paix avec [[Mara]]."}
    assert json.loads(row["wikilinks_json"]) == ["Julien", "la clé rouillée", "Mara"]
    assert extract_wikilinks("[[A#Section]] puis [[A]] et [[B|alias]]") == ["A", "B"]


def test_memory_lived_by_mara_alone_is_never_returned_to_julien_alone(tmp_path: Path) -> None:
    """Gate 1 : un souvenir vécu par Mara seule (T2) n'est jamais rendu à Julien seul en scène (T8)."""
    memory = store(tmp_path)
    lineage = [f"n{i}" for i in range(9)]
    secret = "Mara cache le poison dans la réserve de la boutique."
    memory.add_memory("s", "n2", secret, 0.9, witnesses=["Mara"])
    memory.add_memory("s", "n4", "Julien range la réserve de la boutique.", 0.5, witnesses=["Julien"])
    memory.add_memory("s", "n5", "La cloche de la boutique sonne pour tout le quartier.", 0.3)  # public

    # Requête textuellement identique au secret : la similarité ne suffit pas à franchir le cloisonnement.
    hits = memory.search_memories("s", lineage, secret, top_k=10, active_witnesses=["julien"])
    assert {h.node_id for h in hits} == {"n4", "n5"}
    assert all(h.node_id != "n2" for h in hits)
    # Mara présente : elle se souvient de son secret.
    assert "n2" in {h.node_id for h in memory.search_memories("s", lineage, secret, active_witnesses=["Mara"])}
    # Sans information de scène (témoins actifs inconnus) : comportement CORE-04 inchangé.
    assert len(memory.search_memories("s", lineage, secret, top_k=10)) == 3


def test_perspective_note_is_returned_only_to_present_witnesses(tmp_path: Path) -> None:
    memory = store(tmp_path)
    memory.add_memory("s", "n1", "Julien cède la clé rouillée au joueur.", 0.8, witnesses=["Julien"],
                      perspective_notes={"Julien": "Il croit acheter sa tranquillité."})
    memory.add_memory("s", "n2", "Julien et Mara se disputent la clé.", 0.8, witnesses=["Julien", "Mara"],
                      perspective_notes={"Julien": "Mara l'a trahi.", "Mara": "Julien est un lâche."})

    by_node = {h.node_id: h for h in memory.search_memories("s", ["n1", "n2"], "la clé",
                                                            active_witnesses=["Julien"])}
    assert by_node["n1"].active_perspectives == {"julien": "Il croit acheter sa tranquillité."}
    # Double opacité (P34) : la projection interne de Mara reste invisible en son absence.
    assert by_node["n2"].active_perspectives == {"julien": "Mara l'a trahi."}
    both = {h.node_id: h for h in memory.search_memories("s", ["n1", "n2"], "la clé",
                                                         active_witnesses=["julien", "mara"])}
    assert both["n2"].active_perspectives == {"julien": "Mara l'a trahi.", "mara": "Julien est un lâche."}


# --------------------------------------------------------------------------- Sidecar : fusion déterministe
@pytest.mark.parametrize("importance, projections_kept", [(0.8, True), (0.5, False)])
def test_sidecar_merges_stage_presence_into_witnesses(config_env: Path, tmp_path: Path, importance: float,
                                                      projections_kept: bool) -> None:
    fake = CogLlama()
    memory = store(tmp_path)
    client, boot = start_app(config_env, fake, memory)
    try:
        julien_id = boot["entities"][0]["id"]
        fake.turns.append([stage("Mara"), dialogue("Mara", "Personne ne doit savoir."),
                           narration("Mara glisse une fiole sous le comptoir.")])
        # Le LLM omet Mara (présente sur le Stage) et désigne Julien par son identifiant.
        fake.updates.append({"state_merge_patch": {}, "agenda_deltas": [], "scene_changed": False,
                             "new_scene_cue": None, "episodic_summary": "[[Mara]] cache une [[fiole]].",
                             "importance": importance, "witnesses": [julien_id],
                             "perspective_notes": {"Mara": "Elle se croit invisible.", "Garde": "absent"}})
        node = play(client, boot["root_node"]["node_id"], "J'observe Mara en silence.")
        drain_sidecar(client)

        row = memory.table.search().where(f"node_id = '{node['node_id']}'").limit(1).to_list()[0]
        assert json.loads(row["witnesses_json"]) == ["julien", "mara"]
        expected = {"mara": "Elle se croit invisible."} if projections_kept else {}
        assert json.loads(row["perspective_json"]) == expected  # « Garde » n'est pas témoin : écarté
        assert json.loads(row["wikilinks_json"]) == ["Mara", "fiole"]
        meta = client.get(f"/nodes/{node['node_id']}").json()["state"]["sidecar_metadata"]
        assert meta["memory"]["status"] == "indexed"
        assert meta["epistemic"] == {"witnesses": ["julien", "mara"], "perspectives": expected}
    finally:
        client.__exit__(None, None, None)
