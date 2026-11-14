import { vi } from "vitest";
import { api } from "../api/client";
import type { DagNode, NodeDetail, NodeState, WorldState } from "../api/types";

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
    listSessions: vi.spyOn(api, "listSessions").mockResolvedValue([]),
  };
}
