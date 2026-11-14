// DAG-01 — Vue arborescente du DAG : rendu, Quick-Load, zoom/pan/recentrage, verrou Fork/Multi-Roll.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { TreeNode } from "../api/types";
import { DagTreeView } from "../components/dag/DagTreeView";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { layoutTree } from "../utils/treeLayout";
import { makeNode, mockBackend, NODES, SESSION } from "./fixtures";

function bigTree(count: number): TreeNode[] {
  // Lignée principale de 50 tours + 2 branches latérales par tour.
  const nodes: TreeNode[] = [];
  const add = (id: string, parent: string | null) =>
    nodes.push({ node_id: id, parent_id: parent, node_type: "turn", branch_label: null, sidecar_status: "committed",
                 created_at: "", excerpt: `nœud ${id}`, actions_locked: false });
  add("n0", null);
  for (let i = 1; nodes.length < count; i++) {
    add(`n${i}`, `n${i - 1}`);
    if (nodes.length < count) add(`b${i}a`, `n${i - 1}`);
    if (nodes.length < count) add(`b${i}b`, `n${i - 1}`);
  }
  return nodes;
}

const transformOf = () => screen.getByTestId("dag-transform").getAttribute("transform")!;
const parseTransform = (t: string) => {
  const [, x, y, k] = /translate\(([-\d.e]+),([-\d.e]+)\) scale\(([-\d.e]+)\)/.exec(t)!.map(Number);
  return { x, y, k };
};

beforeEach(() => resetSessionStore());
afterEach(() => vi.restoreAllMocks());

describe("DagTreeView", () => {
  it("test_dag_tree_renders_large_tree_and_highlights_active_lineage", () => {
    const nodes = bigTree(150);
    const lineage = new Set(["n0", "n1", "n2", "n3"]);
    render(<DagTreeView nodes={nodes} activeNodeId="n3" lineageIds={lineage} onSelect={() => undefined} />);

    expect(document.querySelectorAll('[data-testid^="nav-node-"]')).toHaveLength(150);
    expect(screen.getByRole("tree")).toHaveAccessibleName("DAG de la session (150 nœuds)");
    const highlighted = [...document.querySelectorAll('[data-lineage="true"]')].map((el) => el.getAttribute("data-testid"));
    expect(highlighted).toEqual(["nav-node-n0", "nav-node-n1", "nav-node-n2", "nav-node-n3"]);
    expect(screen.getByTestId("nav-node-n3")).toHaveAttribute("aria-current", "true");
    expect(screen.getByTestId("nav-node-b2a")).not.toHaveAttribute("data-lineage");

    // Disposition : parents centrés au-dessus de leurs enfants, profondeur = génération.
    const layout = layoutTree(nodes);
    const kids = nodes.filter((n) => n.parent_id === "n1").map((n) => layout.positions.get(n.node_id)!.x);
    expect(layout.positions.get("n1")!.x).toBeCloseTo((Math.min(...kids) + Math.max(...kids)) / 2);
    expect(layout.positions.get("n2")!.y - layout.positions.get("n1")!.y).toBe(56);
  });

  it("test_dag_tree_layout_handles_deep_lineage_without_recursion", () => {
    const deep: TreeNode[] = Array.from({ length: 20_000 }, (_, i) => ({
      node_id: `d${i}`, parent_id: i ? `d${i - 1}` : null, node_type: "turn", branch_label: null,
      sidecar_status: "committed", created_at: "", excerpt: "", actions_locked: false,
    }));
    const layout = layoutTree(deep);
    expect(layout.positions.size).toBe(20_000);
    expect(layout.positions.get("d19999")!.y).toBe(24 + 19_999 * 56);
  });

  it("test_dag_tree_zoom_pan_and_recenter_on_active_node", async () => {
    const nodes = bigTree(30);
    const { rerender } = render(
      <DagTreeView nodes={nodes} activeNodeId="n0" lineageIds={new Set(["n0"])} onSelect={() => undefined} />,
    );
    const layout = layoutTree(nodes);
    const centerOn = (id: string, k = 1) => {
      const p = layout.positions.get(id)!;
      return { x: 140 - p.x * k, y: 240 - p.y * k, k }; // viewport jsdom : 280 × 480 (repli)
    };
    expect(parseTransform(transformOf())).toEqual(centerOn("n0"));

    const viewport = screen.getByTestId("dag-viewport");
    fireEvent.wheel(viewport, { deltaY: -200, clientX: 140, clientY: 240 });
    expect(parseTransform(transformOf()).k).toBeGreaterThan(1); // zoom avant autour du curseur

    const before = parseTransform(transformOf());
    fireEvent.pointerDown(viewport, { clientX: 100, clientY: 100 });
    fireEvent.pointerMove(viewport, { clientX: 150, clientY: 130 });
    fireEvent.pointerUp(viewport);
    const after = parseTransform(transformOf());
    expect([after.x - before.x, after.y - before.y]).toEqual([50, 30]); // pan

    // Changement de nœud actif : recentrage automatique (au zoom courant).
    rerender(<DagTreeView nodes={nodes} activeNodeId="n9" lineageIds={new Set(["n9"])} onSelect={() => undefined} />);
    const recentered = parseTransform(transformOf());
    const expected = centerOn("n9", recentered.k);
    expect(recentered.x).toBeCloseTo(expected.x);
    expect(recentered.y).toBeCloseTo(expected.y);

    await userEvent.click(screen.getByRole("button", { name: "Zoom arrière" }));
    expect(parseTransform(transformOf()).k).toBeLessThan(recentered.k);
  });
});

describe("Navigation DAG dans l'application", () => {
  it("test_dag_tree_quick_load_on_click", async () => {
    const backend = mockBackend();
    render(<App />);
    await act(() => sessionStore.getState().openSession(SESSION));

    expect(backend.getTree).toHaveBeenCalledWith("s1");
    for (const id of ["root", "a", "b", "c"]) expect(screen.getByTestId(`nav-node-${id}`)).toBeInTheDocument();

    // Quick-Load : un clic sur un nœud de la branche sœur charge sa lignée dans les trois colonnes.
    await userEvent.click(screen.getByTestId("nav-node-b"));
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("b"));
    expect(screen.getByTestId("nav-node-b")).toHaveAttribute("aria-current", "true");
    expect(["root", "a", "b"].map((id) => screen.getByTestId(`nav-node-${id}`).getAttribute("data-lineage")))
      .toEqual(["true", "true", "true"]);
    expect(screen.getByTestId("nav-node-c")).not.toHaveAttribute("data-lineage");
    expect(screen.getByTestId("feed-node-b")).toBeInTheDocument();
    expect(screen.getByTestId("xray-panel")).toHaveAttribute("data-active-node", "b");

    screen.getByTestId("nav-node-c").focus();
    await userEvent.keyboard("{Enter}");
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("c"));
  });

  it("test_dag_tree_locks_actions_for_pending_node", async () => {
    NODES.p = makeNode("p", "a", { sidecar_status: "pending", assistant_output: "" });
    try {
      mockBackend();
      render(<App />);
      await act(() => sessionStore.getState().openSession(SESSION));
      expect(screen.getByTestId("nav-node-p")).toHaveAttribute("data-locked", "true");
      expect(screen.getByTestId("nav-node-a")).not.toHaveAttribute("data-locked");
      expect(screen.queryByTestId("actions-lock")).not.toBeInTheDocument();

      await userEvent.click(screen.getByTestId("nav-node-p"));
      expect(await screen.findByTestId("actions-lock")).toHaveTextContent("Fork et Multi-Roll verrouillés");
    } finally {
      delete NODES.p;
    }
  });
});
