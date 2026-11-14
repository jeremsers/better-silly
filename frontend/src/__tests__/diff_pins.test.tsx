// DAG-04 — Comparateur de branches (BranchDiffModal) & méta-extraction (meta_pins).
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { MetaPin, NodeDiff } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { ENTITY, mockBackend, NODES, SESSION } from "./fixtures";

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});
afterEach(() => vi.restoreAllMocks());

async function open(nodeId: string) {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode(nodeId));
}

describe("BranchDiffModal", () => {
  it("test_branch_diff_modal_renders_nested_changes", async () => {
    const diff: NodeDiff = {
      node_a: "b", node_b: "c", common_ancestor_id: "root",
      world_state: [
        { path: ["entities", ENTITY, "relations", "PNJ_Julien", "mefiance"], op: "changed", before: 0.2, after: 0.85 },
        { path: ["entities", ENTITY, "inventaire", "torche"], op: "removed", before: { qty: 1 }, after: null },
        { path: ["scene", "meteo"], op: "added", before: null, after: "orage" },
      ],
      npc_agendas: [],
      summary: { added: 1, removed: 1, changed: 1 },
    };
    const diffNodes = vi.spyOn(api, "diffNodes").mockResolvedValue(diff);
    await open("b");

    await userEvent.click(screen.getByRole("button", { name: "Comparer…" }));
    const dialog = screen.getByRole("dialog", { name: "Comparateur de branches" });
    const select = within(dialog).getByLabelText(/Comparer le nœud actif/);
    expect(within(select).queryByRole("option", { name: /· b$/ })).toBeNull(); // pas de comparaison à soi-même
    await userEvent.selectOptions(select, "c");

    expect(diffNodes).toHaveBeenCalledWith("b", "c");
    expect(await within(dialog).findByTestId("diff-summary")).toHaveTextContent(
      "1 modification(s) · 1 ajout(s) · 1 suppression(s) · ancêtre commun root",
    );
    const rows = within(dialog).getAllByTestId("diff-change");
    expect(rows.map((r) => r.getAttribute("data-op"))).toEqual(["changed", "removed", "added"]);
    // Chemin lisible : l'identifiant d'entité est remplacé par son nom.
    expect(rows[0]).toHaveTextContent("entities › Julien › relations › PNJ_Julien › mefiance");
    expect(rows[0]).toHaveTextContent("- 0.2");
    expect(rows[0]).toHaveTextContent("+ 0.85");
    expect(rows[1]).toHaveTextContent('- {"qty":1}');
    expect(rows[1]).not.toHaveTextContent("+");
    expect(rows[2]).toHaveTextContent('+ "orage"');
    expect(within(dialog).getByText("Identique.")).toBeInTheDocument(); // agendas inchangés

    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

describe("Méta-pins", () => {
  const pin = (patch: Partial<MetaPin> = {}): MetaPin => ({
    id: "pin-1", session_id: "s1", source_node_id: "b", extracted_fact: NODES.b.assistant_output,
    is_active_in_prompt: true, ...patch,
  });

  it("test_pin_fact_from_message_and_toggle_injection", async () => {
    const create = vi.spyOn(api, "createMetaPin").mockImplementation(async (source, fact) =>
      pin({ source_node_id: source, extracted_fact: fact }));
    const update = vi.spyOn(api, "updateMetaPin").mockImplementation(async (id, patch) =>
      pin({ id, is_active_in_prompt: patch.is_active_in_prompt ?? true }));
    const remove = vi.spyOn(api, "deleteMetaPin").mockResolvedValue(null);
    await open("b");

    const bubble = screen.getByTestId("feed-node-b");
    await userEvent.click(within(bubble).getByRole("button", { name: "📌 Épingler" }));
    expect(create).toHaveBeenCalledWith("b", "Narration du nœud b"); // aucune sélection : toute la narration
    expect(within(bubble).getByRole("button", { name: "📌 Épinglé" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("tab", { name: "Méta-Pins (1)" }));
    const item = screen.getByTestId("meta-pin-pin-1");
    expect(item).toHaveTextContent("Narration du nœud b");
    await userEvent.click(within(item).getByRole("checkbox", { name: "Injecté dans le prompt" }));
    expect(update).toHaveBeenCalledWith("pin-1", { is_active_in_prompt: false });
    await waitFor(() => expect(screen.getByRole("tab", { name: "Méta-Pins (0)" })).toBeInTheDocument());
    expect(within(screen.getByTestId("meta-pin-pin-1")).getByRole("checkbox")).not.toBeChecked();

    await userEvent.click(within(screen.getByTestId("meta-pin-pin-1")).getByRole("button", { name: "Supprimer" }));
    expect(remove).toHaveBeenCalledWith("pin-1");
    await waitFor(() => expect(screen.queryByTestId("meta-pin-pin-1")).not.toBeInTheDocument());
  });

  it("test_pin_uses_text_selected_inside_the_message", async () => {
    const create = vi.spyOn(api, "createMetaPin").mockImplementation(async (source, fact) =>
      pin({ source_node_id: source, extracted_fact: fact }));
    await open("b");
    const bubble = screen.getByTestId("feed-node-b");
    const narration = within(bubble).getByText("Narration du nœud b");
    const range = document.createRange();
    range.setStart(narration.firstChild!, "Narration du ".length);
    range.setEnd(narration.firstChild!, "Narration du nœud".length);
    window.getSelection()!.removeAllRanges();
    window.getSelection()!.addRange(range);

    await userEvent.click(within(bubble).getByRole("button", { name: "📌 Épingler" }));
    expect(create).toHaveBeenCalledWith("b", "nœud");
  });

  it("test_meta_pins_loaded_with_session", async () => {
    vi.spyOn(api, "listMetaPins").mockResolvedValue([pin(), pin({ id: "pin-2", is_active_in_prompt: false })]);
    await open("a");
    expect(screen.getByRole("tab", { name: "Méta-Pins (1)" })).toBeInTheDocument(); // seuls les actifs comptent
  });
});
