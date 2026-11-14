import { createStore, useStore } from "zustand";
import { api as defaultApi } from "../api/client";
import type { DagNode, JsonObject, NodeDetail, Session, TurnEvent } from "../api/types";

export type Api = typeof defaultApi;

export interface LiveTurn {
  parentNodeId: string;
  userInput: string | null;
  attempt: number;
  events: TurnEvent[]; // stage_cue / text_chunk / sfx_cue de la tentative courante
  criticPending: boolean;
  notice: string | null;
  error: string | null;
}

export interface SessionState {
  sessions: Session[];
  sessionId: string | null;
  /** Nœud actif : unique source de vérité des trois colonnes. */
  activeNodeId: string | null;
  lineage: DagNode[]; // racine → nœud actif
  children: DagNode[];
  detail: NodeDetail | null; // nœud actif + état (X-Ray)
  loading: boolean;
  error: string | null;
  live: LiveTurn | null;

  loadSessions(): Promise<void>;
  openSession(session: Session): Promise<void>;
  createSession(title: string): Promise<void>;
  selectNode(nodeId: string): Promise<void>;
  submitTurn(userInput: string | null): Promise<void>;
  saveStateOverride(entitiesOverrides: JsonObject): Promise<void>;
}

const initialData = {
  sessions: [],
  sessionId: null,
  activeNodeId: null,
  lineage: [],
  children: [],
  detail: null,
  loading: false,
  error: null,
  live: null,
} satisfies Partial<SessionState>;

function describe(error: unknown): string {
  if (error && typeof error === "object" && "body" in error) {
    const body = (error as { body: unknown }).body as { detail?: unknown; error?: { message?: string } } | null;
    const detail = body?.error?.message ?? body?.detail;
    if (detail) return typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  return error instanceof Error ? error.message : String(error);
}

export function createSessionStore(api: Api = defaultApi) {
  let selection = 0; // jeton anti-course : seule la dernière sélection s'applique

  return createStore<SessionState>()((set, get) => ({
    ...initialData,

    async loadSessions() {
      set({ sessions: await api.listSessions() });
    },

    async openSession(session) {
      set({ sessionId: session.id, live: null });
      if (session.root_node_id) await get().selectNode(session.root_node_id);
    },

    async createSession(title) {
      const boot = await api.createSession(title);
      set({ sessions: [boot.session, ...get().sessions] });
      await get().openSession(boot.session);
    },

    async selectNode(nodeId) {
      const token = ++selection;
      set({ loading: true, error: null });
      try {
        const [lineage, children, detail] = await Promise.all([
          api.getLineage(nodeId),
          api.getChildren(nodeId),
          api.getNode(nodeId),
        ]);
        if (token !== selection) return;
        // Mise à jour atomique : DAG, fil et X-Ray basculent dans le même rendu.
        set({ activeNodeId: nodeId, lineage, children, detail, loading: false });
      } catch (error) {
        if (token === selection) set({ loading: false, error: describe(error) });
      }
    },

    async submitTurn(userInput) {
      const parentNodeId = get().activeNodeId;
      if (!parentNodeId || get().live) return;
      set({
        live: { parentNodeId, userInput, attempt: 0, events: [], criticPending: true, notice: null, error: null },
      });
      const update = (patch: Partial<LiveTurn>) => {
        const live = get().live;
        if (live) set({ live: { ...live, ...patch } });
      };
      let committed: string | null = null;
      try {
        await api.executeTurn({ parent_node_id: parentNodeId, user_input: userInput }, (event) => {
          const live = get().live;
          if (!live) return;
          switch (event.event) {
            case "stage_cue":
            case "text_chunk":
            case "sfx_cue":
              update({ events: [...live.events, event] });
              break;
            case "critic_verdict":
              update({ criticPending: false });
              break;
            case "correction_applied":
              update({
                attempt: Number(event.data.attempt),
                events: [],
                criticPending: true,
                notice: String(event.data.notice ?? "Correction de cohérence appliquée"),
              });
              break;
            case "turn_committed":
              committed = String((event.data.node as JsonObject).node_id);
              break;
            case "error":
              update({ error: String(event.data.message ?? event.data.code), criticPending: false });
              break;
          }
        });
      } catch (error) {
        update({ error: describe(error), criticPending: false });
      }
      if (committed) {
        await get().selectNode(committed);
        set({ live: null });
      }
    },

    async saveStateOverride(entitiesOverrides) {
      const nodeId = get().activeNodeId;
      if (!nodeId) return;
      const created = await api.stateOverride(nodeId, entitiesOverrides);
      await get().selectNode(created.node.node_id);
    },
  }));
}

export type SessionStore = ReturnType<typeof createSessionStore>;

export const sessionStore = createSessionStore();

export function useSession<T>(selector: (state: SessionState) => T): T {
  return useStore(sessionStore, selector);
}

export function resetSessionStore(): void {
  sessionStore.setState(initialData);
}
