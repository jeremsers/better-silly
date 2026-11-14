// Client API : lecture du flux SSE de POST /turns/execute (frames coupées arbitrairement par le réseau).
import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "../api/client";
import type { TurnEvent } from "../api/types";

const SSE =
  'id: 1\nevent: turn_started\ndata: {"node_type": "turn"}\n\n' +
  'id: 2\nevent: text_chunk\ndata: {"kind": "dialogue", "char": "Julien", "text": "La clé ? Jamais."}\n\n' +
  'id: 3\nevent: turn_committed\ndata: {"node": {"node_id": "n1"}}\n\n';

function streamOf(text: string, size: number): ReadableStream<Uint8Array> {
  const bytes = new TextEncoder().encode(text);
  let offset = 0;
  return new ReadableStream({
    pull(controller) {
      if (offset >= bytes.length) return controller.close();
      controller.enqueue(bytes.slice(offset, offset + size)); // coupe aussi au milieu des caractères UTF-8
      offset += size;
    },
  });
}

afterEach(() => vi.unstubAllGlobals());

describe("api.executeTurn", () => {
  it("test_execute_turn_reassembles_sse_frames_across_chunks", async () => {
    for (const size of [1, 5, 64, 4096]) {
      const fetchMock = vi.fn().mockResolvedValue(
        new Response(streamOf(SSE, size), { headers: { "content-type": "text/event-stream" } }),
      );
      vi.stubGlobal("fetch", fetchMock);
      const events: TurnEvent[] = [];
      await api.executeTurn({ parent_node_id: "root", user_input: "x" }, (e) => events.push(e));

      expect(events.map((e) => e.event)).toEqual(["turn_started", "text_chunk", "turn_committed"]);
      expect(events[1].data).toEqual({ kind: "dialogue", char: "Julien", text: "La clé ? Jamais." });
      const [url, init] = fetchMock.mock.calls[0];
      expect(url).toBe("/api/turns/execute");
      expect(JSON.parse(init.body)).toEqual({ parent_node_id: "root", user_input: "x" });
    }
  });

  it("test_execute_turn_surfaces_http_errors", async () => {
    const body = { detail: { code: "TURN_IN_PROGRESS" } };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify(body), { status: 409, headers: { "content-type": "application/json" } }),
    ));
    const error = await api.executeTurn({ parent_node_id: "root", user_input: "x" }, () => undefined).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 409, body });
  });

  it("test_rest_calls_hit_proxied_backend_paths", async () => {
    const fetchMock = vi.fn().mockImplementation(async () =>
      new Response(JSON.stringify({ ok: true }), { headers: { "content-type": "application/json" } }),
    );
    vi.stubGlobal("fetch", fetchMock);
    await api.stateOverride("n1", { e1: { location: "Égouts" } });
    await api.getLineage("n1");
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual(["/api/nodes/n1/state-override", "/api/nodes/n1/lineage"]);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ entities_overrides: { e1: { location: "Égouts" } } });
  });
});
