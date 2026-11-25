// UI-01 (M9) — Application Visual Novel plein écran & mode « Flemme / Low-Input » à 4 axes.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { api } from "../api/client";
import type { NodeChoices, NodeDetail } from "../api/types";
import { resetSessionStore, sessionStore } from "../store/sessionStore";
import { DEFAULT_THEME, setDefaultTheme } from "../themes/registry";
import { detailOf, makeNode, mockBackend, NODES, SESSION } from "./fixtures";

const CHOICES: NodeChoices = {
  source: "llm",
  items: [
    { axis: "raison", label: "Questionner Julien", text: "Julien, d'où vient cette clé ?", source: "llm" },
    { axis: "empathie", label: "Rassurer", text: "Je ne vous veux aucun mal, Julien.", source: "llm" },
    { axis: "audace", label: "Exiger la clé", text: "Donnez-moi cette clé, maintenant.", source: "llm" },
    { axis: "detour", label: "Feindre l'intérêt", text: "J'examine une lanterne, l'air distrait.", source: "llm" },
  ],
};

beforeEach(() => {
  localStorage.clear();
  setDefaultTheme(DEFAULT_THEME); // lancement réel : Visual Novel plein écran
  resetSessionStore();
  mockBackend();
  vi.spyOn(api, "listEntities").mockResolvedValue([]);
  vi.spyOn(api, "listDecors").mockResolvedValue({ decors: {} });
  NODES.t1 = makeNode("t1", "a", {
    user_raw_input: "J'entre dans la boutique.",
    assistant_output: "Julien : « Encore vous ? »\nLa pluie redouble contre la vitrine.",
  });
  vi.spyOn(api, "getNode").mockImplementation(async (id): Promise<NodeDetail> => ({ ...detailOf(id), choices: CHOICES }));
});

afterEach(() => {
  vi.restoreAllMocks();
  delete NODES.t1;
});

afterAll(() => setDefaultTheme("classic"));

async function openVn(node = "t1") {
  render(<App />);
  await act(() => sessionStore.getState().openSession(SESSION));
  await act(() => sessionStore.getState().selectNode(node));
}

describe("UI-01 — plein écran Visual Novel", () => {
  it("test_vn_fullscreen_is_the_default_layout_without_permanent_columns", async () => {
    vi.spyOn(api, "listSessions").mockResolvedValue([SESSION]);
    render(<App />);
    expect(document.documentElement.dataset).toMatchObject({ theme: "jrpg-vn", layout: "vn" });
    const viewport = screen.getByTestId("vn-viewport");
    expect(viewport).toHaveClass("vn-viewport");
    expect(screen.queryByTestId("col-left")).toBeNull();
    expect(screen.queryByTestId("col-right")).toBeNull();
    // Écran d'accueil : choix de la session, puis la boîte de dialogue prend place.
    const title = await screen.findByTestId("vn-title");
    await waitFor(() => expect(within(title).getAllByRole("option")).toHaveLength(2));
    fireEvent.change(within(title).getByLabelText("Session"), { target: { value: SESSION.id } });
    expect(await screen.findByTestId("vn-dialog")).toBeInTheDocument();
    expect(screen.getByTestId("vn-stage")).toHaveAttribute("data-fullscreen", "true");
    expect(screen.queryByTestId("vn-title")).toBeNull();
  });

  it("test_vn_dialog_box_pages_lines_with_dynamic_nameplate", async () => {
    await openVn();
    const plate = () => screen.getByTestId("vn-dialog-nameplate");
    const line = () => screen.getByTestId("vn-dialog-line");
    expect(screen.getByTestId("vn-dialog-counter")).toHaveTextContent("1/3");
    expect(plate()).toHaveTextContent("Vous");
    expect(line()).toHaveTextContent("J'entre dans la boutique.");
    await userEvent.click(screen.getByRole("button", { name: "Réplique suivante" }));
    expect(plate()).toHaveTextContent("Julien");
    expect(plate()).toHaveAttribute("data-kind", "dialogue");
    expect(line()).toHaveTextContent("« Encore vous ? »");
    await userEvent.click(screen.getByRole("button", { name: "Réplique suivante" }));
    expect(plate()).toHaveTextContent("Narration");
    expect(screen.getByRole("button", { name: "Réplique suivante" })).toBeDisabled();
    await userEvent.click(screen.getByRole("button", { name: "Réplique précédente" }));
    expect(screen.getByTestId("vn-dialog-counter")).toHaveTextContent("2/3");
  });

  it("test_vn_dock_opens_glass_modals_and_drawers_closed_by_escape_or_outside_click", async () => {
    await openVn();
    // Log : modale vitrée avec tout le fil et la recherche.
    await userEvent.click(screen.getByTestId("dock-log"));
    const log = screen.getByRole("dialog", { name: "Journal" });
    expect(within(log).getByTestId("feed-node-t1")).toBeInTheDocument();
    await userEvent.type(within(log).getByLabelText("Rechercher dans le journal"), "pluie");
    expect(within(log).queryByTestId("feed-node-a")).toBeNull();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog", { name: "Journal" })).toBeNull();
    // Arbre : tiroir gauche (DAG + sessions), fermé par un clic extérieur.
    await userEvent.click(screen.getByTestId("dock-tree"));
    const tree = screen.getByTestId("vn-tree-drawer");
    expect(tree).toHaveAttribute("data-open", "true");
    expect(within(tree).getByTestId("nav-panel")).toBeInTheDocument();
    fireEvent.click(document.querySelector(".vn-veil")!);
    expect(tree).toHaveAttribute("data-open", "false");
    // X-Ray : tiroir droit avec l'inspecteur complet (onglet Mémoire compris).
    await userEvent.click(screen.getByTestId("dock-xray"));
    const xray = screen.getByTestId("vn-xray-drawer");
    expect(within(xray).getByTestId("xray-panel")).toBeInTheDocument();
    expect(within(xray).getByRole("tab", { name: "Mémoire" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(xray).toHaveAttribute("data-open", "false");
    // Audio : la barre BGM reste montée tiroir fermé (la musique suit la navigation).
    expect(screen.getByTestId("bgm-bar")).toBeInTheDocument();
    // Entités, Forge, Campagnes : modales du thème.
    await userEvent.click(screen.getByTestId("dock-forge"));
    expect(screen.getByRole("tab", { name: "Forger avec l'IA (Interne)" })).toHaveAttribute("aria-selected", "true");
    await userEvent.keyboard("{Escape}");
    // Mode : retour à la vue Studio (classic, 3 colonnes).
    await userEvent.click(screen.getByTestId("dock-mode"));
    expect(screen.getByTestId("col-left")).toBeInTheDocument();
    expect(sessionStore.getState().theme).toBe("classic");
  });

  it("test_vn_dialog_actions_open_edit_and_fork_in_the_log", async () => {
    await openVn();
    await userEvent.click(screen.getByRole("button", { name: "⑂ Fork ici" }));
    const log = screen.getByRole("dialog", { name: "Journal" });
    expect(within(log).getByLabelText("Nom de la nouvelle branche")).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    await userEvent.click(screen.getByRole("button", { name: "✎ Modifier" }));
    expect(within(screen.getByRole("dialog", { name: "Journal" })).getByLabelText("Modifier la narration")).toBeInTheDocument();
  });
});

describe("UI-01 — mode « Flemme / Low-Input »", () => {
  it("test_low_input_cards_send_in_one_click_and_pencil_fills_free_input", async () => {
    const submit = vi.spyOn(api, "executeTurn").mockImplementation(async (_payload, onEvent) => {
      onEvent({ event: "turn_committed", data: { node: NODES.t1 } });
    });
    const sublimate = vi.spyOn(api, "sublimate").mockResolvedValue({
      enabled: true, raw_input: "x", sublimated_text: "Prose", intent_coverage: 1, intent_warning: false,
      missing_terms: [], error: null, provider_profile: "local", latency_ms: 1,
    } as never);
    await openVn();
    expect(screen.queryByTestId("choice-overlay")).toBeNull();
    const toggle = screen.getByRole("switch", { name: "Mode Flemme (4 choix)" });
    await userEvent.click(toggle);
    expect(localStorage.getItem("better-silly.low-input")).toBe("true");
    const overlay = screen.getByTestId("choice-overlay");
    expect(within(overlay).getAllByRole("button", { name: /—/ }).map((b) => b.getAttribute("aria-label")?.split(" —")[0]))
      .toEqual(["Raison", "Empathie", "Audace", "Détour"]);

    // Crayon : le texte part dans la saisie libre, où Sublimer reste à 1 clic.
    await userEvent.click(within(overlay).getByRole("button", { name: "Éditer : Rassurer" }));
    const input = screen.getByLabelText("Action du joueur") as HTMLTextAreaElement;
    expect(input.value).toBe("Je ne vous veux aucun mal, Julien.");
    expect(input).toHaveFocus();
    await userEvent.click(screen.getByRole("button", { name: "✨ Sublimer" }));
    expect(sublimate).toHaveBeenCalledWith("t1", "Je ne vous veux aucun mal, Julien.");
    await userEvent.click(screen.getByRole("button", { name: "Rejeter" }));
    // Clic droit : même copie, sans envoyer.
    fireEvent.contextMenu(within(screen.getByTestId("choice-overlay")).getByTestId("choice-detour"));
    expect((screen.getByLabelText("Action du joueur") as HTMLTextAreaElement).value).toBe("J'examine une lanterne, l'air distrait.");
    expect(submit).not.toHaveBeenCalled();

    // Clic principal : envoi immédiat du tour.
    await userEvent.click(within(screen.getByTestId("choice-overlay")).getByRole("button", { name: /^Audace — Exiger la clé/ }));
    expect(submit).toHaveBeenCalledWith(expect.objectContaining({ parent_node_id: "t1", user_input: "Donnez-moi cette clé, maintenant." }),
                                        expect.any(Function));
    // Saisie libre et Initiative PNJ toujours accessibles.
    expect(screen.getByRole("button", { name: "Initiative PNJ" })).toBeInTheDocument();
  });

  it("test_low_input_waits_for_sidecar_and_takes_streamed_choices", async () => {
    localStorage.setItem("better-silly.low-input", "true");
    resetSessionStore();
    sessionStore.setState({ lowInput: true });
    NODES.p1 = makeNode("p1", "t1", { sidecar_status: "pending" });
    vi.spyOn(api, "getNode").mockImplementation(async (id): Promise<NodeDetail> =>
      id === "p1" ? { node: NODES.p1, state: null, choices: null } : { ...detailOf(id), choices: CHOICES });
    await openVn("p1");
    expect(screen.getByTestId("choices-pending")).toHaveTextContent("Choix en préparation…");
    // Événement SSE `choices` (fin de flux) : les cartes apparaissent sans relecture.
    act(() => {
      const detail = sessionStore.getState().detail!;
      sessionStore.setState({ detail: { ...detail, node: { ...detail.node, sidecar_status: "committed" },
                                        choices: { ...CHOICES, source: "fallback" } } });
    });
    expect(screen.getByTestId("choice-overlay")).toHaveAttribute("data-source", "fallback");
    delete NODES.p1;
  });
});
