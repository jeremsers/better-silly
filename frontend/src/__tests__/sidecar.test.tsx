// MOD-E1 (UI) — nœud `pending` relu jusqu'à la fin du Sidecar ; résumé du Sidecar dans l'X-Ray.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { resetSessionStore, sessionStore, setPendingPollMs } from "../store/sessionStore";
import { makeNode, makeState, makeWorld, mockBackend, NODES, SESSION, STATES } from "./fixtures";

beforeEach(() => {
  resetSessionStore();
  setPendingPollMs(20);
});

afterEach(() => {
  vi.restoreAllMocks();
  setPendingPollMs(1000);
  delete NODES.p;
  delete STATES.p;
});

describe("Sidecar (UI)", () => {
  it("test_pending_node_is_polled_until_sidecar_commits", async () => {
    NODES.p = makeNode("p", "a", { sidecar_status: "pending", assistant_output: "Julien recule." });
    const backend = mockBackend();
    backend.getNode.mockImplementation(async (id) => ({
      node: NODES[id],
      state: NODES[id].sidecar_status === "pending" ? null : (STATES[id] ?? makeState(id)),
    }));
    render(<App />);
    await act(() => sessionStore.getState().openSession(SESSION));
    await act(() => sessionStore.getState().selectNode("p"));

    expect(screen.getByRole("button", { name: "🔒 Multi-Roll" })).toBeDisabled();
    await userEvent.click(screen.getByRole("tab", { name: "World State" }));
    expect(screen.getByTestId("sidecar-summary")).toHaveTextContent("Sidecar en cours");

    // Le Sidecar termine côté serveur : l'UI le détecte par relecture et déverrouille les actions.
    const calls = backend.getNode.mock.calls.length;
    NODES.p = { ...NODES.p, sidecar_status: "committed" };
    STATES.p = {
      ...makeState("p", makeWorld("Taverne")),
      sidecar_metadata: {
        mode: "async", status: "committed", duration_ms: 840,
        world_updater: { patch: { entities: { "e-julien": { location: "Taverne" } } } },
        pacing: { directive: "Une cloche sonne au loin." },
      },
    };
    await waitFor(() => expect(sessionStore.getState().detail?.node.sidecar_status).toBe("committed"));
    expect(backend.getNode.mock.calls.length).toBeGreaterThan(calls);
    expect(backend.getTree).toHaveBeenCalled(); // l'arbre est rafraîchi (verrou levé)
    expect(screen.getByRole("button", { name: "Multi-Roll" })).toBeEnabled();
    const summary = screen.getByTestId("sidecar-summary");
    expect(summary).toHaveTextContent("état mis à jour");
    expect(summary).toHaveTextContent("Directeur de Tension → tour suivant : « Une cloche sonne au loin. »");
    expect(summary).toHaveTextContent("Patch RFC 7396 appliqué");

    // Plus de relecture une fois le nœud finalisé.
    const settled = backend.getNode.mock.calls.length;
    await new Promise((resolve) => setTimeout(resolve, 80));
    expect(backend.getNode.mock.calls.length).toBe(settled);
  });

  it("test_commit_racing_parallel_reads_does_not_leave_actions_locked", async () => {
    // Régression révélée par Playwright : le Sidecar commit entre la lecture de la lignée / de l'arbre (encore
    // `pending`) et celle du nœud (`committed`). Le détail fait foi : aucun verrou ne doit subsister.
    NODES.p = makeNode("p", "a", { sidecar_status: "pending", assistant_output: "Julien recule." });
    const backend = mockBackend();
    backend.getNode.mockImplementation(async (id) => ({
      node: { ...NODES[id], sidecar_status: "committed" }, state: STATES[id] ?? makeState(id),
    }));
    render(<App />);
    await act(() => sessionStore.getState().openSession(SESSION));
    await act(() => sessionStore.getState().selectNode("p", { refreshTree: true }));

    const state = sessionStore.getState();
    expect(state.lineage.at(-1)?.sidecar_status).toBe("committed");
    expect(state.tree.find((n) => n.node_id === "p")?.actions_locked).toBe(false);
    expect(screen.queryByTestId("actions-lock")).toBeNull();
    expect(screen.getByRole("button", { name: "Multi-Roll" })).toBeEnabled();
    expect(within(screen.getByTestId("feed-node-p")).getByRole("button", { name: "Fork ici" })).toBeEnabled();
  });

  it("test_failed_sidecar_is_reported_in_xray", async () => {
    NODES.p = makeNode("p", "a", { sidecar_status: "failed" });
    STATES.p = { ...makeState("p"), sidecar_metadata: { mode: "async", status: "failed",
      error: { code: "INVALID_PATCH", message: "world update failed schema validation" } } };
    mockBackend();
    render(<App />);
    await act(() => sessionStore.getState().selectNode("p"));
    await userEvent.click(screen.getByRole("tab", { name: "World State" }));
    const summary = screen.getByTestId("sidecar-summary");
    expect(summary).toHaveTextContent("échec — état T-1 cloné");
    expect(summary).toHaveTextContent("INVALID_PATCH : world update failed schema validation");
    expect(screen.getByRole("button", { name: "Multi-Roll" })).toBeEnabled(); // failed ≠ verrouillé
  });
});
