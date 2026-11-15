// MOD-A2 (UI) — PromptPackageModal : export + copie en un clic, import avec erreurs par clé exacte.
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

async function openHandoff() {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode("a"));
  await userEvent.click(screen.getByRole("button", { name: "Hand-off" }));
  return screen.getByRole("dialog", { name: "Hand-off SOTA" });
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
});
