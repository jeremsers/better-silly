import type { DagNode, JsonObject, NodeDetail, Session, SessionBootstrap, TurnEvent } from "./types";

const BASE = "/api";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly body: unknown,
  ) {
    super(`HTTP ${status}`);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  const body = response.headers.get("content-type")?.includes("json") ? await response.json() : null;
  if (!response.ok) throw new ApiError(response.status, body);
  return body as T;
}

/** Découpe un flux SSE (`event:` / `data:` séparés par une ligne vide) en événements typés. */
export function parseSseFrames(buffer: string): { events: TurnEvent[]; rest: string } {
  const frames = buffer.split("\n\n");
  const rest = frames.pop() ?? "";
  const events = frames.flatMap((frame) => {
    let event = "";
    let data = "";
    for (const line of frame.split("\n")) {
      if (line.startsWith("event: ")) event = line.slice(7);
      else if (line.startsWith("data: ")) data += line.slice(6);
    }
    return event && data ? [{ event, data: JSON.parse(data) } as TurnEvent] : [];
  });
  return { events, rest };
}

export const api = {
  listSessions: () => request<Session[]>("/sessions"),
  createSession: (title: string, entities: JsonObject[] = []) =>
    request<SessionBootstrap>("/sessions", { method: "POST", body: JSON.stringify({ title, entities }) }),
  getNode: (nodeId: string) => request<NodeDetail>(`/nodes/${nodeId}`),
  getLineage: (nodeId: string) => request<DagNode[]>(`/nodes/${nodeId}/lineage`),
  getChildren: (nodeId: string) => request<DagNode[]>(`/nodes/${nodeId}/children`),
  stateOverride: (nodeId: string, entitiesOverrides: JsonObject) =>
    request<NodeDetail>(`/nodes/${nodeId}/state-override`, {
      method: "POST",
      body: JSON.stringify({ entities_overrides: entitiesOverrides }),
    }),

  /** POST /turns/execute : relaie chaque événement SSE à `onEvent` au fil du stream. */
  async executeTurn(
    payload: { parent_node_id: string; user_input: string | null },
    onEvent: (event: TurnEvent) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const response = await fetch(`${BASE}/turns/execute`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    });
    if (!response.ok || !response.body) {
      const body = response.headers.get("content-type")?.includes("json") ? await response.json() : null;
      throw new ApiError(response.status, body);
    }
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const parsed = parseSseFrames(buffer + value);
      buffer = parsed.rest;
      parsed.events.forEach(onEvent);
    }
  },
};
