// DAG-02 — Fork & édition inline depuis le fil central (MessageBubble).
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, NODES, SESSION } from "./fixtures";

const created: string[] = [];

function register(id: string, parent: string, patch: Parameters<typeof makeNode>[2] = {}) {
  created.push(id);
  NODES[id] = makeNode(id, parent, patch);
  return { node: NODES[id], state: null };
}

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});

afterEach(() => {
  vi.restoreAllMocks();
  for (const id of created.splice(0)) delete NODES[id];
  delete NODES.p;
});

async function open(nodeId: string) {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode(nodeId));
}

describe("MessageBubble", () => {
  it("test_message_bubble_inline_edit_creates_sibling", async () => {
    const original = structuredClone(NODES.b);
    const editSibling = vi.spyOn(api, "editSibling").mockImplementation(async (nodeId, edits) =>
      register("b-edit", NODES[nodeId].parent_id!, { assistant_output: edits.assistant_output }),
    );
    await open("b");

    const bubble = screen.getByTestId("feed-node-b");
    await userEvent.click(within(bubble).getByRole("button", { name: "Modifier" }));
    fireEvent.change(within(bubble).getByLabelText("Modifier la narration"), { target: { value: "Peut-être… pour un prix." } });
    await userEvent.click(within(bubble).getByRole("button", { name: "Enregistrer en nœud frère" }));

    expect(editSibling).toHaveBeenCalledWith("b", { assistant_output: "Peut-être… pour un prix." });
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("b-edit"));
    expect(sessionStore.getState().lineage.map((n) => n.node_id)).toEqual(["root", "a", "b-edit"]); // frère de b
    expect(screen.getByTestId("feed-node-b-edit")).toHaveTextContent("Peut-être… pour un prix.");
    expect(screen.getByTestId("nav-node-b")).toBeInTheDocument(); // l'original reste dans l'arbre…
    expect(NODES.b).toEqual(original); // …et n'a jamais été modifié
  });

  it("test_replay_edited_input_runs_turn_from_parent", async () => {
    const executeTurn = vi.spyOn(api, "executeTurn").mockResolvedValue();
    await open("b");
    const bubble = screen.getByTestId("feed-node-b");
    await userEvent.click(within(bubble).getByRole("button", { name: "Modifier" }));
    fireEvent.change(within(bubble).getByLabelText("Modifier la saisie du joueur"), { target: { value: "Je pose une pièce d'or." } });
    await userEvent.click(within(bubble).getByRole("button", { name: "Rejouer avec cette saisie" }));
    expect(executeTurn).toHaveBeenCalledWith({ parent_node_id: "a", user_input: "Je pose une pièce d'or." }, expect.any(Function));
  });

  it("test_root_and_state_override_messages_are_not_editable", async () => {
    register("o", "a", { node_type: "state_override", assistant_output: "", user_raw_input: null });
    await open("o");
    for (const id of ["root", "o"]) {
      expect(within(screen.getByTestId(`feed-node-${id}`)).queryByRole("button", { name: "Modifier" })).toBeNull();
    }
    expect(within(screen.getByTestId("feed-node-a")).getByRole("button", { name: "Modifier" })).toBeInTheDocument();
  });

  it("test_fork_here_creates_labeled_branch_and_is_locked_when_pending", async () => {
    const forkNode = vi.spyOn(api, "forkNode").mockImplementation(async (nodeId, label) =>
      register("fork-1", nodeId, { node_type: "state_override", assistant_output: "", user_raw_input: null,
                                    branch_label: label, xray_metadata: { fork: { source_node_id: nodeId } } }),
    );
    await open("b");
    const bubble = screen.getByTestId("feed-node-a");
    await userEvent.click(within(bubble).getByRole("button", { name: "Fork ici" }));
    await userEvent.type(within(bubble).getByLabelText("Nom de la nouvelle branche"), "Test_Trahison");
    await userEvent.click(within(bubble).getByRole("button", { name: "Créer la branche" }));

    expect(forkNode).toHaveBeenCalledWith("a", "Test_Trahison");
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("fork-1"));
    expect(screen.getByTestId("feed-node-fork-1")).toHaveTextContent("Nouvelle branche « Test_Trahison »");

    // Nœud pending : Fork verrouillé.
    NODES.p = makeNode("p", "a", { sidecar_status: "pending" });
    await act(() => sessionStore.getState().selectNode("p"));
    const lockedButton = within(screen.getByTestId("feed-node-p")).getByRole("button", { name: "🔒 Fork ici" });
    expect(lockedButton).toBeDisabled();
  });
});
