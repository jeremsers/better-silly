// MOD-B1 (UI) — barre de saisie : prévisualisation éditable du Sublimateur, double texte envoyé, contournement.
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { Sublimation } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { mockBackend } from "./fixtures";

const RAW = "Je lui demande la clé en menaçant de brûler son magasin";
const PROSE = "Penché sur le comptoir, je lui demande la clé, menaçant de brûler son magasin.";

const sublimation = (patch: Partial<Sublimation> = {}): Sublimation => ({
  enabled: true, raw_input: RAW, sublimated_text: PROSE, intent_coverage: 1, missing_terms: [],
  intent_warning: false, error: null, ...patch,
});

beforeEach(() => {
  resetSessionStore();
  mockBackend();
});
afterEach(() => vi.restoreAllMocks());

async function typeRaw() {
  render(<App />);
  await act(() => sessionStore.getState().selectNode("a"));
  await userEvent.type(screen.getByLabelText("Action du joueur"), RAW);
}

describe("InputBar — Sublimateur", () => {
  it("test_input_bar_sublimation_preview_edit_and_send_both_texts", async () => {
    const sublimate = vi.spyOn(api, "sublimate").mockResolvedValue(sublimation());
    const executeTurn = vi.spyOn(api, "executeTurn").mockResolvedValue();
    await typeRaw();
    await userEvent.click(screen.getByRole("button", { name: "✨ Sublimer" }));
    expect(sublimate).toHaveBeenCalledWith("a", RAW);

    const preview = await screen.findByRole("region", { name: "Prévisualisation du Sublimateur" });
    expect(preview).toHaveTextContent(`Saisie brute : ${RAW}`);
    const editor = within(preview).getByLabelText("Version sublimée (éditable)");
    expect(editor).toHaveValue(PROSE);
    fireEvent.change(editor, { target: { value: `${PROSE} Mes doigts tremblent.` } }); // édition avant envoi
    await userEvent.click(within(preview).getByRole("button", { name: "Envoyer la version sublimée" }));

    expect(executeTurn).toHaveBeenCalledWith(
      { parent_node_id: "a", user_input: RAW, user_sublimated_text: `${PROSE} Mes doigts tremblent.` },
      expect.any(Function),
    );
    expect(screen.queryByRole("region", { name: "Prévisualisation du Sublimateur" })).not.toBeInTheDocument();
  });

  it("test_input_bar_sublimation_warns_on_intent_drift_and_allows_raw", async () => {
    vi.spyOn(api, "sublimate").mockResolvedValue(sublimation({
      sublimated_text: "Je contemple la pluie.", intent_coverage: 0, intent_warning: true,
      missing_terms: ["deman", "menac", "brule", "magas"],
    }));
    const executeTurn = vi.spyOn(api, "executeTurn").mockResolvedValue();
    await typeRaw();
    await userEvent.click(screen.getByRole("button", { name: "✨ Sublimer" }));
    const preview = await screen.findByRole("region", { name: "Prévisualisation du Sublimateur" });
    expect(within(preview).getByRole("alert")).toHaveTextContent("couverture 0 %");
    expect(within(preview).getByRole("alert")).toHaveTextContent("deman, menac, brule, magas");
    await userEvent.click(within(preview).getByRole("button", { name: "Envoyer la saisie brute" }));
    expect(executeTurn).toHaveBeenCalledWith({ parent_node_id: "a", user_input: RAW }, expect.any(Function));
  });

  it("test_input_bar_sublimator_disabled_bypass", async () => {
    vi.spyOn(api, "sublimate").mockResolvedValue(sublimation({ enabled: false, sublimated_text: null, intent_coverage: null }));
    const executeTurn = vi.spyOn(api, "executeTurn").mockResolvedValue();
    await typeRaw();
    await userEvent.click(screen.getByRole("button", { name: "✨ Sublimer" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Sublimateur désactivé");
    expect(screen.queryByRole("region", { name: "Prévisualisation du Sublimateur" })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Envoyer" }));
    expect(executeTurn).toHaveBeenCalledWith({ parent_node_id: "a", user_input: RAW }, expect.any(Function));
  });
});
