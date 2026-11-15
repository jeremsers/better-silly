// MM-01 (frontend) — parité de tagParser.ts avec le parseur Python sur les cas de référence partagés.
import { describe, expect, it } from "vitest";
import fixtures from "../../../tests/fixtures/jsonl_cases.json";
import { LineBufferedJsonlParser, parseJsonl } from "../utils/tagParser";

interface Case {
  name: string;
  stream: string;
  events: { event: string; data: Record<string, unknown> }[];
  malformed: number;
  redundant_stage: number;
}

const CASES = fixtures.cases as Case[];

/** Générateur pseudo-aléatoire déterministe (découpage « tokens » reproductible). */
function* sizes(seed: number): Generator<number> {
  let state = seed;
  for (;;) {
    state = (state * 1103515245 + 12345) % 2 ** 31;
    yield 1 + (state % 9);
  }
}

function chunkings(stream: string): Record<string, string[]> {
  const tokens: string[] = [];
  const gen = sizes(1234);
  for (let i = 0; i < stream.length; ) {
    const n = gen.next().value as number;
    tokens.push(stream.slice(i, i + n));
    i += n;
  }
  const blocks = (n: number) => Array.from({ length: Math.ceil(stream.length / n) }, (_, i) => stream.slice(i * n, i * n + n));
  return { char: [...stream], block7: blocks(7), block64: blocks(64), tokens, whole: [stream] };
}

describe("tagParser.ts — cas de référence partagés avec le backend", () => {
  for (const c of CASES) {
    it(`test_tag_parser_reference_case_${c.name}`, () => {
      for (const [label, chunks] of Object.entries(chunkings(c.stream))) {
        const parser = new LineBufferedJsonlParser();
        const events = [...chunks.flatMap((chunk) => parser.feed(chunk)), ...parser.flush()];
        expect(events, `${c.name} / ${label}`).toEqual(c.events);
        expect(parser.malformed, `${c.name} / ${label}`).toHaveLength(c.malformed);
        expect(parser.redundantStage, `${c.name} / ${label}`).toBe(c.redundant_stage);
      }
    });
  }

  it("test_tag_parser_never_leaks_raw_json_or_fences", () => {
    for (const c of CASES) {
      for (const e of parseJsonl(c.stream).events) {
        const text = String(e.data.text ?? "");
        expect(text).not.toContain("```");
        expect(text).not.toContain('{"');
        expect(["stage_cue", "text_chunk", "sfx_cue"]).toContain(e.event);
      }
    }
  });

  it("test_tag_parser_buffers_until_line_completion", () => {
    const parser = new LineBufferedJsonlParser();
    expect(parser.feed('{"type": "narration", "text": "Pas encore')).toEqual([]);
    expect(parser.feed(' fini."}')).toEqual([]);
    expect(parser.feed("\n")).toEqual([{ event: "text_chunk", data: { kind: "narration", text: "Pas encore fini." } }]);
  });
});
