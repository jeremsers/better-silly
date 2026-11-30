// UI-02 (Sprint 4 v2.0.0) — Genèse civilisationnelle, Registre/Forge située & X-Ray géométrique K=1/2/3.
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { CognitiveEntityView, TurnCognitiveTraceView } from "../api/types";
import { CivilizationGenesisModal } from "../components/CivilizationGenesisModal";
import { CivilizationRegistryPanel } from "../components/CivilizationRegistryPanel";
import { GeometricCognitiveXRay } from "../components/xray/EpistemicMemoryPanel";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { detailOf, SESSION } from "./fixtures";

const SAMPLE_ENTITIES: CognitiveEntityView[] = [
  {
    entity_id: "npc_maren",
    name: "Intendante Maren",
    faction: "ordre_du_sceau",
    lineage: "maison_maren",
    ecological_role: "intendent",
    is_materialized: true,
    base_intelligence: 0.72,
    historical_scars: ["Blocus des greniers de l'an IV"],
    axes: [],
  },
  {
    entity_id: "npc_daran",
    name: "Forgeron Daran",
    faction: "guildes_franches",
    lineage: "atelier_daran",
    ecological_role: "artisan",
    is_materialized: false,
    base_intelligence: 0.48,
    historical_scars: ["Taxation des forges"],
    axes: [],
  },
];

beforeEach(() => {
  resetSessionStore();
  const baseDetail = detailOf("a");
  sessionStore.setState({
    sessions: [SESSION],
    sessionId: SESSION.id,
    activeNodeId: "a",
    detail: {
      ...baseDetail,
      state: {
        ...baseDetail.state!,
        world_state: {
          ...baseDetail.state!.world_state,
          opening_entities: [SAMPLE_ENTITIES[0]],
          civilization_registry: [SAMPLE_ENTITIES[1]],
          location_seeds: [
            { alias: "loc_quais_jour", territory_name: "Quais du Sceau", location_type: "port", time_cycle: "jour" },
          ],
        },
      },
    },
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("UI-02 — Genèse, Registre/Forge & X-Ray géométrique v2.0.0", () => {
  it("UI-02.1 — CivilizationGenesisModal génère la graine et affiche l'aperçu 3 passes", async () => {
    const onClose = vi.fn();
    vi.spyOn(api, "generateCivilization").mockResolvedValue({
      session_id: SESSION.id,
      node_id: "node-gen-1",
      seed: 202604,
      determinism_sha256: "abc123def4567890",
      total_llm_calls: 0,
      pass_progress: [
        { pass: 1, name: "Macro-Genèse", status: "done" },
        { pass: 2, name: "Simulation Silencieuse", status: "done" },
        { pass: 3, name: "Atterrissage", status: "done" },
      ],
      landing_territory: {
        territory_id: "t_port",
        territory_name: "Port du Sceau",
        opening_scene_summary: "Un quai fracturé entre rationnement et contrebande.",
      },
      opening_entities_count: 3,
      dormant_registry_count: 25,
      chronicles_count: 4,
      location_seeds_count: 3,
      metrics: { mean_grid_entropy: 0.88, epistemic_bifurcation_count: 3 },
    });
    vi.spyOn(sessionStore.getState(), "openSession").mockResolvedValue(undefined);

    render(<CivilizationGenesisModal onClose={onClose} />);
    expect(screen.getByTestId("civilization-genesis-modal")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("genesis-random-seed"));
    fireEvent.click(screen.getByTestId("genesis-submit"));

    await waitFor(() => expect(screen.getByTestId("genesis-preview")).toBeInTheDocument());
    expect(screen.getByText(/Port du Sceau/)).toBeInTheDocument();
    expect(screen.getByText("25")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("genesis-enter-game"));
    await waitFor(() => expect(onClose).toHaveBeenCalled());
  });

  it("UI-02.2 — CivilizationRegistryPanel filtre, matérialise (LAZY-01) et résout la Forge manuelle", async () => {
    vi.spyOn(api, "materializeNpc").mockResolvedValue({
      session_id: SESSION.id,
      node_id: "node-mat-1",
      entity: { ...SAMPLE_ENTITIES[1], is_materialized: true },
      physical_description: "Mains tachées de suie, tablier de cuir usé.",
      elapsed_ms: 9.4,
      active_cast: ["npc_maren", "npc_daran"],
    });
    vi.spyOn(api, "resolveSituatedForge").mockResolvedValue({
      session_id: SESSION.id,
      alias: "loc_quais_jour",
      comfyui_payload: {
        alias: "loc_quais_jour",
        positive_prompt: "Quais de pierre, bannières du Conclave, fumée de siège.",
        negative_prompt: "blurry, deformed",
        applied_mutations: ["siege_active"],
      },
    });
    vi.spyOn(sessionStore.getState(), "openSession").mockResolvedValue(undefined);

    render(<CivilizationRegistryPanel onClose={vi.fn()} />);

    // Filtre dormants uniquement
    fireEvent.change(screen.getByTestId("registry-status-filter"), { target: { value: "dormant" } });
    expect(screen.queryByText("Intendante Maren")).toBeNull();
    expect(screen.getByText("Forgeron Daran")).toBeInTheDocument();

    // Matérialisation LAZY-01
    fireEvent.click(screen.getByTestId("materialize-npc_daran"));
    await waitFor(() => expect(screen.getByTestId("registry-notice")).toHaveTextContent(/Forgeron Daran matérialisé/));

    // Clic manuel Forge située
    fireEvent.click(screen.getByTestId("forge-alias-loc_quais_jour"));
    await waitFor(() => expect(screen.getByTestId("situated-forge-result")).toBeInTheDocument());
    expect(screen.getByText(/bannières du Conclave/)).toBeInTheDocument();
  });

  it("UI-02.3 — GeometricCognitiveXRay affiche K=1, K=2 (mensonge) et K=3 (parallaxe + 7 coordonnées)", () => {
    const baseTrace: TurnCognitiveTraceView = {
      entity_id: "npc_daran",
      entity_name: "Forgeron Daran",
      turn_index: 1,
      relative_color_label: "tunnel pragmatique",
      polarity_pattern: "-",
      base_intelligence: 0.48,
      regime: {
        band: "low",
        i_eff: 0.21,
        cognitive_charge: 0.78,
        k: 1,
        thinking_budget: 0,
        noise_sigma: 0.14,
      },
      active_subspace: [
        {
          coord_id: "matiere_levier",
          short_label: "Matière",
          anchor_phrase: "L'intérêt concret et la survie matérielle",
          raw_projection: -0.42,
          perceived_projection: -0.45,
          noise_delta: -0.03,
          weight: 0.85,
          density: 0.80,
        },
      ],
      dual_integral: {
        j_global: -0.45,
        j_active: -0.45,
        j_total: -0.45,
        lambda_eff: 0.65,
        hot_dissonance: false,
      },
      binary_gate: {
        theta_eff: 0.30,
        delta_theta: -0.75,
        internal_verdict: false,
        public_verdict: false,
        hesitation: false,
        is_lying: false,
      },
      parallax: {
        delta_parallax: 0.0,
        polarity_inverted: false,
      },
      axes: [
        { coord_id: "matiere_levier", grid: "narrative", row: 0, col: 0, anchor_phrase: "Intérêt", weight: 0.85, density: 0.8, satiety: 0.1 },
        { coord_id: "securite_survie", grid: "narrative", row: 0, col: 1, anchor_phrase: "Sécurité", weight: 0.72, density: 0.7, satiety: 0.2 },
        { coord_id: "honneur_rang", grid: "social", row: 1, col: 0, anchor_phrase: "Honneur", weight: 0.60, density: 0.6, satiety: 0.1 },
        { coord_id: "appartenance_loyaute", grid: "social", row: 1, col: 1, anchor_phrase: "Loyauté", weight: 0.55, density: 0.5, satiety: 0.1 },
        { coord_id: "empathie_soin", grid: "alignment", row: 0, col: 0, anchor_phrase: "Soin", weight: 0.40, density: 0.4, satiety: 0.0 },
        { coord_id: "curiosite_verite", grid: "alignment", row: 0, col: 1, anchor_phrase: "Vérité", weight: 0.35, density: 0.3, satiety: 0.0 },
        { coord_id: "autonomie_pouvoir", grid: "alignment", row: 1, col: 0, anchor_phrase: "Autonomie", weight: 0.50, density: 0.5, satiety: 0.1 },
      ],
    };

    const { rerender } = render(<GeometricCognitiveXRay trace={baseTrace} />);
    expect(screen.getByTestId("geometric-cognitive-xray")).toHaveAttribute("data-regime-k", "1");
    expect(screen.getByTestId("xray-subspace-svg")).toBeInTheDocument();
    expect(screen.getByTestId("xray-regime-badge")).toHaveTextContent("K=1 · think=0 · REFUS");

    // Passe en K=2 + mensonge + dissonance chaude
    rerender(
      <GeometricCognitiveXRay
        trace={{
          ...baseTrace,
          regime: { ...baseTrace.regime, band: "medium", k: 2, i_eff: 0.38, thinking_budget: 90 },
          dual_integral: { ...baseTrace.dual_integral, hot_dissonance: true },
          binary_gate: { ...baseTrace.binary_gate, is_lying: true, public_verdict: true },
        }}
      />,
    );
    expect(screen.getByTestId("geometric-cognitive-xray")).toHaveAttribute("data-regime-k", "2");
    expect(screen.getByTestId("xray-regime-badge")).toHaveTextContent("K=2 · think=90 · MENSONGE");
    expect(screen.getByTestId("xray-dual-gauge")).toHaveTextContent("DISSONANCE");

    // Passe en K=3 + parallaxe + table repliable des 7 coordonnées
    rerender(
      <GeometricCognitiveXRay
        trace={{
          ...baseTrace,
          regime: { ...baseTrace.regime, band: "high", k: 3, i_eff: 0.64, thinking_budget: 180 },
          parallax: { delta_parallax: 0.31, polarity_inverted: true },
          binary_gate: { ...baseTrace.binary_gate, is_lying: false, internal_verdict: true, public_verdict: true },
        }}
      />,
    );
    expect(screen.getByTestId("geometric-cognitive-xray")).toHaveAttribute("data-regime-k", "3");
    expect(screen.getByTestId("xray-regime-badge")).toHaveTextContent("K=3 · think=180 · VALIDÉ");
    expect(screen.getByTestId("xray-intelligence-banner")).toHaveTextContent("ΔP 0.31");
    fireEvent.click(screen.getByTestId("xray-toggle-axes"));
    expect(screen.getByTestId("xray-axes-table")).toBeInTheDocument();
  });
});
