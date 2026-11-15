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
}

export interface WorldState extends JsonObject {
  entities: Record<string, JsonObject>;
  entities_overrides: Record<string, JsonObject>;
}

export interface SidecarMetadata extends JsonObject {
  mode?: "async" | "carry_over";
  status?: "committed" | "failed";
  error?: { code?: string; message?: string };
  world_updater?: { patch?: JsonObject; provider_profile?: string; latency_ms?: number; scene_changed?: boolean };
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
}

export interface SessionBootstrap {
  session: Session;
  root_node: DagNode;
  root_state: NodeState;
}

export type TurnEventName =
  | "turn_started"
  | "stage_cue"
  | "text_chunk"
  | "sfx_cue"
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
