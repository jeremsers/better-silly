// MOD-A1 (UI) — EntityEditorModal : isolation des sections, validation des agendas, soft delete, introduction.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { Entity } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, NODES, SESSION } from "./fixtures";

const VALER: Entity = {
  id: "e-valer", session_id: "s1", name: "Capitaine Valer",
  invariants: { core_traits: ["Rigide"] }, initial_state: { location: "Poste_de_Garde" },
  initial_agendas: { agenda_arrestation: { objective: "Arrêter le joueur", target: "Joueur", progress: 0.2,
                                           threshold: 0.8, triggered: false } },
  sprite_manifest: null, deleted_at: null,
};

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});
afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.intro;
});

async function openEditor(entities: Entity[] = []) {
  vi.spyOn(api, "listEntities").mockResolvedValue(entities);
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode("a"));
  await userEvent.click(screen.getByRole("button", { name: "Entités" }));
  return screen.getByRole("dialog", { name: "Éditeur d'entités" });
}

describe("EntityEditorModal", () => {
  it("test_entity_editor_isolates_sections_and_validates_agendas", async () => {
    const create = vi.spyOn(api, "createEntity").mockImplementation(async (_sid, entity) => {
      NODES.intro = makeNode("intro", "a", { node_type: "state_override", assistant_output: "", user_raw_input: null });
      return { entity: { ...VALER, ...entity, id: "e-new" } as Entity, node: NODES.intro, state: null };
    });
    const dialog = await openEditor();
    // Trois sections isolées.
    for (const name of ["Invariants", "Variables mutables initiales", "Agendas cachés"]) {
      expect(within(dialog).getByRole("region", { name })).toBeInTheDocument();
    }
    const submit = within(dialog).getByRole("button", { name: "Créer l'entité" });
    expect(submit).toBeDisabled(); // nom obligatoire

    await userEvent.type(within(dialog).getByLabelText("Nom"), "Capitaine Valer");
    fireEvent.change(within(dialog).getByLabelText("Invariants (JSON)"), { target: { value: '{"core_traits": ["Rigide"]}' } });
    fireEvent.change(within(dialog).getByLabelText("Variables mutables (JSON)"), { target: { value: '{"inventaire": ["torche"]}' } });
    expect(within(dialog).getByRole("alert")).toHaveTextContent("tableaux interdits (initial_state.inventaire)");
    fireEvent.change(within(dialog).getByLabelText("Variables mutables (JSON)"), { target: { value: '{"location": "Poste_de_Garde"}' } });

    await userEvent.click(within(dialog).getByRole("button", { name: "+ Agenda" }));
    const agenda = within(dialog).getByTestId("agenda-0");
    await userEvent.clear(within(agenda).getByLabelText("Identifiant de l'agenda"));
    await userEvent.type(within(agenda).getByLabelText("Identifiant de l'agenda"), "agenda_arrestation");
    await userEvent.type(within(agenda).getByLabelText("Objectif"), "Arrêter le joueur");
    fireEvent.change(within(agenda).getByLabelText("Seuil d'activation"), { target: { value: "1.5" } });
    expect(within(dialog).getByRole("alert")).toHaveTextContent("le seuil doit être entre 0 et 1");
    expect(submit).toBeDisabled();
    fireEvent.change(within(agenda).getByLabelText("Seuil d'activation"), { target: { value: "0.7" } });
    fireEvent.change(within(agenda).getByLabelText("Jauge de progression"), { target: { value: "0.25" } });
    expect(within(dialog).queryByRole("alert")).not.toBeInTheDocument();

    await userEvent.click(submit);
    expect(create).toHaveBeenCalledWith("s1", {
      name: "Capitaine Valer",
      invariants: { core_traits: ["Rigide"] },
      initial_state: { location: "Poste_de_Garde" },
      initial_agendas: { agenda_arrestation: { objective: "Arrêter le joueur", target: null, progress: 0.25, threshold: 0.7 } },
    }, "a"); // introduit depuis le nœud actif
    expect(await within(dialog).findByRole("status")).toHaveTextContent("introduite dans la scène");
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("intro"));
  });

  it("test_entity_editor_soft_delete_and_update", async () => {
    const update = vi.spyOn(api, "updateEntity").mockImplementation(async (id, patch) => ({ ...VALER, ...patch, id } as Entity));
    const remove = vi.spyOn(api, "deleteEntity").mockResolvedValue({ entity_id: "e-valer", deleted: "soft" });
    const dialog = await openEditor([VALER]);
    await userEvent.click(within(dialog).getByRole("button", { name: "Capitaine Valer" }));
    const agenda = within(dialog).getByTestId("agenda-0");
    expect(within(agenda).getByLabelText("Objectif")).toHaveValue("Arrêter le joueur");
    fireEvent.change(within(agenda).getByLabelText("Jauge de progression"), { target: { value: "0.6" } });
    await userEvent.click(within(dialog).getByRole("button", { name: "Enregistrer" }));
    expect(update).toHaveBeenCalledWith("e-valer", expect.objectContaining({
      initial_agendas: { agenda_arrestation: { objective: "Arrêter le joueur", target: "Joueur", progress: 0.6, threshold: 0.8 } },
    }));
    expect(await within(dialog).findByRole("status")).toHaveTextContent("prochaines introductions");

    await userEvent.click(within(dialog).getByRole("button", { name: "Supprimer" }));
    expect(remove).toHaveBeenCalledWith("e-valer");
    expect(await within(dialog).findByRole("status")).toHaveTextContent("archivée (soft delete)");
  });
});
