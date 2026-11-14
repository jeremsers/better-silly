// UI-01 — Layout principal 3 colonnes & synchronisation atomique sur activeNodeId.
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api, parseSseFrames } from "../api/client";
import type { TurnEvent } from "../api/types";
import { Layout3Col } from "../components/Layout3Col";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, NODES } from "./fixtures";

const panels = () => ["nav-panel", "feed-panel", "xray-panel"].map((id) => screen.getByTestId(id));
const activeIds = () => panels().map((panel) => panel.getAttribute("data-active-node"));

beforeEach(() => resetSessionStore());
afterEach(() => vi.restoreAllMocks());

describe("Layout3Col", () => {
  it("test_layout3col_renders_three_fixed_columns", () => {
    render(<Layout3Col left={<p>DAG</p>} center={<p>Fil</p>} right={<p>X-Ray</p>} />);

    const root = screen.getByTestId("layout-root");
    expect(root).toHaveClass("h-screen", "overflow-hidden"); // 100vh, aucun scroll global
    const columns = ["col-left", "col-center", "col-right"].map((id) => screen.getByTestId(id));
    expect(columns.map((c) => c.textContent)).toEqual(["DAG", "Fil", "X-Ray"]);
    for (const column of columns) expect(column).toHaveClass("min-h-0", "overflow-hidden", "lg:flex");
    expect(screen.getByRole("complementary", { name: "Navigation & DAG" })).toBe(columns[0]);
    expect(screen.getByRole("main", { name: "Flux narratif" })).toBe(columns[1]);
    expect(screen.getByRole("complementary", { name: "Inspecteur X-Ray" })).toBe(columns[2]);
  });

  it("test_layout3col_switches_visible_panel_on_narrow_screens", async () => {
    render(<Layout3Col left={<p>DAG</p>} center={<p>Fil</p>} right={<p>X-Ray</p>} />);
    expect(screen.getByTestId("col-center")).toHaveClass("flex");
    expect(screen.getByTestId("col-right")).toHaveClass("hidden");

    await userEvent.click(screen.getByRole("button", { name: "X-Ray" }));
    expect(screen.getByTestId("col-right")).toHaveClass("flex");
    expect(screen.getByTestId("col-center")).toHaveClass("hidden");
    expect(screen.getByRole("button", { name: "X-Ray" })).toHaveAttribute("aria-pressed", "true");
  });
});

describe("sessionStore / activeNodeId", () => {
  it("test_store_active_node_change_syncs_all_panels", async () => {
    mockBackend({ b: 30 });
    render(<App />);

    // Chaque état publié par le store est cohérent : DAG, fil et X-Ray désignent le même nœud.
    const snapshots: (string | null)[][] = [];
    const unsubscribe = sessionStore.subscribe((s) =>
      snapshots.push([s.activeNodeId, s.lineage.at(-1)?.node_id ?? null, s.detail?.node.node_id ?? null]),
    );

    await act(() => sessionStore.getState().selectNode("a"));
    expect(activeIds()).toEqual(["a", "a", "a"]);
    expect(screen.getByTestId("nav-node-a")).toHaveAttribute("aria-current", "true");
    expect(screen.getByTestId("feed-node-a")).toHaveAttribute("aria-current", "true");
    expect(screen.getByTestId("feed-node-root")).toBeInTheDocument(); // fil jusqu'à la racine
    expect(screen.queryByTestId("feed-node-c")).not.toBeInTheDocument(); // branche sœur exclue

    // Sélection lente de b : tant que les données ne sont pas là, aucun panneau ne bascule.
    let pending!: Promise<void>;
    act(() => {
      pending = sessionStore.getState().selectNode("b");
    });
    expect(activeIds()).toEqual(["a", "a", "a"]);
    await act(() => pending);
    expect(activeIds()).toEqual(["b", "b", "b"]);
    expect(screen.getByTestId("nav-node-a")).not.toHaveAttribute("aria-current");

    // Navigation par clic dans le fil.
    await userEvent.click(screen.getByTestId("feed-node-root"));
    await waitFor(() => expect(activeIds()).toEqual(["root", "root", "root"]));
    expect(screen.getByTestId("nav-node-c")).toBeInTheDocument(); // suites de la racine listées

    unsubscribe();
    const settled = snapshots.filter(([active]) => active !== null);
    expect(settled.length).toBeGreaterThan(0);
    for (const [active, lineageTip, xray] of settled) {
      expect(lineageTip).toBe(active);
      expect(xray).toBe(active);
    }
  });

  it("test_store_ignores_stale_selection", async () => {
    mockBackend({ a: 40, b: 0 });
    const slow = sessionStore.getState().selectNode("a");
    const fast = sessionStore.getState().selectNode("b");
    await Promise.all([slow, fast]);
    const state = sessionStore.getState();
    expect([state.activeNodeId, state.lineage.at(-1)?.node_id, state.detail?.node.node_id]).toEqual(["b", "b", "b"]);
  });

  it("test_submit_turn_streams_live_events_then_selects_committed_node", async () => {
    mockBackend();
    NODES.d = makeNode("d", "a", { assistant_output: "Julien : « Jamais. »" });
    const script: TurnEvent[] = [
      { event: "turn_started", data: { node_type: "turn" } },
      { event: "text_chunk", data: { kind: "narration", text: "Brouillon rejeté", attempt: 0 } },
      { event: "critic_verdict", data: { pass: false, attempt: 0 } },
      { event: "correction_applied", data: { attempt: 1, notice: "Correction de cohérence appliquée" } },
      { event: "text_chunk", data: { kind: "dialogue", char: "Julien", text: "Jamais.", attempt: 1 } },
    ];
    let release!: () => void;
    const gate = new Promise<void>((resolve) => (release = resolve));
    vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
      script.forEach(onEvent);
      await gate;
      onEvent({ event: "critic_verdict", data: { pass: true, attempt: 1 } });
      onEvent({ event: "turn_committed", data: { node: { node_id: "d" } } });
    });
    render(<App />);
    await act(() => sessionStore.getState().selectNode("a"));

    await userEvent.type(screen.getByLabelText("Action du joueur"), "Je demande la clé.{Enter}");
    const live = await screen.findByTestId("live-turn");
    expect(live).toHaveTextContent("Correction de cohérence appliquée");
    expect(live).toHaveTextContent("Julien : « Jamais. »");
    expect(live).not.toHaveTextContent("Brouillon rejeté"); // brouillon remplacé à l'écran
    expect(live).toHaveTextContent("Audit Critic en cours…");
    expect(api.executeTurn).toHaveBeenCalledWith(
      { parent_node_id: "a", user_input: "Je demande la clé." }, expect.any(Function),
    );

    await act(async () => release());
    await waitFor(() => expect(activeIds()).toEqual(["d", "d", "d"]));
    expect(screen.queryByTestId("live-turn")).not.toBeInTheDocument();
    delete NODES.d;
  });
});

describe("parseSseFrames", () => {
  it("test_parse_sse_frames_keeps_incomplete_tail", () => {
    const { events, rest } = parseSseFrames(
      'id: 1\nevent: text_chunk\ndata: {"text": "a"}\n\nid: 2\nevent: stage_cue\ndata: {"ch',
    );
    expect(events).toEqual([{ event: "text_chunk", data: { text: "a" } }]);
    expect(rest).toBe('id: 2\nevent: stage_cue\ndata: {"ch');
  });
});
