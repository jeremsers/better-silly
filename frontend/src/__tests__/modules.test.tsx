// MVP-01 (UI) — Panneau de contrôle modulaire : interrupteurs à chaud, routage Local/Cloud/Manuel, mode pur.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { ApiError, api } from "../api/client";
import type { ModulesConfig } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { makeNode, mockBackend, modulesConfig, NODES } from "./fixtures";

const OPTIONAL = ["module_b_sublimator", "module_c_pacing", "module_d_critic", "module_e_world_updater",
  "module_f_tts", "module_f_visuals", "module_f_bgm", "module_f_sfx"];

beforeEach(() => {
  resetSessionStore();
  mockBackend();
  NODES.m1 = makeNode("m1", "root", { assistant_output: "Julien attend." });
});
afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.m1;
});

async function openPanel() {
  render(<App />);
  await userEvent.click(screen.getByRole("tab", { name: "Modules" }));
  return screen.findByTestId("module-control-panel");
}

function withModule(config: ModulesConfig, moduleId: string, patch: Partial<ModulesConfig["modules"][number]>): ModulesConfig {
  return { ...config, modules: config.modules.map((m) => (m.module_id === moduleId ? { ...m, ...patch } : m)) };
}

describe("ModuleControlPanel", () => {
  it("test_module_control_panel_hot_toggles_and_routing", async () => {
    const patch = vi.spyOn(api, "patchModules").mockImplementation(async (modules) => {
      let config = modulesConfig({ disabled: modules.module_d_critic?.enabled === false ? ["module_d_critic"] : [] });
      if (modules.module_c_narrator?.mode === "cloud" || modules.module_c_narrator?.cloud) {
        const cloud = modules.module_c_narrator.cloud ?? { provider: "openrouter", model: "anthropic/claude-3-5-sonnet" };
        config = withModule(config, "module_c_narrator", {
          mode: "cloud", overridden: true,
          primary: { type: "cloud_api", profile_id: `cloud_api_${cloud.provider}`, mode: "cloud", ...cloud,
                     api_key_configured: cloud.provider === "openrouter" },
          fallback: { type: "local_llama_server", profile_id: "local_llama_server_slot_0", mode: "local", slot: 0 },
        });
      }
      return config;
    });
    const panel = await openPanel();
    expect(within(panel).getByText("8/8 modules optionnels actifs")).toBeInTheDocument();
    // Narrateur et Forgeur : pas d'interrupteur ; Forgeur routable en Manuel.
    expect(within(panel).queryByRole("switch", { name: /C — Narrateur/ })).toBeNull();
    expect(within(screen.getByTestId("module-module_a_forge")).getByRole("radio", { name: "Manuel" }))
      .toHaveAttribute("aria-checked", "true");
    expect(within(screen.getByTestId("module-module_f_tts")).queryByRole("radiogroup")).toBeNull();

    // Interrupteur du Critic : PATCH immédiat, ligne grisée.
    await userEvent.click(within(panel).getByRole("switch", { name: "Activer D — Critic" }));
    expect(patch).toHaveBeenLastCalledWith({ module_d_critic: { enabled: false } }, false);
    await waitFor(() => expect(screen.getByTestId("module-module_d_critic")).toHaveAttribute("data-enabled", "false"));
    expect(within(screen.getByTestId("module-module_d_critic")).getByRole("radio", { name: "Cloud API" })).toBeDisabled();

    // Narrateur -> Cloud API : profil Cloud en primaire, repli local affiché ; choix explicite du modèle.
    const narrator = screen.getByTestId("module-module_c_narrator");
    await userEvent.click(within(narrator).getByRole("radio", { name: "Cloud API" }));
    expect(patch).toHaveBeenLastCalledWith({ module_c_narrator: { mode: "cloud" } }, false);
    await waitFor(() => expect(narrator).toHaveTextContent("openrouter · anthropic/claude-3-5-sonnet → repli local_llama_server_slot_0"));
    await userEvent.selectOptions(within(narrator).getByLabelText("Provider Cloud de C — Narrateur"), "anthropic");
    const model = within(narrator).getByLabelText("Modèle Cloud de C — Narrateur");
    await userEvent.clear(model);
    await userEvent.type(model, "claude-sonnet-5-5");
    await userEvent.click(within(narrator).getByRole("button", { name: "Appliquer" }));
    expect(patch).toHaveBeenLastCalledWith({ module_c_narrator: { cloud: { provider: "anthropic", model: "claude-sonnet-5-5" } } }, false);
    await waitFor(() => expect(narrator).toHaveTextContent("Aucune clé API pour anthropic"));

    // Réinitialisation : retour à la matrice versionnée.
    patch.mockResolvedValueOnce(modulesConfig());
    await userEvent.click(within(panel).getByRole("button", { name: "Réinitialiser" }));
    expect(patch).toHaveBeenLastCalledWith({}, true);
    await waitFor(() => expect(within(panel).getByText("8/8 modules optionnels actifs")).toBeInTheDocument());
  });

  it("test_pure_mode_hides_stage_audio_and_sublimator", async () => {
    const pure = modulesConfig({ disabled: OPTIONAL });
    const patch = vi.spyOn(api, "patchModules").mockResolvedValue(pure);
    const synth = vi.spyOn(api, "synthesizeNode");
    const panel = await openPanel();
    act(() => sessionStore.setState({ sessionId: "s1" }));
    await act(() => sessionStore.getState().selectNode("m1"));
    expect(screen.getByTestId("audio-player")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "✨ Sublimer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Écouter" })).toBeInTheDocument();

    await userEvent.click(within(panel).getByRole("button", { name: "Tout couper (mode pur)" }));
    expect(patch).toHaveBeenCalledWith(Object.fromEntries(OPTIONAL.map((m) => [m, { enabled: false }])), false);
    expect(await within(panel).findByTestId("pure-mode")).toHaveTextContent("Mode pur — Narrateur seul");
    expect(screen.queryByTestId("audio-player")).toBeNull();
    expect(screen.queryByRole("button", { name: "✨ Sublimer" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Écouter" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Pause & Forge/ })).toBeNull(); // F-Visuals coupé : pas de Stage

    // Tour validé en mode pur : aucune lecture TTS automatique.
    vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
      onEvent({ event: "tts_release", data: { attempt: 0, reason: "critic_disabled", segments: [] } });
      onEvent({ event: "turn_committed", data: { node: NODES.m1 } });
    });
    await act(() => sessionStore.getState().submitTurn("Bonjour"));
    expect(synth).not.toHaveBeenCalled();
  });

  it("test_module_panel_reports_errors_and_open_breakers", async () => {
    const config: ModulesConfig = {
      ...withModule(modulesConfig(), "module_c_narrator", {
        breaker: { state: "open", failures: 2, retry_in_s: 12.4, last_error: { code: "UNAVAILABLE" } } }),
      breakers: { local_llama_server: { state: "open", failures: 2, retry_in_s: 12.4, last_error: { code: "UNAVAILABLE" } } },
    };
    vi.spyOn(api, "getModules").mockResolvedValue(config);
    const reset = vi.spyOn(api, "resetBreakers").mockResolvedValue(modulesConfig());
    vi.spyOn(api, "patchModules").mockRejectedValue(new ApiError(422, { detail: {
      code: "MODE_NOT_AVAILABLE", message: "mode 'cloud' is not available for module_f_tts" } }));
    const panel = await openPanel();
    expect(within(panel).getByRole("status")).toHaveTextContent("Disjoncteur ouvert : local_llama_server (2 échecs, réessai dans 13 s)");
    expect(within(screen.getByTestId("module-module_c_narrator")).getByText("⚡ hors ligne")).toBeInTheDocument();
    await userEvent.click(within(panel).getByRole("switch", { name: "Activer F — TTS" }));
    expect(await within(panel).findByRole("alert")).toHaveTextContent("mode 'cloud' is not available");
    expect(screen.getByTestId("module-module_f_tts")).toHaveAttribute("data-enabled", "true"); // état inchangé
    await userEvent.click(within(panel).getByRole("button", { name: "Réarmer" }));
    expect(reset).toHaveBeenCalled();
    await waitFor(() => expect(within(panel).queryByRole("status")).toBeNull());
  });
});
