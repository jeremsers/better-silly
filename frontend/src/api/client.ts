import type {
  AudioSegment,
  BgmCatalog,
  CampaignImport,
  CivilizationGenerateResponse,
  ExternalTheme,
  DagNode,
  Entity,
  EntityForgeRequest,
  EntityForgeResult,
  EntityInput,
  ForgeJob,
  ForgeRequest,
  ForgeStatus,
  JsonObject,
  MaterializeNpcResponse,
  MetaPin,
  ModuleControlPatch,
  ModulesConfig,
  MultiRollResult,
  NodeDetail,
  NodeDiff,
  RefineInputResponse,
  Session,
  SessionBootstrap,
  SessionTree,
  SituatedForgeResponse,
  StrictSfxResponse,
  Sublimation,
  TurnEvent,
  WeightedLowInputChoice,
} from "./types";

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
  getTree: (sessionId: string) => request<SessionTree>(`/sessions/${sessionId}/tree`),
  getNode: (nodeId: string) => request<NodeDetail>(`/nodes/${nodeId}`),
  /** Catalogue BGM de la session (pistes de session puis globales) — sélecteur manuel CLN-01. */
  sessionBgm: (sessionId: string) => request<BgmCatalog>(`/sessions/${sessionId}/bgm`),
  getLineage: (nodeId: string) => request<DagNode[]>(`/nodes/${nodeId}/lineage`),
  getChildren: (nodeId: string) => request<DagNode[]>(`/nodes/${nodeId}/children`),
  forkNode: (nodeId: string, branchLabel: string) =>
    request<NodeDetail>(`/nodes/${nodeId}/fork`, { method: "POST", body: JSON.stringify({ branch_label: branchLabel }) }),
  editSibling: (nodeId: string, edits: { user_input?: string; assistant_output?: string }) =>
    request<NodeDetail>(`/nodes/${nodeId}/edit-sibling`, { method: "POST", body: JSON.stringify(edits) }),
  multiRoll: (payload: { parent_node_id: string; user_input: string | null; m?: number }) =>
    request<MultiRollResult>("/turns/multi-roll", { method: "POST", body: JSON.stringify(payload) }),
  diffNodes: (nodeA: string, nodeB: string) =>
    request<NodeDiff>(`/nodes/diff?node_a=${encodeURIComponent(nodeA)}&node_b=${encodeURIComponent(nodeB)}`),
  listMetaPins: (sessionId: string) => request<MetaPin[]>(`/sessions/${sessionId}/meta-pins`),
  createMetaPin: (sourceNodeId: string, fact: string) =>
    request<MetaPin>("/meta-pins", { method: "POST", body: JSON.stringify({ source_node_id: sourceNodeId, extracted_fact: fact }) }),
  updateMetaPin: (pinId: string, patch: { is_active_in_prompt?: boolean; extracted_fact?: string }) =>
    request<MetaPin>(`/meta-pins/${pinId}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteMetaPin: (pinId: string) => request<null>(`/meta-pins/${pinId}`, { method: "DELETE" }),
  listEntities: (sessionId: string, includeDeleted = false) =>
    request<Entity[]>(`/sessions/${sessionId}/entities${includeDeleted ? "?include_deleted=true" : ""}`),
  createEntity: (sessionId: string, entity: EntityInput, introduceAtNodeId: string | null = null) =>
    request<{ entity: Entity; node: DagNode | null; state: NodeDetail["state"] }>(`/sessions/${sessionId}/entities`, {
      method: "POST",
      body: JSON.stringify({ entity, introduce_at_node_id: introduceAtNodeId }),
    }),
  updateEntity: (entityId: string, patch: Partial<EntityInput>) =>
    request<Entity>(`/entities/${entityId}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteEntity: (entityId: string) =>
    request<{ entity_id: string; deleted: "soft" | "hard" }>(`/entities/${entityId}`, { method: "DELETE" }),
  introduceEntity: (entityId: string, nodeId: string) =>
    request<NodeDetail>(`/entities/${entityId}/introduce`, { method: "POST", body: JSON.stringify({ node_id: nodeId }) }),
  exportPromptPackage: (sessionId: string, seed: string, nodeId: string | null) =>
    request<{ schema_version: string; schema: JsonObject; package_text: string }>(`/sessions/${sessionId}/handoff/export`, {
      method: "POST",
      body: JSON.stringify({ seed, node_id: nodeId }),
    }),
  /** Forgeur d'entités interne (EXT-02) : pitch -> pack validé ; `package` fourni : revalidation + injection. */
  forgeEntities: (payload: EntityForgeRequest) =>
    request<EntityForgeResult>("/entities/forge", { method: "POST", body: JSON.stringify(payload) }),
  importPromptPackage: (
    sessionId: string,
    responseText: string,
    options: { targetEntityId?: string | null; introduceAtNodeId?: string | null } = {},
  ) =>
    request<{ entity: Entity; node: DagNode | null }>(`/sessions/${sessionId}/handoff/import`, {
      method: "POST",
      body: JSON.stringify({
        response_text: responseText,
        target_entity_id: options.targetEntityId ?? null,
        introduce_at_node_id: options.introduceAtNodeId ?? null,
      }),
    }),
  sublimate: (parentNodeId: string, userInput: string) =>
    request<Sublimation>("/modules/sublimate", {
      method: "POST",
      body: JSON.stringify({ parent_node_id: parentNodeId, user_input: userInput }),
    }),
  synthesizeNode: (nodeId: string) =>
    request<{ node_id: string; voices: Record<string, string>; segments: AudioSegment[] }>(
      `/audio/nodes/${nodeId}/synthesize`,
      { method: "POST" },
    ),
  /** URL servie par le backend (proxy /api) pour un segment audio en cache. */
  audioUrl: (segment: AudioSegment) => `${BASE}${segment.url}`,
  /** URL d'asset du manifeste : relative à l'API (`/assets/...`) ou absolue (http, data:, blob:). */
  assetUrl: (path: string) => (/^(https?:|data:|blob:)/.test(path) ? path : `${BASE}${path.startsWith("/") ? "" : "/"}${path}`),
  pauseAndForge: (payload: ForgeRequest) =>
    request<ForgeJob>("/system/pause-and-forge", { method: "POST", body: JSON.stringify(payload) }),
  forgeJob: (jobId: string) => request<ForgeJob>(`/system/forge/${jobId}`),
  forgeStatus: () => request<ForgeStatus>("/system/forge-status"),
  listDecors: (sessionId: string) =>
    request<{ decors: Record<string, { url: string; prompt?: string }> }>(`/sessions/${sessionId}/decors`),
  /** Déclenche le rendu serveur (à la demande) d'un segment à venir ; le WAV obtenu reste en cache HTTP/disque. */
  prefetchAudio: (segment: AudioSegment) =>
    fetch(`${BASE}${segment.url}`).then((r) => r.ok, () => false),
  /** Archive .zip de la session (MVP-02) ; le nom de fichier vient de Content-Disposition. */
  async exportSession(sessionId: string): Promise<{ blob: Blob; filename: string }> {
    const response = await fetch(`${BASE}/sessions/${sessionId}/export`);
    if (!response.ok) {
      const body = response.headers.get("content-type")?.includes("json") ? await response.json() : null;
      throw new ApiError(response.status, body);
    }
    const disposition = response.headers.get("content-disposition") ?? "";
    const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? `campagne_${sessionId.slice(0, 8)}.zip`;
    return { blob: await response.blob(), filename };
  },
  importSession: (archive: Blob) =>
    request<CampaignImport>("/sessions/import", { method: "POST", body: archive, headers: { "Content-Type": "application/zip" } }),
  getThemes: () => request<{ themes: ExternalTheme[]; rejected: { file: string; reason: string }[] }>("/config/themes"),
  getModules: () => request<ModulesConfig>("/config/modules"),
  // --- Endpoints v2.0.0 (CIV-01 / LAZY-01 / UI-02 / SFX-01) ---
  generateCivilization: (
    sessionId: string,
    payload: { founding_phrase: string; seed: number; population_size?: number; hyperparams?: Record<string, unknown> },
  ) =>
    request<CivilizationGenerateResponse>(`/sessions/${sessionId}/civilization/generate`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  materializeNpc: (sessionId: string, payload: { entity_id: string; parent_node_id?: string | null; seed?: number }) =>
    request<MaterializeNpcResponse>(`/sessions/${sessionId}/civilization/materialize`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  resolveSituatedForge: (
    sessionId: string,
    payload: { alias: string; node_id?: string | null; active_npcs?: string[]; siege_active?: boolean; damage_level?: number },
  ) =>
    request<SituatedForgeResponse>(`/sessions/${sessionId}/forge/resolve`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  fetchWeightedChoices: (
    sessionId: string,
    payload: { node_id?: string | null; entity_id?: string | null; scene_context?: string; seed?: number },
  ) =>
    request<{ session_id: string; source: string; items: WeightedLowInputChoice[] }>(
      `/sessions/${sessionId}/ui/low-input-choices`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
  refinePlayerInput: (sessionId: string, payload: { text: string; scene_cue?: string; active_npc_name?: string }) =>
    request<RefineInputResponse>(`/sessions/${sessionId}/ui/refine`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  dispatchStrictSfx: (sessionId: string, payload: { cue: string; distance?: number; intensity?: number }) =>
    request<StrictSfxResponse>(`/sessions/${sessionId}/ui/sfx-dispatch`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  patchModules: (modules: Record<string, ModuleControlPatch>, reset = false) =>
    request<ModulesConfig>("/config/modules", { method: "PATCH", body: JSON.stringify({ modules, reset }) }),
  resetBreakers: () => request<ModulesConfig>("/config/breakers/reset", { method: "POST" }),
  stateOverride: (nodeId: string, entitiesOverrides: JsonObject) =>
    request<NodeDetail>(`/nodes/${nodeId}/state-override`, {
      method: "POST",
      body: JSON.stringify({ entities_overrides: entitiesOverrides }),
    }),

  /** POST /turns/execute : relaie chaque événement SSE à `onEvent` au fil du stream. */
  async executeTurn(
    payload: { parent_node_id: string; user_input: string | null; user_sublimated_text?: string | null },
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
