"""CLN-01 — Résolution UUID → nom (SSE, SQLite, TTS), hygiène des témoins et recoupement de lieu."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.config import Settings
from backend.database import Database
from backend.memory.witnesses import PLAYER_ALIASES, active_witnesses, normalize_witnesses, resolve_speaker_name
from backend.models.dag import Entity, NodeCreate, NodeType, SessionCreate
from backend.multimodal.tts_engine import VoiceMapper
from backend.orchestrator.prompt_builder import PromptBuilder

from .cog_support import CogLlama, dialogue, narration, stage, start_app
from .conftest import drain_sidecar
from .test_prompt_builder import WordCounter

JULIEN = "12df1477-dadb-4984-84f3-f01b3dad36d4"
MARA = "444031aa-17ac-4958-a75f-6b4148d10a89"


def test_resolve_speaker_name_exact_id_prefix_and_passthrough() -> None:
    entities = {JULIEN: {"name": "Julien"}, MARA: "Mara"}  # dict d'entité ou nom direct
    assert resolve_speaker_name(JULIEN, entities) == "Julien"
    assert resolve_speaker_name(JULIEN.upper(), entities) == "Julien"  # insensible à la casse
    assert resolve_speaker_name("444031aa-17ac", entities) == "Mara"  # préfixe non ambigu (≥ 8 caractères)
    assert resolve_speaker_name("444031", entities) == "444031"  # préfixe trop court : inchangé
    assert resolve_speaker_name("Garde", entities) == "Garde"
    assert resolve_speaker_name("Julien", entities) == "Julien"
    ambiguous = {"aaaaaaaa-1": "A", "aaaaaaaa-2": "B"}
    assert resolve_speaker_name("aaaaaaaa", ambiguous) == "aaaaaaaa"


def test_player_aliases_never_count_as_witnesses() -> None:
    assert {"joueur", "le joueur", "player", "narrateur", "moi"} <= PLAYER_ALIASES
    assert normalize_witnesses(["Joueur", "Julien", "PLAYER", "Moi", "le joueur", "Narrateur", "Mara"]) == ["julien", "mara"]
    lineage = [{"xray_metadata": {"events": []}},
               {"xray_metadata": {"events": [{"event": "stage_cue", "data": {"char": "Joueur", "action": "enter"}},
                                             {"event": "text_chunk", "data": {"kind": "dialogue", "char": "Julien"}}]}}]
    assert active_witnesses(lineage) == ["julien"]


def test_leading_articles_do_not_split_one_character_into_two_witnesses() -> None:
    """Défaut révélé par l'essai réel M9 : « L'aubergiste » (Stage) et « aubergiste » (LLM) étaient deux témoins."""
    assert normalize_witnesses(["L'aubergiste", "aubergiste", "Le Joueur", "La Mère Grise", "l’aubergiste"]) == [
        "aubergiste", "mere grise"]
    assert normalize_witnesses(["Le"]) == ["le"]  # un nom réduit à l'article reste tel quel
    lineage = [{"xray_metadata": {"events": []}},
               {"xray_metadata": {"events": [{"event": "stage_cue", "data": {"char": "Julien", "action": "enter"}},
                                             {"event": "stage_cue", "data": {"char": "Mara", "action": "enter"}},
                                             {"event": "stage_cue", "data": {"char": "Garde", "action": "enter"}}]}}]
    locations = {"julien": "Boutique", "mara": "Ruelle des Tanneurs"}  # le garde n'a pas de lieu connu
    assert active_witnesses(lineage, locations=locations, current_location="Boutique de Julien, nuit") == [
        "garde", "julien"]
    assert active_witnesses(lineage, locations=locations) == ["garde", "julien", "mara"]  # décor inconnu


def test_voice_mapper_resolves_uuid_and_prefix_speakers() -> None:
    entities = [Entity(id=JULIEN, session_id="s", name="Julien", invariants={}, initial_state={}, initial_agendas={}),
                Entity(id=MARA, session_id="s", name="Mara", invariants={}, initial_state={}, initial_agendas={})]
    mapper = VoiceMapper(entities, "ff_siwis")
    julien = mapper.for_segment({"kind": "dialogue", "char": "Julien"})
    assert julien.source != "narrator"
    assert mapper.for_segment({"kind": "dialogue", "char": JULIEN}) == julien
    assert mapper.for_segment({"kind": "dialogue", "char": JULIEN[:13]}) == julien


def test_pipeline_resolves_uuid_speakers_in_sse_sqlite_and_feed(config_env: Path, tmp_path: Path) -> None:
    """Gate 1 : `char = <uuid de Julien>` devient « Julien » dans le flux SSE, en base SQLite et dans le texte."""
    fake = CogLlama()
    client, boot = start_app(config_env, fake)
    try:
        julien = next(e["id"] for e in boot["entities"] if e["name"] == "Julien")
        fake.turns.append([stage(julien), dialogue(julien, "Vous revoilà."), narration("La pluie tombe.")])
        response = client.post("/turns/execute", json={"parent_node_id": boot["root_node"]["node_id"],
                                                       "user_input": "J'entre."})
        payloads = []
        for frame in response.text.strip().split("\n\n"):
            fields = dict(line.split(": ", 1) for line in frame.splitlines() if ": " in line)
            payloads.append((fields["event"], json.loads(fields["data"])))
        chars = {data.get("char") for name, data in payloads if name in ("text_chunk", "stage_cue") and data.get("char")}
        assert chars == {"Julien"} and julien not in response.text
        node = next(d for n, d in payloads if n == "turn_committed")["node"]
        drain_sidecar(client)
        stored = client.get(f"/nodes/{node['node_id']}").json()["node"]
        assert "Julien : « Vous revoilà. »" in stored["assistant_output"] and julien not in stored["assistant_output"]
        assert {e["data"].get("char") for e in stored["xray_metadata"]["events"] if e["data"].get("char")} == {"Julien"}
    finally:
        client.__exit__(None, None, None)


@pytest.fixture
def located_world(tmp_path: Path) -> dict:
    db = Database(tmp_path / "dag.sqlite").initialize()
    boot = db.create_session(SessionCreate(title="Lieux", entities=[
        {"name": "Julien", "initial_state": {"location": "Boutique"}},
        {"name": "Mara", "initial_state": {"location": "Ruelle des Tanneurs"}}]), {})
    return {"db": db, "boot": boot}


async def test_prompt_builder_excludes_npc_located_elsewhere(located_world: dict) -> None:
    db, boot = located_world["db"], located_world["boot"]
    state = boot.root_state
    node, _ = db.create_node_with_state(
        NodeCreate(session_id=boot.session.id, parent_id=boot.root_node.node_id, node_type=NodeType.TURN,
                   user_raw_input="a", assistant_output="b",
                   xray_metadata={"events": [{"event": "stage_cue", "data": {"char": "Julien", "action": "enter"}},
                                             {"event": "stage_cue", "data": {"char": "Mara", "action": "enter"}}]}),
        state.world_state, state.npc_agendas, {"scene": {"cue": "Boutique de Julien, nuit", "node_id": "x"}})

    class Recorder:
        def __init__(self) -> None:
            self.active = None

        def recall(self, session_id, ancestor_ids, query, top_k, *, active_witnesses, **_):
            from backend.memory.memory_store import RecallResult, empty_trace
            self.active = active_witnesses
            return RecallResult([], empty_trace(active_witnesses))

    memory = Recorder()
    await PromptBuilder(db, WordCounter(), Settings(_env_file=None), memory).build_prefix(node.node_id, "x")
    assert memory.active == ["julien"]  # Mara est censée être dans la ruelle : pas témoin de la boutique
