// MOD-A2 (UI) — PromptPackageModal : export + copie en un clic, import avec erreurs par clé exacte.
// EXT-02 (M9) — onglet par défaut « Forger avec l'IA (Interne) » : pitch, prévisualisation éditable, injection.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api, ApiError } from "../api/client";
import type { Entity } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, NODES, SESSION } from "./fixtures";

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});
afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.intro;
});

async function openModal() {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode("a"));
  await userEvent.click(screen.getByRole("button", { name: "Hand-off" }));
  return screen.getByRole("dialog", { name: "Hand-off SOTA" });
}

/** M9 : la forge interne est l'onglet par défaut ; le Hand-off externe reste à un clic. */
async function openHandoff() {
  const dialog = await openModal();
  await userEvent.click(within(dialog).getByRole("tab", { name: "Import / Export JSON (Hand-off externe)" }));
  return dialog;
}

describe("PromptPackageModal", () => {
  it("test_prompt_package_export_and_one_click_copy", async () => {
    const exportPackage = vi.spyOn(api, "exportPromptPackage").mockResolvedValue({
      schema_version: "1.6", schema: { title: "EntityPackage" },
      package_text: "# Prompt-Package — Forge d'entité\n```json\n{\"title\": \"EntityPackage\"}\n```",
    });
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    const dialog = await openHandoff();

    const generate = within(dialog).getByRole("button", { name: "Générer le Prompt-Package" });
    expect(generate).toBeDisabled();
    await userEvent.type(within(dialog).getByLabelText("Graine"), "Un capitaine endetté");
    await userEvent.click(generate);
    expect(exportPackage).toHaveBeenCalledWith("s1", "Un capitaine endetté", "a"); // contexte du nœud actif
    expect(await within(dialog).findByTestId("package-text")).toHaveTextContent("EntityPackage");

    await userEvent.click(within(dialog).getByRole("button", { name: "Copier" }));
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining("# Prompt-Package"));
    expect(within(dialog).getByRole("button", { name: "Copié ✓" })).toBeInTheDocument();
  });

  it("test_prompt_package_import_reports_exact_key_then_succeeds", async () => {
    const importPackage = vi.spyOn(api, "importPromptPackage")
      .mockRejectedValueOnce(new ApiError(422, { detail: { code: "HANDOFF_INVALID", message: "1 invalid field(s)",
        errors: [{ key: "hidden_agendas.0.trigger_threshold", message: "Input should be less than or equal to 1" }] } }))
      .mockImplementationOnce(async () => {
        NODES.intro = makeNode("intro", "a", { node_type: "state_override", assistant_output: "", user_raw_input: null });
        return { entity: { name: "Capitaine Valer" } as Entity, node: NODES.intro };
      });
    const dialog = await openHandoff();
    await userEvent.click(within(dialog).getByRole("tab", { name: "Importer la réponse" }));
    const chatty = 'Voici la fiche :\n```json\n{"schema_version": "1.6"}\n```';
    fireEvent.change(within(dialog).getByLabelText("Réponse de l'agent"), { target: { value: chatty } });
    await userEvent.click(within(dialog).getByRole("button", { name: "Valider et importer" }));

    const alert = await within(dialog).findByRole("alert");
    expect(alert).toHaveTextContent("hidden_agendas.0.trigger_threshold : Input should be less than or equal to 1");
    expect(importPackage).toHaveBeenLastCalledWith("s1", chatty, { introduceAtNodeId: "a" });

    await userEvent.click(within(dialog).getByRole("button", { name: "Valider et importer" }));
    expect(await within(dialog).findByRole("status")).toHaveTextContent(
      "Entité « Capitaine Valer » importée et introduite dans la scène.");
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("intro"));
  });

  it("test_entity_forge_tab_is_default_previews_edits_and_injects", async () => {
    const pkg = {
      world_state: { ville: { nom: "Port-Brume" } },
      entities: [{ name: "Aldric", appearance: "Capitaine", traits: ["Intègre", "Endetté"], initial_state: { humeur: "tendue" },
                   hidden_agendas: [{ id: "rembourser", objective: "Rembourser la guilde", threshold: 0.7 }] }],
      opening_scene: "La cloche du port sonne minuit.",
    };
    const forge = vi.spyOn(api, "forgeEntities")
      .mockResolvedValueOnce({ package: pkg, entities: [], attempts: [{ pass: "architect", status: "rejected" },
                                                                    { pass: "repair", status: "accepted" }], applied: null })
      .mockImplementationOnce(async () => {
        NODES.forged = makeNode("forged", "a", { node_type: "state_override", assistant_output: "", user_raw_input: null });
        return { package: pkg, entities: [], attempts: [], applied: {
          entities: [{ id: "e-aldric", session_id: "s1", name: "Aldric Ier", invariants: {}, initial_state: {}, initial_agendas: {},
                       sprite_manifest: null, deleted_at: null }],
          node: NODES.forged, state: null as never } };
      });
    const dialog = await openModal();
    expect(within(dialog).getByRole("tab", { name: "Forger avec l'IA (Interne)" })).toHaveAttribute("aria-selected", "true");
    const button = within(dialog).getByRole("button", { name: "Forger" });
    expect(button).toBeDisabled();
    await userEvent.type(within(dialog).getByLabelText("Pitch"), "Un port pluvieux");
    fireEvent.change(within(dialog).getByLabelText("Nombre de PNJ"), { target: { value: "1" } });
    await userEvent.click(button);
    expect(forge).toHaveBeenCalledWith({ session_id: "s1", pitch: "Un port pluvieux", num_npcs: 1, tone: "" });
    const preview = await within(dialog).findByTestId("forge-preview");
    expect(preview).toHaveTextContent("Pack réparé automatiquement puis validé par le Critic de forge.");
    expect(within(preview).getAllByTestId("forge-npc")[0]).toHaveTextContent("Aldric");
    expect(preview).toHaveTextContent("La cloche du port sonne minuit.");

    // Édition avant injection : le JSON modifié est renvoyé tel quel (revalidé côté backend, sans appel LLM).
    const editor = within(dialog).getByLabelText("Pack forgé (JSON éditable)");
    fireEvent.change(editor, { target: { value: JSON.stringify({ ...pkg, entities: [{ ...pkg.entities[0], name: "Aldric Ier" }] }) } });
    expect(within(preview).getAllByTestId("forge-npc")[0]).toHaveTextContent("Aldric Ier");
    await userEvent.click(within(dialog).getByRole("button", { name: "Injecter dans la scène (nœud actif)" }));
    expect(forge).toHaveBeenLastCalledWith(expect.objectContaining({ session_id: "s1", apply_immediately: true, node_id: "a",
                                                                     package: expect.objectContaining({ opening_scene: pkg.opening_scene }) }));
    expect(await within(dialog).findByText("Entités injectées dans la scène : Aldric Ier.")).toBeInTheDocument();
    await waitFor(() => expect(sessionStore.getState().activeNodeId).toBe("forged"));
    delete NODES.forged;
  });

  it("test_entity_forge_reports_critic_errors_by_key", async () => {
    vi.spyOn(api, "forgeEntities").mockRejectedValue(new ApiError(422, {
      detail: { code: "FORGE_INVALID", message: "invalid", errors: [{ key: "entities.0.initial_state.inventaire",
                                                                     message: "tableau interdit dans initial_state (RFC 7396)" }] } }));
    const dialog = await openModal();
    await userEvent.type(within(dialog).getByLabelText("Pitch"), "Un port");
    await userEvent.click(within(dialog).getByRole("button", { name: "Forger" }));
    const alert = await within(dialog).findByRole("alert");
    expect(alert).toHaveTextContent("entities.0.initial_state.inventaire");
    expect(within(dialog).queryByTestId("forge-preview")).toBeNull();
  });
});
