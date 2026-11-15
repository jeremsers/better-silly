// MVP-02 (UI) — Gestionnaire de campagnes : export .zip de la session courante, import validé et ouverture.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { ApiError, api } from "../api/client";
import type { CampaignImport, Session } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { mockBackend } from "./fixtures";

const SESSION: Session = { id: "s1", title: "Les Égouts", root_node_id: "root", created_at: "2026-11-15", routing_config: {} };
const IMPORTED: CampaignImport = {
  session: { ...SESSION, id: "s2", title: "Les Égouts (import 2)" },
  renamed_from: "Les Égouts", source_session_id: "s1", source_app_version: "1.0.0-MVP",
  counts: { entities: 2, nodes: 6, node_states: 6, meta_pins: 2, memories: 2, assets: 4 },
  id_map: { s1: "s2" },
};

beforeEach(() => {
  resetSessionStore();
  mockBackend();
  vi.spyOn(api, "listSessions").mockResolvedValue([SESSION]);
  URL.createObjectURL = vi.fn(() => "blob:campagne");
  URL.revokeObjectURL = vi.fn();
});
afterEach(() => vi.restoreAllMocks());

async function openManager() {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await userEvent.click(screen.getByRole("button", { name: "💾 Campagnes" }));
  return screen.getByRole("dialog", { name: "Gestionnaire de campagnes" });
}

describe("CampaignManagerModal", () => {
  it("test_campaign_manager_exports_and_imports", async () => {
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    const exportSession = vi.spyOn(api, "exportSession").mockResolvedValue({
      blob: new Blob([new Uint8Array(4096)], { type: "application/zip" }), filename: "Les_Egouts_2026-11-15.zip" });
    const importSession = vi.spyOn(api, "importSession").mockResolvedValue(IMPORTED);
    const dialog = await openManager();

    await userEvent.click(within(dialog).getByRole("button", { name: "Exporter « Les Égouts » (.zip)" }));
    expect(exportSession).toHaveBeenCalledWith("s1");
    expect(click).toHaveBeenCalled();
    expect(await within(dialog).findByRole("status")).toHaveTextContent("Archive téléchargée : Les_Egouts_2026-11-15.zip (4 Ko)");

    const archive = new File([new Uint8Array([80, 75, 3, 4])], "Les_Egouts.zip", { type: "application/zip" });
    await userEvent.upload(within(dialog).getByLabelText("Archive de campagne"), archive);
    await userEvent.click(within(dialog).getByRole("button", { name: "Importer" }));
    expect(importSession).toHaveBeenCalledWith(archive);
    const summary = await within(dialog).findByTestId("campaign-imported");
    expect(summary).toHaveTextContent("Session « Les Égouts (import 2) » importée et ouverte.");
    expect(summary).toHaveTextContent("« Les Égouts » renommée");
    expect(summary).toHaveTextContent("6 nœuds · 2 entités · 2 méta-pins · 2 souvenirs · 4 assets");
    // La session importée est ajoutée à la liste et devient la session active.
    await waitFor(() => expect(sessionStore.getState().sessionId).toBe("s2"));
    expect(sessionStore.getState().sessions.map((s) => s.id)).toEqual(["s2", "s1"]);
  });

  it("test_campaign_manager_reports_rejected_archive", async () => {
    vi.spyOn(api, "importSession").mockRejectedValue(new ApiError(422, { detail: {
      code: "SCHEMA_INCOMPATIBLE", message: "SQLite schema v99 is newer than this engine (v3)" } }));
    vi.spyOn(api, "exportSession").mockRejectedValue(new ApiError(409, { detail: {
      code: "SIDECAR_PENDING", message: "a sidecar is still writing node state: export once it has committed" } }));
    const dialog = await openManager();
    await userEvent.click(within(dialog).getByRole("button", { name: /Exporter/ }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("SIDECAR_PENDING — a sidecar is still writing");
    await userEvent.upload(within(dialog).getByLabelText("Archive de campagne"), new File(["x"], "bad.zip"));
    await userEvent.click(within(dialog).getByRole("button", { name: "Importer" }));
    await waitFor(() => expect(within(dialog).getByRole("alert")).toHaveTextContent("SCHEMA_INCOMPATIBLE — SQLite schema v99"));
    expect(sessionStore.getState().sessionId).toBe("s1");
    await userEvent.click(within(dialog).getByRole("button", { name: "Fermer" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});
