// DAG-03 — Multi-Roll : sélecteur carrousel des M variantes, choix de branche, verrou, erreurs.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api, ApiError } from "../api/client";
import type { MultiRollResult } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, NODES, SESSION } from "./fixtures";

let backend: ReturnType<typeof mockBackend>;

beforeEach(() => {
  resetSessionStore();
  backend = mockBackend();
});

afterEach(() => {
  vi.restoreAllMocks();
  for (const id of ["r1", "r2", "p"]) delete NODES[id];
});

async function open(nodeId: string) {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode(nodeId));
}

describe("MultiRollSelector", () => {
  it("test_multi_roll_selector_shows_m_candidates_and_explores_choice", async () => {
    NODES.r1 = makeNode("r1", "a", { assistant_output: "Julien hésite, puis refuse." });
    NODES.r2 = makeNode("r2", "a", { assistant_output: "Julien tend la clé en tremblant." });
    const result: MultiRollResult = {
      group_id: "g1", m: 3, dispatch: { id_slot: null, temperatures: [0.85, 1.05, 0.65] },
      nodes: [
        { node: NODES.r1, index: 0, temperature: 0.85, critic: { status: "pass", verdict: { pass: true, violations: [] } } },
        { node: NODES.r2, index: 2, temperature: 0.65, critic: { status: "fail", verdict: { pass: false, violations: ["OOC"] } } },
      ],
      failures: [{ index: 1, temperature: 1.05, error: { code: "HTTP_5XX" } }],
    };
    const multiRoll = vi.spyOn(api, "multiRoll").mockResolvedValue(result);
    await open("a");
    backend.getTree.mockClear();

    await userEvent.type(screen.getByLabelText("Action du joueur"), "Je demande la clé.");
    await userEvent.click(screen.getByRole("button", { name: "Multi-Roll" }));

    expect(multiRoll).toHaveBeenCalledWith({ parent_node_id: "a", user_input: "Je demande la clé." });
    const carousel = await screen.findByRole("region", { name: "Multi-Roll : 2 variantes" });
    expect(within(carousel).getByTestId("multi-roll-position")).toHaveTextContent("Variante 1 / 2 · T = 0.85");
    expect(within(carousel).getByTestId("multi-roll-candidate")).toHaveTextContent("Julien hésite, puis refuse.");
    expect(carousel).toHaveTextContent("1 variante(s) sur 3 ont échoué");
    expect(backend.getTree).toHaveBeenCalled(); // les M nœuds frères apparaissent dans l'arbre

    await userEvent.click(within(carousel).getByRole("button", { name: "Variante suivante" }));
    expect(within(carousel).getByTestId("multi-roll-position")).toHaveTextContent("Variante 2 / 2 · T = 0.65");
    expect(within(carousel).getByText("Critic : fail")).toBeInTheDocument();
    await userEvent.click(within(carousel).getByRole("button", { name: "Variante suivante" }));
    expect(within(carousel).getByTestId("multi-roll-position")).toHaveTextContent("Variante 1 / 2"); // bouclage

    await userEvent.click(within(carousel).getByRole("button", { name: "Variante précédente" }));
    await userEvent.click(within(carousel).getByRole("button", { name: "Explorer cette branche" }));
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("r2"));
    expect(screen.queryByTestId("multi-roll")).not.toBeInTheDocument();
    expect(screen.getByTestId("feed-node-r2")).toHaveTextContent("Julien tend la clé en tremblant.");
  });

  it("test_multi_roll_locked_when_active_node_pending", async () => {
    NODES.p = makeNode("p", "a", { sidecar_status: "pending" });
    const multiRoll = vi.spyOn(api, "multiRoll");
    await open("p");
    const button = screen.getByRole("button", { name: "🔒 Multi-Roll" });
    expect(button).toBeDisabled();
    expect(screen.getByRole("button", { name: "Envoyer" })).toBeDisabled();
    await userEvent.click(button);
    expect(multiRoll).not.toHaveBeenCalled();
  });

  it("test_multi_roll_reports_total_failure", async () => {
    vi.spyOn(api, "multiRoll").mockRejectedValue(
      new ApiError(502, { detail: { code: "ALL_ROLLS_FAILED", message: "all 2 rolls failed" } }),
    );
    await open("a");
    await userEvent.click(screen.getByRole("button", { name: "Multi-Roll" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Multi-Roll impossible : all 2 rolls failed");
    expect(sessionStore.getState().activeNodeId).toBe("a");
  });
});
