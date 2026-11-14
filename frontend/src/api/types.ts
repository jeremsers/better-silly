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

export interface NodeState {
  node_id: string;
  world_state: WorldState;
  npc_agendas: JsonObject;
  committed_at: string;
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
  | "turn_committed"
  | "error";

export interface TurnEvent {
  event: TurnEventName;
  data: JsonObject;
}
