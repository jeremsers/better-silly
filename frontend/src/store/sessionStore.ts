import { createStore, useStore } from "zustand";
import { api as defaultApi } from "../api/client";
import { getSfxPlayer, type SfxCue } from "../utils/sfxPlayer";
import {
  applyTheme,
  type ColorMode,
  DEFAULT_MODE,
  defaultTheme,
  getTheme,
  listThemes,
  persistPreferences,
  readStoredPreferences,
  type ThemeDefinition,
} from "../themes/registry";
import type {
  AudioSegment,
  BgmCue,
  NodeChoices,
  DagNode,
  JsonObject,
  MetaPin,
  ModuleControlPatch,
  ModulesConfig,
  MultiRollResult,
  NodeDetail,
  Session,
  TreeNode,
  TurnEvent,
} from "../api/types";

export type Api = typeof defaultApi;

export interface LiveTurn {
  parentNodeId: string;
  userInput: string | null;
  attempt: number;
  events: TurnEvent[]; // stage_cue / text_chunk / sfx_cue de la tentative courante
  criticPending: boolean;
  /** Signal TTS (MOD-D1) : libéré seulement après pass == true ; retenu si le Critic rejette jusqu'au bout. */
  tts: "pending" | "released" | "withheld";
  ttsSegments: JsonObject[];
  notice: string | null;
  error: string | null;
}

export interface MultiRollState {
  parentNodeId: string;
  pending: boolean; // génération des M variantes en cours
  result: MultiRollResult | null;
  index: number; // candidat affiché dans le carrousel
  error: string | null;
}

/** Lecture TTS (MM-02) : segments d'un nœud joués à la suite ; `speaking` pilote le rebond des sprites (MM-03). */
export interface AudioState {
  nodeId: string;
  segments: AudioSegment[];
  index: number;
  playing: boolean;
  loading: boolean;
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
  tree: TreeNode[]; // projection légère de tout le DAG de la session (DAG-01)
  loading: boolean;
  error: string | null;
  live: LiveTurn | null;
  multiRoll: MultiRollState | null;
  audio: AudioState | null;
  /** Lecture automatique de la narration validée (tts_release). */
  autoNarrate: boolean;
  metaPins: MetaPin[]; // méta-pins de la session (actifs et inactifs) — DAG-04

  loadSessions(): Promise<void>;
  openSession(session: Session): Promise<void>;
  createSession(title: string): Promise<void>;
  /** Session importée (MVP-02) : ajoutée à la liste et ouverte. */
  addImportedSession(session: Session): Promise<void>;
  selectNode(nodeId: string, options?: { refreshTree?: boolean }): Promise<void>;
  /** Tour depuis le nœud actif, ou depuis `parentNodeId` (rejouer une saisie éditée). */
  submitTurn(userInput: string | null, parentNodeId?: string, sublimated?: string | null): Promise<void>;
  forkNode(nodeId: string, branchLabel: string): Promise<void>;
  editSibling(nodeId: string, edits: { user_input?: string; assistant_output?: string }): Promise<void>;
  saveStateOverride(entitiesOverrides: JsonObject): Promise<void>;
  startMultiRoll(userInput: string | null, m?: number): Promise<void>;
  showRoll(index: number): void;
  chooseRoll(nodeId: string): Promise<void>;
  dismissMultiRoll(): void;
  loadMetaPins(): Promise<void>;
  pinFact(sourceNodeId: string, fact: string): Promise<void>;
  setPinActive(pinId: string, active: boolean): Promise<void>;
  removePin(pinId: string): Promise<void>;
  playNodeAudio(nodeId: string): Promise<void>;
  audioEnded(): void;
  setAudioPlaying(playing: boolean): void;
  stopAudio(): void;
  setAutoNarrate(enabled: boolean): void;
  assetsVersion: number; // incrémenté après une forge : sprites et décors rechargés (MM-04)
  assetsChanged(): void;
  /** Panneau de contrôle modulaire (MVP-01) ; null tant que non chargé (tout est alors supposé actif). */
  modules: ModulesConfig | null;
  modulesError: string | null;
  loadModules(): Promise<void>;
  updateModules(patch: Record<string, ModuleControlPatch>, reset?: boolean): Promise<void>;
  resetBreakers(): Promise<void>;
  /** Thème (`data-theme`) et polarité (`data-mode`) — axes orthogonaux, persistés dans localStorage (THEME-01). */
  /** Piste d'ambiance du nœud actif (M7) — pilotée par `bgm_cue` et par la navigation (Quick-Load). */
  bgm: BgmCue | null;
  /** Mode « Flemme / Low-Input » (UI-01, M9) : 4 cartes de choix au-dessus de la boîte de dialogue, persisté. */
  lowInput: boolean;
  setLowInput(enabled: boolean): void;
  /** Texte à placer dans la saisie libre (crayon d'une carte de choix) ; `nonce` distingue deux demandes égales. */
  draftRequest: { text: string; nonce: number } | null;
  requestDraft(text: string): void;
  theme: string;
  colorMode: ColorMode;
  themes: ThemeDefinition[]; // thèmes enregistrés (intégrés + externes)
  setTheme(id: string): void;
  setColorMode(mode: ColorMode): void;
  toggleColorMode(): void;
  /** Relit le registre (après chargement des thèmes externes) ; un thème demandé inconnu retombe sur le défaut. */
  refreshThemes(): void;
}

const initialData = {
  sessions: [],
  sessionId: null,
  activeNodeId: null,
  lineage: [],
  children: [],
  detail: null,
  tree: [],
  loading: false,
  error: null,
  live: null,
  multiRoll: null,
  metaPins: [],
  audio: null,
  autoNarrate: true,
  assetsVersion: 0,
  modules: null,
  modulesError: null,
  bgm: null,
  lowInput: false,
  draftRequest: null,
  theme: "classic", // remplacé à la création et à la réinitialisation par `defaultTheme()`
  colorMode: DEFAULT_MODE,
  themes: listThemes(),
} satisfies Partial<SessionState>;

export const LOW_INPUT_KEY = "better-silly.low-input";

function readLowInput(): boolean {
  try {
    return localStorage.getItem(LOW_INPUT_KEY) === "true";
  } catch {
    return false;
  }
}

function describe(error: unknown): string {
  if (error && typeof error === "object" && "body" in error) {
    const body = (error as { body: unknown }).body as { detail?: unknown; error?: { message?: string } } | null;
    const structured = body?.detail as { message?: string } | undefined;
    const detail = body?.error?.message ?? (typeof structured === "object" ? structured?.message : undefined) ?? body?.detail;
    if (detail) return typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  return error instanceof Error ? error.message : String(error);
}

/** Intervalle de relecture d'un nœud actif `pending` (Sidecar en cours) — MOD-E1. */
let pendingPollMs = 1000;
let pendingTimer: ReturnType<typeof setTimeout> | null = null;

export function setPendingPollMs(ms: number): void {
  pendingPollMs = ms;
}

function clearPendingTimer(): void {
  if (pendingTimer) clearTimeout(pendingTimer);
  pendingTimer = null;
}

export function createSessionStore(api: Api = defaultApi) {
  let selection = 0; // jeton anti-course : seule la dernière sélection s'applique

  const preferences = readStoredPreferences();
  applyTheme(preferences.theme, preferences.mode);

  return createStore<SessionState>()((set, get) => ({
    ...initialData,
    theme: preferences.theme,
    colorMode: preferences.mode,
    lowInput: readLowInput(),

    setLowInput(enabled) {
      try {
        localStorage.setItem(LOW_INPUT_KEY, String(enabled));
      } catch {
        /* stockage inaccessible : valable pour la session */
      }
      set({ lowInput: enabled });
    },

    requestDraft(text) {
      set({ draftRequest: { text, nonce: (get().draftRequest?.nonce ?? 0) + 1 } });
    },

    async loadSessions() {
      set({ sessions: await api.listSessions() });
    },

    async openSession(session) {
      set({ sessionId: session.id, live: null, tree: [], metaPins: [] });
      await Promise.all([
        session.root_node_id ? get().selectNode(session.root_node_id, { refreshTree: true }) : null,
        get().loadMetaPins(),
      ]);
    },

    async addImportedSession(session) {
      set({ sessions: [session, ...get().sessions.filter((s) => s.id !== session.id)] });
      await get().openSession(session);
    },

    async createSession(title) {
      const boot = await api.createSession(title);
      set({ sessions: [boot.session, ...get().sessions] });
      await get().openSession(boot.session);
    },

    async selectNode(nodeId, options = {}) {
      const token = ++selection;
      const sessionId = get().sessionId;
      set({ loading: true, error: null });
      try {
        const [lineage, children, detail, tree] = await Promise.all([
          api.getLineage(nodeId),
          api.getChildren(nodeId),
          api.getNode(nodeId),
          options.refreshTree && sessionId ? api.getTree(sessionId).then((t) => t.nodes) : null,
        ]);
        if (token !== selection) return;
        // Les 4 requêtes partent en parallèle : le Sidecar peut commiter entre deux d'entre elles. Le détail du nœud
        // fait foi pour son statut, sinon un `pending` périmé (lignée / arbre) verrouillerait Fork et Multi-Roll.
        const status = detail.node.sidecar_status;
        const freshLineage = lineage.map((n) => (n.node_id === nodeId ? { ...n, sidecar_status: status } : n));
        const freshTree = tree?.map((n) =>
          n.node_id === nodeId ? { ...n, sidecar_status: status, actions_locked: status === "pending" } : n);
        // Mise à jour atomique : DAG, fil et X-Ray basculent dans le même rendu.
        // Musique : celle du nœud ; tant que le Sidecar calcule l'état, la piste en cours continue.
        const keepMusic = status === "pending" && !detail.bgm;
        set({ activeNodeId: nodeId, lineage: freshLineage, children, detail, loading: false,
              ...(keepMusic ? {} : { bgm: detail.bgm ?? null }),
              ...(freshTree ? { tree: freshTree } : {}) });
        clearPendingTimer();
        if (detail.node.sidecar_status === "pending") {
          // Le Sidecar calcule l'état en arrière-plan : on relit le nœud jusqu'à committed / failed.
          pendingTimer = setTimeout(() => {
            pendingTimer = null;
            if (get().activeNodeId === nodeId) void get().selectNode(nodeId, { refreshTree: true });
          }, pendingPollMs);
        }
      } catch (error) {
        if (token === selection) set({ loading: false, error: describe(error) });
      }
    },

    async submitTurn(userInput, parentNodeId = get().activeNodeId ?? undefined, sublimated = null) {
      if (!parentNodeId || get().live) return;
      set({
        live: { parentNodeId, userInput: sublimated ?? userInput, attempt: 0, events: [], criticPending: true, tts: "pending", ttsSegments: [],
                notice: null, error: null },
      });
      const update = (patch: Partial<LiveTurn>) => {
        const live = get().live;
        if (live) set({ live: { ...live, ...patch } });
      };
      let committed: string | null = null;
      let finalized: Promise<void> | null = null;
      // Le tour est terminé dès `turn_committed` : le flux peut rester ouvert pour `bgm_cue` (Sidecar), sans
      // bloquer la saisie ni la lecture TTS.
      const finalize = async (nodeId: string) => {
        const released = get().live?.tts === "released";
        await get().selectNode(nodeId, { refreshTree: true });
        set({ live: null });
        if (released && get().autoNarrate && moduleEnabled(get(), "module_f_tts")) void get().playNodeAudio(nodeId);
      };
      try {
        const payload = sublimated
          ? { parent_node_id: parentNodeId, user_input: userInput, user_sublimated_text: sublimated }
          : { parent_node_id: parentNodeId, user_input: userInput };
        await api.executeTurn(payload, (event) => {
          if (event.event === "sfx") {
            // EXT-01 : bruitage résolu sur CPU, joué sur son canal propre (jamais atténué par le ducking BGM).
            if (moduleEnabled(get(), "module_f_sfx")) {
              const cue = event.data as unknown as SfxCue;
              void getSfxPlayer().play({ ...cue, url: cue.url ? api.assetUrl(cue.url) : null });
            }
            return;
          }
          if (event.event === "choices") {
            // UI-01 : choix « Low-Input » connus en fin de flux (sinon relus au commit via GET /nodes/{id}).
            const detail = get().detail;
            if (detail && detail.node.node_id === String(event.data.node_id)) {
              set({ detail: { ...detail, choices: event.data as unknown as NodeChoices } });
            }
            return;
          }
          if (event.event === "bgm_cue") {
            const target = String(event.data.node_id ?? committed);
            if (target === committed || target === get().activeNodeId) set({ bgm: event.data as unknown as BgmCue });
            return;
          }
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
            case "tts_release":
              update({ tts: "released", ttsSegments: (event.data.segments as JsonObject[]) ?? [] });
              break;
            case "tts_withheld":
              update({ tts: "withheld", criticPending: false });
              break;
            case "turn_committed":
              committed = String((event.data.node as JsonObject).node_id);
              finalized = finalize(committed);
              break;
            case "error":
              update({ error: String(event.data.message ?? event.data.code), criticPending: false });
              break;
          }
        });
      } catch (error) {
        update({ error: describe(error), criticPending: false });
      }
      // TTS strictement conditionné au verdict du Critic : seulement si tts_release a été reçu (cf. finalize).
      if (finalized) await finalized;
    },

    async forkNode(nodeId, branchLabel) {
      const created = await api.forkNode(nodeId, branchLabel);
      await get().selectNode(created.node.node_id, { refreshTree: true });
    },

    async editSibling(nodeId, edits) {
      const created = await api.editSibling(nodeId, edits);
      await get().selectNode(created.node.node_id, { refreshTree: true });
    },

    async startMultiRoll(userInput, m) {
      const parentNodeId = get().activeNodeId;
      if (!parentNodeId || get().live || get().multiRoll?.pending) return;
      set({ multiRoll: { parentNodeId, pending: true, result: null, index: 0, error: null } });
      try {
        const result = await api.multiRoll({ parent_node_id: parentNodeId, user_input: userInput, ...(m ? { m } : {}) });
        const sessionId = get().sessionId;
        const tree = sessionId ? (await api.getTree(sessionId)).nodes : null;
        set({ multiRoll: { parentNodeId, pending: false, result, index: 0, error: null }, ...(tree ? { tree } : {}) });
      } catch (error) {
        set({ multiRoll: { parentNodeId, pending: false, result: null, index: 0, error: describe(error) } });
      }
    },

    showRoll(index) {
      const current = get().multiRoll;
      if (!current?.result) return;
      const count = current.result.nodes.length;
      set({ multiRoll: { ...current, index: (index + count) % count } });
    },

    async chooseRoll(nodeId) {
      await get().selectNode(nodeId, { refreshTree: true });
      set({ multiRoll: null });
    },

    dismissMultiRoll() {
      set({ multiRoll: null });
    },

    async loadMetaPins() {
      const sessionId = get().sessionId;
      if (sessionId) set({ metaPins: await api.listMetaPins(sessionId) });
    },

    async pinFact(sourceNodeId, fact) {
      const pin = await api.createMetaPin(sourceNodeId, fact);
      set({ metaPins: [...get().metaPins, pin] });
    },

    async setPinActive(pinId, active) {
      const pin = await api.updateMetaPin(pinId, { is_active_in_prompt: active });
      set({ metaPins: get().metaPins.map((p) => (p.id === pinId ? pin : p)) });
    },

    async removePin(pinId) {
      await api.deleteMetaPin(pinId);
      set({ metaPins: get().metaPins.filter((p) => p.id !== pinId) });
    },

    async playNodeAudio(nodeId) {
      set({ audio: { nodeId, segments: [], index: 0, playing: false, loading: true, error: null } });
      try {
        const { segments } = await api.synthesizeNode(nodeId);
        if (get().audio?.nodeId !== nodeId) return; // une autre lecture a été demandée entre-temps
        set({ audio: { nodeId, segments, index: 0, playing: segments.length > 0, loading: false, error: null } });
      } catch (error) {
        if (get().audio?.nodeId === nodeId) {
          set({ audio: { nodeId, segments: [], index: 0, playing: false, loading: false, error: describe(error) } });
        }
      }
    },

    audioEnded() {
      const audio = get().audio;
      if (!audio) return;
      const next = audio.index + 1;
      set({ audio: next < audio.segments.length ? { ...audio, index: next } : { ...audio, playing: false } });
    },

    setAudioPlaying(playing) {
      const audio = get().audio;
      if (audio) set({ audio: { ...audio, playing } });
    },

    stopAudio() {
      set({ audio: null });
    },

    setAutoNarrate(enabled) {
      set({ autoNarrate: enabled });
    },

    assetsChanged() {
      set({ assetsVersion: get().assetsVersion + 1 });
    },

    async loadModules() {
      try {
        set({ modules: await api.getModules(), modulesError: null });
      } catch (error) {
        set({ modulesError: describe(error) });
      }
    },

    async updateModules(patch, reset = false) {
      try {
        const modules = await api.patchModules(patch, reset);
        set({ modules, modulesError: null });
        if (!moduleEnabledIn(modules, "module_f_tts")) set({ audio: null }); // TTS coupé : lecture arrêtée
      } catch (error) {
        set({ modulesError: describe(error) });
      }
    },

    async resetBreakers() {
      try {
        set({ modules: await api.resetBreakers(), modulesError: null });
      } catch (error) {
        set({ modulesError: describe(error) });
      }
    },

    setTheme(id) {
      const theme = getTheme(id) ? id : defaultTheme();
      applyTheme(theme, get().colorMode);
      persistPreferences(theme, get().colorMode);
      set({ theme });
    },

    setColorMode(mode) {
      applyTheme(get().theme, mode);
      persistPreferences(get().theme, mode);
      set({ colorMode: mode });
    },

    toggleColorMode() {
      get().setColorMode(get().colorMode === "dark" ? "light" : "dark");
    },

    refreshThemes() {
      set({ themes: listThemes() });
      if (!getTheme(get().theme)) get().setTheme(defaultTheme());
    },

    async saveStateOverride(entitiesOverrides) {
      const nodeId = get().activeNodeId;
      if (!nodeId) return;
      const created = await api.stateOverride(nodeId, entitiesOverrides);
      await get().selectNode(created.node.node_id, { refreshTree: true });
    },
  }));
}

export type SessionStore = ReturnType<typeof createSessionStore>;

export const sessionStore = createSessionStore();

/** Personnage en train de parler (segment de dialogue en lecture), ou null. */
export function speakingCharacter(state: SessionState): string | null {
  const audio = state.audio;
  if (!audio?.playing) return null;
  const segment = audio.segments[audio.index];
  return segment?.kind === "dialogue" ? segment.char : null;
}

export function useSession<T>(selector: (state: SessionState) => T): T {
  return useStore(sessionStore, selector);
}

export function resetSessionStore(): void {
  clearPendingTimer();
  sessionStore.setState({ ...initialData, theme: defaultTheme() });
  applyTheme(defaultTheme(), initialData.colorMode); // <html> suit l'état réinitialisé (data-theme / data-layout)
}

function moduleEnabledIn(modules: ModulesConfig | null, moduleId: string): boolean {
  if (!modules) return true;
  const module = modules.modules.find((m) => m.module_id === moduleId);
  return module ? module.enabled : false;
}

/** Module actif d'après le panneau de contrôle (MVP-01) ; configuration inconnue => actif. */
export function moduleEnabled(state: Pick<SessionState, "modules">, moduleId: string): boolean {
  return moduleEnabledIn(state.modules, moduleId);
}
