"""LineBufferedJsonlParser (introduit en ORCH-02, étendu en MM-01)."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from backend.multimodal.tag_parser import EVENT_TYPES, LineBufferedJsonlParser, ParsedEvent, render_plain_text

STREAM = (
    "```json\n"
    '{"type": "stage", "char": "Valer", "emotion": "hostile", "pos": "right"}\n'
    '{"type": "dialogue", "char": "Valer", "emotion": "hostile", "text": "Halte !"}\n'
    "Une prose libre hors JSON.\n"
    '{"type": "narration", "text": "La pluie \\"tombe\\"."}, {"type": "sfx", "cue": "rain", "vol": "0.4"}\n'
    '{"type": "mystery"}\n'
    "```"
)


def parse(chunks: list[str]) -> tuple[list[ParsedEvent], LineBufferedJsonlParser]:
    parser = LineBufferedJsonlParser()
    events = [e for chunk in chunks for e in parser.feed(chunk)] + parser.flush()
    return events, parser


def test_parser_output_is_independent_of_chunking() -> None:
    whole, _ = parse([STREAM])
    per_char, _ = parse(list(STREAM))
    assert whole == per_char
    assert [e.event for e in whole] == ["stage_cue", "text_chunk", "text_chunk", "text_chunk", "sfx_cue"]
    assert whole[3].data == {"kind": "narration", "text": 'La pluie "tombe".'}
    assert whole[4].data == {"cue": "rain", "vol": 0.4}


def test_parser_emits_nothing_before_line_completion() -> None:
    parser = LineBufferedJsonlParser()
    assert parser.feed('{"type": "narration", "text": "Pas encore') == []
    assert parser.feed(' fini."}') == []
    assert parser.feed("\n") == [ParsedEvent("text_chunk", {"kind": "narration", "text": "Pas encore fini."})]


def test_parser_salvages_or_drops_malformed_lines() -> None:
    events, parser = parse(['{"type": "dialogue", "char": "Julien", "text": "Je ne\n', '{"broken": \n'])
    assert events == [ParsedEvent("text_chunk", {"kind": "narration", "text": "Je ne"})]
    assert len(parser.malformed) == 2  # tracés pour X-Ray, jamais émis bruts


def test_unknown_objects_without_text_are_dropped() -> None:
    events, parser = parse(['{"type": "mystery"}\n', '{"type": "sfx"}\n'])
    assert events == [] and len(parser.malformed) == 2


def test_render_plain_text() -> None:
    events, _ = parse([STREAM])
    assert render_plain_text(events) == 'Valer : « Halte ! »\nUne prose libre hors JSON.\nLa pluie "tombe".'


# --------------------------------------------------------------------------- #
# MM-01 — cas de référence partagés avec frontend/src/utils/tagParser.ts
# --------------------------------------------------------------------------- #
CASES = {c["name"]: c for c in json.loads(
    (Path(__file__).parent / "fixtures" / "jsonl_cases.json").read_text(encoding="utf-8"))["cases"]}


def chunkings(stream: str) -> dict[str, list[str]]:
    """Découpages d'un même flux : caractère par caractère, blocs fixes, « tokens » aléatoires, d'un bloc."""
    rng = random.Random(1234)
    tokens, i = [], 0
    while i < len(stream):
        size = rng.randint(1, 9)
        tokens.append(stream[i:i + size])
        i += size
    return {"char": list(stream), "block7": [stream[i:i + 7] for i in range(0, len(stream), 7)],
            "block64": [stream[i:i + 64] for i in range(0, len(stream), 64)], "tokens": tokens, "whole": [stream]}


def replay(case: dict) -> None:
    for label, chunks in chunkings(case["stream"]).items():
        events, parser = parse(chunks)
        assert [{"event": e.event, "data": e.data} for e in events] == case["events"], (case["name"], label)
        assert len(parser.malformed) == case["malformed"], (case["name"], label)
        assert parser.redundant_stage == case["redundant_stage"], (case["name"], label)
        assert {e.event for e in events} <= set(EVENT_TYPES)


def test_jsonl_gbnf_stream_parser() -> None:
    case = CASES["gbnf_conforming_stream"]
    replay(case)
    # Un flux conforme à narrative_jsonl.gbnf : chaque ligne est un objet JSON complet, rien n'est perdu ni brut.
    lines = case["stream"].strip("\n").split("\n")
    assert [json.loads(line)["type"] for line in lines] == ["stage", "narration", "dialogue", "sfx"]
    events, _ = parse([case["stream"]])
    assert all('{"' not in json.dumps(e.data.get("text", ""))[1:-1] for e in events)
    # Aucun événement avant la fin de la première ligne (bufferisation stricte).
    parser = LineBufferedJsonlParser()
    first_line = case["stream"].split("\n")[0]
    assert parser.feed(first_line) == [] and len(parser.feed("\n")) == 1


def test_jsonl_stage_and_dialogue_dispatch() -> None:
    case = CASES["stage_and_dialogue_dispatch"]
    replay(case)
    events, _ = parse([case["stream"]])
    stages = [e.data for e in events if e.event == "stage_cue"]
    assert [s["action"] for s in stages] == ["enter", "update", "exit"]  # transitions MM-03
    dialogues = [e.data for e in events if e.event == "text_chunk"]
    assert [(d["char"], d.get("emotion")) for d in dialogues] == [("Valer", "hostile"), ("Julien", None)]
    assert render_plain_text(events) == "Valer : « Halte. »\nJulien : « Capitaine ? »"


def test_jsonl_parser_ignores_markdown_code_fences() -> None:
    case = CASES["markdown_code_fences"]
    replay(case)
    events, _ = parse([case["stream"]])
    assert all("```" not in e.data["text"] for e in events)
    assert all("json" not in e.data["text"].lower() for e in events)


@pytest.mark.parametrize("name", ["crlf_multi_object_and_prose", "truncated_and_malformed", "redundant_stage_cues"])
def test_jsonl_parser_reference_edge_cases(name: str) -> None:
    replay(CASES[name])
