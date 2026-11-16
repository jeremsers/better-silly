// MM-04 (UI) — Pause & Forge : refus 409 explicite, suivi des étapes, scène rechargée après la forge.
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { ApiError, api } from "../api/client";
import type { Entity, ForgeJob, ForgeStatus } from "../api/types";
import { parseOutfits } from "../components/stage/ForgeModal";
import { decorFor } from "../components/stage/VisualNovelStage";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, makeState, mockBackend, NODES, STATES } from "./fixtures";

const JULIEN: Entity = {
  id: "e-julien", session_id: "s1", name: "Julien", invariants: { appearance: "1boy, merchant, apron" },
  initial_state: {}, initial_agendas: {}, sprite_manifest: null, deleted_at: null,
};
const STATUS: ForgeStatus = {
  comfyui: { available: true, version: "0.45.0" }, llama: { pid: 1, owned: true, relaunchable: true },
  running: false, expressions: ["neutre", "méfiant"],
};
const job = (status: ForgeJob["status"], steps: string[]): ForgeJob => ({
  job_id: "j1", session_id: "s1", status, error: null, results: { entities: {}, decors: {} },
  steps: steps.map((name) => ({ name, status: "done", detail: {}, duration_ms: 1200 })),
});

beforeEach(() => {
  resetSessionStore();
  mockBackend();
  NODES.f1 = makeNode("f1", "root", { xray_metadata: { events: [
    { event: "stage_cue", data: { char: "Julien", action: "enter", emotion: "méfiant" } }] } });
  STATES.f1 = { ...makeState("f1"), sidecar_metadata: { scene: { cue: "Boutique, crépuscule", node_id: "f1" } } };
  vi.spyOn(api, "listEntities").mockResolvedValue([JULIEN]);
  vi.spyOn(api, "forgeStatus").mockResolvedValue(STATUS);
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  delete NODES.f1;
  delete STATES.f1;
});

async function openForge() {
  render(<App />);
  act(() => sessionStore.setState({ sessionId: "s1" }));
  await act(() => sessionStore.getState().selectNode("f1"));
  await userEvent.click(await screen.findByRole("button", { name: /Pause & Forge/ }));
  await waitFor(() => expect(screen.getByTestId("forge-status")).toHaveTextContent("ComfyUI 0.45.0 disponible"));
}

describe("Pause & Forge", () => {
  it("test_forge_modal_reports_sidecar_conflict", async () => {
    vi.spyOn(api, "listDecors").mockResolvedValue({ decors: {} });
    const forge = vi.spyOn(api, "pauseAndForge").mockRejectedValue(new ApiError(409, { detail: {
      code: "SIDECAR_PENDING", message: "a sidecar is still writing node state: retry once it has committed" } }));
    await openForge();
    // Julien est en scène sans sprites : présélectionné, apparence reprise des invariants ; décor de la scène courante.
    expect(screen.getByLabelText("Apparence de Julien")).toHaveValue("1boy, merchant, apron");
    expect(screen.getByLabelText("Scène (new_scene_cue)")).toHaveValue("Boutique, crépuscule");
    await userEvent.click(screen.getByRole("button", { name: "Lancer la forge" }));
    expect(forge).toHaveBeenCalledWith({
      session_id: "s1",
      characters: [{ entity_id: "e-julien", appearance: "1boy, merchant, apron", outfits: {},
                     expressions: ["neutre", "méfiant", "agacé", "amusé", "surpris", "tendu", "hostile"] }],
      decors: [{ cue: "Boutique, crépuscule" }],
    });
    expect(await screen.findByRole("alert")).toHaveTextContent("still writing node state");
  });

  it("test_forge_modal_tracks_steps_and_refreshes_stage", async () => {
    const decors = vi.spyOn(api, "listDecors").mockResolvedValue({ decors: {} });
    vi.spyOn(api, "pauseAndForge").mockResolvedValue(job("running", ["stop_llm", "wait_vram"]));
    const poll = vi.spyOn(api, "forgeJob").mockResolvedValue(
      job("succeeded", ["stop_llm", "wait_vram", "decor:Boutique, crépuscule", "comfy_free", "relaunch_llm"]));
    await openForge();
    await userEvent.click(screen.getByLabelText("Julien"));  // décor seul
    decors.mockResolvedValue({ decors: { "boutique, crépuscule": { url: "/assets/files/s1/decors/b.png?v=j1" } } });
    await userEvent.click(screen.getByRole("button", { name: "Lancer la forge" }));
    expect(await screen.findByTestId("forge-steps")).toHaveTextContent("Arrêt de llama-server");
    await waitFor(() => expect(poll).toHaveBeenCalledWith("j1"), { timeout: 3000 });
    expect(await screen.findByRole("status")).toHaveTextContent("Assets générés");
    expect(screen.getByTestId("forge-steps")).toHaveTextContent("Décor — Boutique, crépuscule");
    expect(screen.getByTestId("forge-steps")).toHaveTextContent("Relance de llama-server");
    // La scène recharge les décors : celui du cue courant s'affiche en fond (correspondance insensible à la casse).
    await waitFor(() => expect(screen.getByTestId("stage-background"))
      .toHaveAttribute("src", "/api/assets/files/s1/decors/b.png?v=j1"));
  });

  it("test_forge_modal_bgm_section_submits_music_loop", async () => {
    vi.spyOn(api, "listDecors").mockResolvedValue({ decors: {} });
    vi.spyOn(api, "forgeStatus").mockResolvedValue({ ...STATUS, audio_checkpoint: "ace_step_v1_3.5b.safetensors" });
    const forge = vi.spyOn(api, "pauseAndForge").mockResolvedValue(
      job("running", ["stop_llm", "wait_vram", "bgm:Boutique, crépuscule"]));
    vi.spyOn(api, "forgeJob").mockResolvedValue(job("running", ["stop_llm"]));
    await openForge();
    await userEvent.click(screen.getByLabelText("Julien"));
    await userEvent.click(screen.getByLabelText("Générer le décor de la scène"));
    const section = screen.getByTestId("forge-bgm");
    expect(section).toHaveTextContent("Modèle : ace_step_v1_3.5b.safetensors");
    await userEvent.click(screen.getByLabelText("Forger une boucle musicale pour la scène"));
    expect(screen.getByLabelText("Scène de la musique")).toHaveValue("Boutique, crépuscule"); // scène active
    expect(screen.getByRole("button", { name: "Lancer la forge" })).toBeDisabled(); // tags requis
    await userEvent.type(screen.getByLabelText("Style musical"), "melancholic piano, soft rain");
    await userEvent.selectOptions(screen.getByLabelText("Durée de la boucle"), "45");
    await userEvent.selectOptions(screen.getByLabelText("Tension de la musique"), "tense");
    await userEvent.click(screen.getByRole("button", { name: "Lancer la forge" }));
    expect(forge).toHaveBeenCalledWith({
      session_id: "s1", characters: [], decors: [],
      bgm: { cue: "Boutique, crépuscule", prompt_tags: "melancholic piano, soft rain", duration_s: 45,
             tension_range: [0.35, 0.75] },
    });
    expect(await screen.findByTestId("forge-steps")).toHaveTextContent("Musique — Boutique, crépuscule");
  });

  it("test_forge_modal_bgm_unavailable_without_audio_model", async () => {
    vi.spyOn(api, "listDecors").mockResolvedValue({ decors: {} });
    vi.spyOn(api, "forgeStatus").mockResolvedValue({ ...STATUS, audio_checkpoint: null });
    await openForge();
    expect(screen.getByLabelText("Forger une boucle musicale pour la scène")).toBeDisabled();
    expect(screen.getByTestId("forge-bgm")).toHaveTextContent("Aucun modèle audio ComfyUI");
  });

  it("test_forge_helpers", () => {
    expect(parseOutfits("manteau: long dark coat\n  \narmure : plate armor\nsans-description:")).toEqual(
      { manteau: "long dark coat", armure: "plate armor" });
    expect(decorFor({ "Ruelle ": { url: "/x.png" } }, "ruelle")).toBe("/x.png");
    expect(decorFor({}, "ruelle")).toBeNull();
  });
});
