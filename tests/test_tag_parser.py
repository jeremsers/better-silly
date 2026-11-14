"""LineBufferedJsonlParser (introduit en ORCH-02, étendu en MM-01)."""

from __future__ import annotations

from backend.multimodal.tag_parser import LineBufferedJsonlParser, ParsedEvent, render_plain_text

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
