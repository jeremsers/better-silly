import { vi } from "vitest";
import { api } from "../api/client";
import type { DagNode, ModuleInfo, ModulesConfig, NodeDetail, NodeState, RoutingMode, Session, TreeNode, WorldState } from "../api/types";

export const ENTITY = "e-julien";

export function makeNode(id: string, parent: string | null, patch: Partial<DagNode> = {}): DagNode {
  return {
    node_id: id,
    session_id: "s1",
    parent_id: parent,
    node_type: parent === null ? "state_override" : "turn",
    sidecar_status: "committed",
    branch_label: null,
    user_raw_input: parent === null ? null : `Action ${id}`,
    user_sublimated_text: null,
    assistant_output: parent === null ? "" : `Narration du nœud ${id}`,
    xray_metadata: {},
    created_at: "2026-11-14T20:00:00",
    ...patch,
  };
}

export function makeWorld(location = "Boutique", overrides: WorldState["entities_overrides"] = {}): WorldState {
  return {
    entities: { [ENTITY]: { name: "Julien", location, emotional_vector: { peur: 0.4 } } },
    entities_overrides: overrides,
  };
}

export function makeState(nodeId: string, world: WorldState = makeWorld()): NodeState {
  return { node_id: nodeId, world_state: world, npc_agendas: {}, committed_at: "2026-11-14T20:00:00" };
}

/** DAG : root → a → b, et root → c (branche sœur). */
export const NODES: Record<string, DagNode> = {
  root: makeNode("root", null),
  a: makeNode("a", "root"),
  b: makeNode("b", "a"),
  c: makeNode("c", "root"),
};

export function lineageOf(id: string): DagNode[] {
  const chain: DagNode[] = [];
  for (let node: DagNode | undefined = NODES[id]; node; node = node.parent_id ? NODES[node.parent_id] : undefined) {
    chain.unshift(node);
  }
  return chain;
}

export function treeNodeOf(node: DagNode): TreeNode {
  return {
    node_id: node.node_id, parent_id: node.parent_id, node_type: node.node_type, branch_label: node.branch_label,
    sidecar_status: node.sidecar_status, created_at: node.created_at,
    excerpt: (node.assistant_output || node.user_raw_input || "").slice(0, 80),
    actions_locked: node.sidecar_status === "pending",
  };
}

export const SESSION: Session = {
  id: "s1", title: "La Clé Ruinée", root_node_id: "root", created_at: "2026-11-14T20:00:00", routing_config: {},
};

/** États persistés par le faux backend (par défaut : état initial). */
export const STATES: Record<string, NodeState> = {};

export function detailOf(id: string): NodeDetail {
  return { node: NODES[id], state: STATES[id] ?? makeState(id) };
}

/** Simule le backend en mémoire ; `delays` permet de ralentir certains nœuds. */
export function mockBackend(delays: Record<string, number> = {}) {
  const wait = (id: string) => new Promise((resolve) => setTimeout(resolve, delays[id] ?? 0));
  return {
    getLineage: vi.spyOn(api, "getLineage").mockImplementation(async (id) => (await wait(id), lineageOf(id))),
    getChildren: vi
      .spyOn(api, "getChildren")
      .mockImplementation(async (id) => (await wait(id), Object.values(NODES).filter((n) => n.parent_id === id))),
    getNode: vi.spyOn(api, "getNode").mockImplementation(async (id) => (await wait(id), detailOf(id))),
    listMetaPins: vi.spyOn(api, "listMetaPins").mockResolvedValue([]),
    getTree: vi.spyOn(api, "getTree").mockImplementation(async (sessionId) => {
      const nodes = Object.values(NODES).map(treeNodeOf);
      return { session_id: sessionId, root_node_id: "root", node_count: nodes.length,
               has_pending: nodes.some((n) => n.actions_locked), nodes };
    }),
    listSessions: vi.spyOn(api, "listSessions").mockResolvedValue([]),
    getModules: vi.spyOn(api, "getModules").mockResolvedValue(modulesConfig()),
    getThemes: vi.spyOn(api, "getThemes").mockResolvedValue({ themes: [], rejected: [] }),
  };
}

/** Configuration du panneau de contrôle (MVP-01) : tous les modules actifs, routage de la matrice versionnée. */
export function modulesConfig(overrides: { disabled?: string[]; pure?: boolean } = {}): ModulesConfig {
  const disabled = new Set(overrides.disabled ?? []);
  const llm = (slot: number) => ({ type: "local_llama_server", profile_id: `local_llama_server_slot_${slot}`, mode: "local" as const, slot });
  const row = (module_id: string, label: string, optional: boolean, modes: RoutingMode[], primary: ModuleInfo["primary"]): ModuleInfo => ({
    module_id, label, optional, enabled: !disabled.has(module_id), mode: primary.mode, available_modes: modes,
    primary, fallback: null, overridden: disabled.has(module_id), breaker: null,
  });
  const modules = [
    row("module_a_forge", "A — Forgeur d'entités", false, ["local", "cloud", "manual"],
        { type: "sota_manual_export", profile_id: "sota_manual_export_openai_web_ui", mode: "manual" }),
    row("module_b_sublimator", "B — Sublimateur", true, ["local", "cloud"], llm(0)),
    { ...row("module_c_narrator", "C — Narrateur", false, ["local", "cloud"], llm(0)),
      fallback: { type: "cloud_api", profile_id: "cloud_api_openrouter", mode: "cloud" as const, provider: "openrouter",
                  model: "anthropic/claude-3-5-sonnet", api_key_configured: true } },
    row("module_c_pacing", "C — Directeur de Tension", true, ["local", "cloud"], llm(1)),
    row("module_d_critic", "D — Critic", true, ["local", "cloud"], llm(0)),
    row("module_e_world_updater", "E — World Updater", true, ["local", "cloud"], llm(1)),
    { ...row("module_f_tts", "F — TTS", true, ["local"],
             { type: "local_cpu_onnx", profile_id: "local_cpu_onnx_kokoro-82m", mode: "local", engine: "kokoro-82m" }),
      runtime: { engine_loaded: true } },
    row("module_f_visuals", "F — Visuals", true, ["local"], { type: "local_comfyui", profile_id: "local_comfyui", mode: "local" }),
    row("module_f_bgm", "F — BGM", true, ["local"], { type: "local_cpu_onnx", profile_id: "local_cpu_onnx_bge-m3", mode: "local", engine: "bge-m3" }),
    row("module_f_sfx", "F — SFX", true, ["local"], { type: "local_cpu_onnx", profile_id: "local_cpu_onnx_bge-m3", mode: "local", engine: "bge-m3" }),
  ];
  return {
    config_version: "abc123", pure_mode: overrides.pure ?? modules.filter((m) => m.optional).every((m) => !m.enabled),
    modules, breakers: {}, cloud_defaults: { provider: "openrouter", model: "anthropic/claude-3-5-sonnet" },
  };
}
