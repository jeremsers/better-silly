// Miroir TypeScript des modèles Pydantic (backend/models/dag.py) et des événements SSE (ORCH-02).

export type NodeType = "turn" | "state_override" | "npc_initiative";
export type SidecarStatus = "pending" | "committed" | "failed";
export type JsonObject = { [key: string]: unknown };

export interface Session {
  id: string;
  title: string;
  root_node_id: string | null;
  created_at: string;
  routing_config: JsonObject;
}

export interface PromptBlockXRay {
  index: number;
  key: string;
  title: string;
  tokens: number;
  text: string;
}

export interface PromptXRay {
  role: string;
  blocks: PromptBlockXRay[];
  total_tokens: number;
  tokens_exact: boolean;
  context_tokens: number;
  generation_reserve: number;
  prefix_budget: number;
  history_turns: number;
  evicted_turns: number;
  warnings: string[];
}

export interface XRayMetadata {
  prompt?: PromptXRay;
  warnings?: string[];
  [key: string]: unknown;
}

export interface DagNode {
  node_id: string;
  session_id: string;
  parent_id: string | null;
  node_type: NodeType;
  sidecar_status: SidecarStatus;
  branch_label: string | null;
  user_raw_input: string | null;
  user_sublimated_text: string | null;
  assistant_output: string;
  xray_metadata: XRayMetadata;
  created_at: string;
  rag_trace?: Partial<RagTrace>; // M8 : `nodes.rag_trace_json` (vide hors `GET /nodes/{id}`)
}

export interface WorldState extends JsonObject {
  entities: Record<string, JsonObject>;
  entities_overrides: Record<string, JsonObject>;
}

export interface SidecarMetadata extends JsonObject {
  mode?: "async" | "carry_over";
  status?: "committed" | "failed";
  error?: { code?: string; message?: string };
  world_updater?: { patch?: JsonObject; provider_profile?: string; latency_ms?: number; scene_changed?: boolean;
                   new_scene_cue?: string | null };
  scene?: { cue: string; node_id: string }; // décor courant (dernier new_scene_cue), reporté le long de la lignée (MM-03)
  pacing?: { directive?: string | null; npc_initiative?: boolean; source?: string;
             metrics?: { stagnation_score?: number; turns_since_scene_change?: number } };
  overrides_released?: string[][];
  duration_ms?: number;
}

export interface NodeState {
  node_id: string;
  world_state: WorldState;
  npc_agendas: JsonObject;
  committed_at: string;
  sidecar_metadata?: SidecarMetadata; // schéma v2 (MOD-E1)
}

export interface NodeDetail {
  node: DagNode;
  state: NodeState | null;
  /** Musique d'ambiance du nœud (M7) : résolution persistée ou calculée à la volée ; null = silence. */
  bgm?: BgmCue | null;
  /** Mémoire épistémique du nœud (M8) : trace RAG du tour, témoins indexés, consolidation de lignée. */
  memory?: MemoryView | null;
  /** 4 choix « Low-Input » (UI-01, M9) : persistés par le Sidecar, sinon repli déterministe ; null sans état. */
  choices?: NodeChoices | null;
}

/** Souvenir injecté au Bloc 3 pour ce tour (trace `nodes.rag_trace_json`, M8 COG-02). */
export interface RagMemory {
  node_id: string;
  memory_id: string;
  hop: 0 | 1;
  score: number | null;
  cosine: number | null;
  lexical: number | null;
  importance: number;
  summary: string;
  wikilinks: string[];
  witnesses: string[];
  perspectives: Record<string, string>; // projections colorées des seuls témoins présents
  cooldown: boolean;
  via: string | null; // wikilink du rebond Hop 1
}

export interface RagTrace {
  injected_node_ids: string[];
  hop0_ids: string[];
  hop1_ids: string[];
  evicted_bloc4_count: number;
  cooldown_penalized_ids: string[];
  defragmented_skipped_count: number;
  unwitnessed_count?: number;
  rejected_count?: number;
  active_witnesses?: string[];
  memories?: RagMemory[];
}

export interface DefragEntry {
  node_id: string;
  memory_id: string;
  cosine: number;
  witnesses?: string[];
}

export interface MemoryView {
  rag_trace: Partial<RagTrace>;
  indexed: { status?: string; memory_id?: string; importance?: number; reason?: string; message?: string } | null;
  epistemic: { witnesses: string[]; perspectives: Record<string, string> } | null;
  consolidation: { status: string; compared?: number; merged?: DefragEntry[]; arbitrage?: DefragEntry[] } | null;
}

/** Piste BGM recommandée (événement SSE `bgm_cue`, `GET /nodes/{id}.bgm`). */
/** Piste du catalogue BGM (`GET /sessions/{id}/bgm`). */
export interface BgmTrack {
  track_id: string;
  title: string;
  url: string;
  scope?: string;
  tags?: string;
  tension_range?: [number, number];
}

export interface BgmCatalog {
  enabled: boolean;
  matching: boolean;
  tracks: BgmTrack[];
  active: BgmCue | null;
}

export interface BgmCue {
  track_id: string;
  title: string;
  url: string;
  loop?: boolean;
  fade_ms?: number;
  tension_score?: number | null;
  match_score?: number | null;
  reason?: string | null;
  tier?: string;
  scope?: string;
  node_id?: string;
}

export interface SessionBootstrap {
  session: Session;
  root_node: DagNode;
  root_state: NodeState;
}

export type TurnEventName =
  | "turn_started"
  | "bgm_cue"
  | "stage_cue"
  | "text_chunk"
  | "sfx_cue"
  | "sfx" // EXT-01 : bruitage résolu sur CPU (catalogue SFX)
  | "choices" // UI-01 : 4 choix « Low-Input » connus en fin de flux
  | "critic_verdict"
  | "correction_applied"
  | "tts_release"
  | "tts_withheld"
  | "turn_committed"
  | "error";

export interface TurnEvent {
  event: TurnEventName;
  data: JsonObject;
}

/** Projection légère d'un nœud (GET /sessions/{id}/tree — DAG-01). */
export interface TreeNode {
  node_id: string;
  parent_id: string | null;
  node_type: NodeType;
  branch_label: string | null;
  sidecar_status: SidecarStatus;
  created_at: string;
  excerpt: string;
  actions_locked: boolean;
}

export interface SessionTree {
  session_id: string;
  root_node_id: string | null;
  node_count: number;
  has_pending: boolean;
  nodes: TreeNode[];
}

/** Réponse de POST /turns/multi-roll (DAG-03). */
export interface RollCandidate {
  node: DagNode;
  index: number;
  temperature: number;
  critic: { status: string; verdict?: { pass: boolean; violations: string[] } } | null;
}

export interface MultiRollResult {
  group_id: string;
  m: number;
  dispatch: { id_slot: null; temperatures: number[] };
  nodes: RollCandidate[];
  failures: { index: number; temperature: number; error: { code?: string; message?: string } | null }[];
}

/** Méta-extraction trans-branches (DAG-04). */
export interface MetaPin {
  id: string;
  session_id: string;
  source_node_id: string;
  extracted_fact: string;
  is_active_in_prompt: boolean;
}

export interface DiffChange {
  path: (string | number)[];
  op: "added" | "removed" | "changed";
  before: unknown;
  after: unknown;
}

export interface NodeDiff {
  node_a: string;
  node_b: string;
  common_ancestor_id: string | null;
  world_state: DiffChange[];
  npc_agendas: DiffChange[];
  summary: { added: number; removed: number; changed: number };
}

/** Agenda caché d'un PNJ (MOD-A1). */
export interface HiddenAgenda {
  objective: string;
  target: string | null;
  progress: number; // jauge 0.0 → 1.0
  threshold: number; // seuil d'activation 0.0 → 1.0
  triggered: boolean;
}

export interface Entity {
  id: string;
  session_id: string;
  name: string;
  invariants: JsonObject;
  initial_state: JsonObject;
  initial_agendas: Record<string, HiddenAgenda>;
  sprite_manifest: JsonObject | null;
  deleted_at: string | null;
}

export interface EntityInput {
  name: string;
  invariants: JsonObject;
  initial_state: JsonObject;
  initial_agendas: Record<string, Partial<HiddenAgenda>>;
  sprite_manifest?: JsonObject | null;
}

/** Prévisualisation du Sublimateur (MOD-B1, POST /modules/sublimate). */
export interface Sublimation {
  enabled: boolean;
  raw_input: string;
  sublimated_text: string | null;
  intent_coverage: number | null;
  missing_terms: string[];
  intent_warning: boolean;
  error: { code?: string; message?: string } | null;
}

/** Segment audio synthétisé (MM-02, POST /audio/nodes/{id}/synthesize). */
export interface AudioSegment {
  index: number;
  kind: "narration" | "dialogue";
  char: string | null;
  emotion: string | null;
  voice: string;
  voice_source: "explicit" | "auto" | "narrator";
  text: string;
  url: string;
  duration_s: number | null; // null : pas encore rendu (synthèse à la demande au GET)
  cached: boolean;
}

/** Pause & Forge (MM-04) : génération d'assets ComfyUI pendant que llama-server est arrêté. */
export interface ForgeCharacterRequest {
  entity_id: string;
  appearance?: string;
  expressions?: string[];
  outfits?: Record<string, string>;
}

export interface ForgeRequest {
  session_id: string;
  characters: ForgeCharacterRequest[];
  decors: { cue: string; prompt?: string }[];
  /** Boucle musicale (M7, ComfyUI ACE-Step) ; omise si non demandée. */
  bgm?: { cue: string; prompt_tags: string; duration_s?: number; tension_range?: [number, number] };
}

export interface ForgeStep {
  name: string; // stop_llm | wait_vram | character:<nom> | decor:<cue> | comfy_free | relaunch_llm
  status: "running" | "done" | "failed" | "skipped";
  detail: JsonObject;
  duration_ms: number | null;
}

export interface ForgeJob {
  job_id: string;
  session_id: string;
  status: "queued" | "running" | "succeeded" | "failed";
  steps: ForgeStep[];
  results: { entities: Record<string, JsonObject>; decors: Record<string, { url: string }> };
  error: { code: string; message: string } | null;
}

export interface ForgeStatus {
  comfyui: { available: boolean; url?: string; version?: string; message?: string };
  llama: { pid: number | null; owned: boolean; relaunchable: boolean };
  running: boolean;
  expressions: string[];
  /** Modèle audio ComfyUI détecté (ACE-Step / Stable Audio) ; null = forge musicale indisponible. */
  audio_checkpoint?: string | null;
}

/** Panneau de contrôle modulaire (MVP-01, GET/PATCH /config/modules). */
export type RoutingMode = "local" | "cloud" | "manual";
export type CloudProvider = "openai" | "openrouter" | "anthropic" | "gemini";

export interface ModuleProfile {
  type: string;
  profile_id: string;
  mode: RoutingMode;
  slot?: number | null;
  provider?: string;
  model?: string;
  engine?: string;
  temperature?: number;
  gbnf_grammar?: string | null;
  api_key_configured?: boolean;
}

export interface BreakerState {
  state: "open" | "half_open";
  failures: number;
  retry_in_s: number;
  last_error: JsonObject;
}

export interface ModuleInfo {
  module_id: string;
  label: string;
  optional: boolean;
  enabled: boolean;
  mode: RoutingMode;
  available_modes: RoutingMode[];
  primary: ModuleProfile;
  fallback: ModuleProfile | null;
  overridden: boolean;
  breaker: BreakerState | null;
  runtime?: { engine_loaded: boolean };
}

export interface ModulesConfig {
  config_version: string;
  pure_mode: boolean;
  modules: ModuleInfo[];
  breakers: Record<string, BreakerState>;
  cloud_defaults: { provider: CloudProvider; model: string };
}

export interface ModuleControlPatch {
  enabled?: boolean;
  mode?: RoutingMode | null;
  cloud?: { provider: CloudProvider; model: string } | null;
}

/** Import de campagne (MVP-02, POST /sessions/import). */
export interface CampaignImport {
  session: Session;
  renamed_from: string | null;
  source_session_id: string;
  source_app_version: string;
  counts: { entities: number; nodes: number; node_states: number; meta_pins: number; memories: number; assets: number };
  id_map: Record<string, string>;
}

/** Thème externe (THEME-05, GET /config/themes) : tokens déjà compilés par le backend. */
export interface ExternalTheme {
  id: string;
  label: string;
  description?: string;
  layoutMode: "feed" | "vn";
  accentPreview: string[];
  tokens: Record<string, string | [string, string]>;
}

/** Forgeur d'entités interne (EXT-02) — pack produit par l'Architecte et validé par le Critic de forge. */
export interface ForgedNpc {
  name: string;
  appearance: string;
  traits: string[];
  initial_state: JsonObject;
  hidden_agendas: { id: string; objective: string; threshold: number }[];
}

export interface ForgedPackage {
  world_state: JsonObject;
  entities: ForgedNpc[];
  opening_scene: string;
}

export interface EntityForgeRequest {
  session_id: string | null;
  pitch?: string;
  num_npcs?: number;
  tone?: string;
  apply_immediately?: boolean;
  node_id?: string | null;
  package?: ForgedPackage;
}

export interface EntityForgeResult {
  package: ForgedPackage;
  entities: EntityInput[];
  attempts: { pass: string; status: string; errors?: { key: string; message: string }[] }[];
  applied: { entities: Entity[]; node: DagNode; state: NodeState } | null;
}

/** Mode « Flemme / Low-Input » (UI-01, M9) : 4 choix pondérés sur des axes invariants. */
export type ChoiceAxis = "raison" | "empathie" | "audace" | "detour";

export interface SuggestedChoice {
  axis: ChoiceAxis;
  label: string;
  text: string;
  source?: "llm" | "fallback";
}

export interface NodeChoices {
  source: "llm" | "mixed" | "fallback";
  items: SuggestedChoice[];
  node_id?: string;
}

// --- v2.0.0-civilizational-seed (UI-02 / TAX-01 / CIV-01 / LAZY-01 / SFX-01) ---

export interface CognitiveAxisView {
  coord_id: string;
  grid: "narrative" | "social" | "alignment";
  row: number;
  col: number;
  anchor_phrase: string;
  short_label?: string;
  weight: number;
  density: number;
  satiety: number;
}

export interface CognitiveEntityView {
  entity_id: string;
  name: string;
  faction: string;
  lineage: string;
  ecological_role: string;
  base_intelligence: number;
  historical_scars: string[];
  is_materialized: boolean;
  axes: CognitiveAxisView[];
}

export interface TurnCognitiveTraceView {
  entity_id: string;
  entity_name: string;
  turn_index: number;
  relative_color_label?: string;
  polarity_pattern?: string;
  regime: {
    band: "low" | "medium" | "high";
    i_eff: number;
    cognitive_charge: number;
    k: 1 | 2 | 3;
    thinking_budget: number;
    noise_sigma: number;
  };
  base_intelligence?: number;
  active_subspace: {
    coord_id: string;
    short_label?: string;
    anchor_phrase: string;
    raw_projection: number;
    perceived_projection: number;
    noise_delta: number;
    weight: number;
    density: number;
  }[];
  dual_integral: {
    j_global: number;
    j_active: number;
    j_total: number;
    lambda_eff: number;
    hot_dissonance: boolean;
  };
  binary_gate: {
    theta_eff: number;
    delta_theta: number;
    internal_verdict: boolean;
    public_verdict: boolean;
    hesitation: boolean;
    is_lying: boolean;
  };
  parallax: {
    delta_parallax: number;
    polarity_inverted: boolean;
    previous_coords?: string[];
  };
  lying_friction?: number;
  axes?: CognitiveAxisView[];
}

export interface CivilizationGenerateResponse {
  session_id: string;
  node_id: string;
  seed: number;
  determinism_sha256: string;
  total_llm_calls: number;
  pass_progress: { pass: number; name: string; status: string }[];
  landing_territory: { territory_id: string; territory_name: string; opening_scene_summary: string };
  opening_entities_count: number;
  dormant_registry_count: number;
  chronicles_count: number;
  location_seeds_count: number;
  metrics: Record<string, number>;
}

export interface MaterializeNpcResponse {
  session_id: string;
  node_id: string;
  entity: CognitiveEntityView;
  physical_description: string;
  elapsed_ms: number;
  active_cast: string[];
}

export interface SituatedForgeResponse {
  session_id: string;
  alias: string;
  comfyui_payload: {
    alias: string;
    positive_prompt: string;
    negative_prompt: string;
    applied_mutations: string[];
  };
}

export interface WeightedLowInputChoice {
  axis: "raison" | "empathie" | "audace" | "detour";
  label: string;
  text: string;
  priority_weight: number;
  dominant_theme: string;
}

export interface RefineInputResponse {
  session_id: string;
  original_text: string;
  refined_text: string;
  changed: boolean;
}

export interface StrictSfxResponse {
  session_id: string;
  played: boolean;
  event: { tag: string; label: string; filename: string; procedural_preset: string; gain: number; lowpass_hz: number } | null;
  suppressed_reason: string | null;
}
