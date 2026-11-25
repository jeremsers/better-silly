// M6 (v1.1.0-themes) — registre de thèmes, persistance et polarité clair / sombre orthogonale.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  BUILTIN_THEMES,
  DEFAULT_MODE,
  DEFAULT_THEME,
  getTheme,
  layoutModeOf,
  listThemes,
  MODE_STORAGE_KEY,
  readStoredPreferences,
  registerTheme,
  resetCustomThemes,
  THEME_STORAGE_KEY,
} from "../themes/registry";
import { createSessionStore } from "../store/sessionStore";

const html = () => document.documentElement;

beforeEach(() => {
  localStorage.clear();
  resetCustomThemes();
  delete html().dataset.theme;
  delete html().dataset.mode;
  delete html().dataset.layout;
});
afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
  resetCustomThemes();
});

describe("THEME-01 — registre & polarité", () => {
  it("test_theme_registry_and_persistence", () => {
    // Registre : deux thèmes intégrés, mise en scène déclarative, pastilles d'aperçu.
    expect(BUILTIN_THEMES.map((t) => t.id)).toEqual(["classic", "jrpg-vn"]);
    expect(layoutModeOf("classic")).toBe("feed");
    expect(layoutModeOf("jrpg-vn")).toBe("vn");
    expect(layoutModeOf("inconnu")).toBe("feed");
    for (const theme of listThemes()) {
      expect(theme.accentPreview).toHaveLength(3);
      expect(theme.accentPreview.every((c) => /^#[0-9a-f]{6}$/i.test(c))).toBe(true);
    }
    // Un thème externe ne peut ni usurper un identifiant intégré ni porter un identifiant invalide.
    const custom = { id: "aube", label: "Aube", description: "", layoutMode: "feed" as const,
                     accentPreview: ["#000000", "#111111", "#ff8800"] as [string, string, string] };
    expect(registerTheme({ ...custom, id: "classic" })).toBe(false);
    expect(registerTheme({ ...custom, id: "Bad Id!" })).toBe(false);
    expect(registerTheme(custom)).toBe(true);
    expect(getTheme("aube")?.isCustom).toBe(true);

    // Défauts sans préférence enregistrée : classic / dark, appliqués sur <html> dès la création du store.
    expect(DEFAULT_THEME).toBe("jrpg-vn"); // UI-01 (M9) : lancement en VN plein écran ; l'environnement de test épingle classic
    const fresh = createSessionStore();
    expect(fresh.getState().theme).toBe("classic");
    expect(fresh.getState().colorMode).toBe(DEFAULT_MODE);
    expect(html().dataset).toMatchObject({ theme: "classic", mode: "dark", layout: "feed" });

    // setTheme : <html> mis à jour à chaud et clé localStorage écrite.
    fresh.getState().setTheme("jrpg-vn");
    expect(html().dataset).toMatchObject({ theme: "jrpg-vn", mode: "dark", layout: "vn" });
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("jrpg-vn");
    expect(localStorage.getItem(MODE_STORAGE_KEY)).toBe("dark");

    // Rechargement : un nouveau store restaure la préférence.
    delete html().dataset.theme;
    const reloaded = createSessionStore();
    expect(reloaded.getState().theme).toBe("jrpg-vn");
    expect(html().dataset.theme).toBe("jrpg-vn");

    // Thème inconnu demandé : repli sur classic ; préférence externe conservée tant qu'elle est enregistrée.
    reloaded.getState().setTheme("n-existe-pas");
    expect(reloaded.getState().theme).toBe("classic");
    localStorage.setItem(THEME_STORAGE_KEY, "aube");
    const withCustom = createSessionStore();
    withCustom.getState().refreshThemes();
    expect(withCustom.getState().theme).toBe("aube");
    resetCustomThemes();
    withCustom.getState().refreshThemes(); // thème externe disparu : repli sur le défaut
    expect(withCustom.getState().theme).toBe("classic");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("classic");

    // Valeurs corrompues ou stockage inaccessible : défauts, sans exception.
    localStorage.setItem(THEME_STORAGE_KEY, "<script>");
    localStorage.setItem(MODE_STORAGE_KEY, "sepia");
    expect(readStoredPreferences()).toEqual({ theme: "classic", mode: "dark" });
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("denied", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("denied", "SecurityError");
    });
    expect(readStoredPreferences()).toEqual({ theme: "classic", mode: "dark" });
    const locked = createSessionStore();
    expect(() => locked.getState().setTheme("jrpg-vn")).not.toThrow();
    expect(html().dataset.theme).toBe("jrpg-vn"); // la bascule reste effective pour la session
  });

  it("test_light_dark_mode_toggles_data_mode_attribute", () => {
    const store = createSessionStore();
    expect(html().dataset.mode).toBe("dark");

    store.getState().toggleColorMode();
    expect(store.getState().colorMode).toBe("light");
    expect(html().dataset.mode).toBe("light");
    expect(localStorage.getItem(MODE_STORAGE_KEY)).toBe("light");
    expect(html().dataset.theme).toBe("classic"); // axe orthogonal : le thème ne bouge pas

    // La polarité survit au changement de thème, et inversement.
    store.getState().setTheme("jrpg-vn");
    expect(html().dataset).toMatchObject({ theme: "jrpg-vn", mode: "light", layout: "vn" });
    store.getState().toggleColorMode();
    expect(html().dataset).toMatchObject({ theme: "jrpg-vn", mode: "dark" });
    store.getState().setColorMode("light");
    expect(html().dataset.mode).toBe("light");
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("jrpg-vn");
    expect(localStorage.getItem(MODE_STORAGE_KEY)).toBe("light");

    // Restauration du couple complet.
    expect(createSessionStore().getState()).toMatchObject({ theme: "jrpg-vn", colorMode: "light" });
  });
});

describe("THEME-03 — thème JRPG / Visual Novel", () => {
  it("test_jrpg_vn_theme_renders_speaker_nameplate_and_vn_stage", async () => {
    const { render, screen, act, within } = await import("@testing-library/react");
    const { default: App } = await import("../App");
    const { resetSessionStore, sessionStore } = await import("../store/sessionStore");
    const { makeNode, mockBackend, NODES, SESSION } = await import("./fixtures");
    resetSessionStore();
    sessionStore.getState().setTheme("classic");
    mockBackend();
    vi.spyOn((await import("../api/client")).api, "listEntities").mockResolvedValue([]);
    vi.spyOn((await import("../api/client")).api, "listDecors").mockResolvedValue({ decors: {} });
    NODES.vn1 = makeNode("vn1", "root", {
      assistant_output: "Julien : « Encore vous ? La clé n'est pas à vendre. »\nLa pluie redouble contre la vitrine.",
      xray_metadata: { events: [{ event: "stage_cue", data: { char: "Julien", action: "enter", emotion: "méfiant" } }] },
    });
    NODES.vn2 = makeNode("vn2", "vn1", { assistant_output: "Mara : « Laisse-le parler. »" });
    try {
      render(<App />);
      await act(() => sessionStore.getState().openSession(SESSION));
      await act(() => sessionStore.getState().selectNode("vn2"));

      // Mise en page `feed` (classic) : prose continue, ni cartouche ni indicateur, Stage compact.
      expect(screen.queryByTestId("vn-nameplate")).toBeNull();
      expect(screen.getByTestId("feed-node-vn1")).toHaveTextContent("Julien : « Encore vous ?");
      expect(document.documentElement.dataset.layout).toBe("feed");

      // Bascule à chaud sur le thème JRPG / VN : depuis M9 (UI-01), application Visual Novel plein écran.
      act(() => sessionStore.getState().setTheme("jrpg-vn"));
      expect(document.documentElement.dataset).toMatchObject({ theme: "jrpg-vn", layout: "vn" });
      expect(screen.getByTestId("vn-viewport")).toBeInTheDocument();
      expect(screen.queryByTestId("col-left")).toBeNull(); // aucune colonne permanente
      // Boîte de dialogue : le tour actif se feuillette réplique par réplique (joueur, puis Mara).
      expect(screen.getByTestId("vn-dialog-nameplate")).toHaveTextContent("Vous");
      await act(async () => screen.getByRole("button", { name: "Réplique suivante" }).click());
      expect(screen.getByTestId("vn-dialog-nameplate")).toHaveTextContent("Mara");

      // Répliques en boîte VN dans le Journal (Log) : cartouche du locuteur en surplomb, narration distincte.
      await act(async () => screen.getByTestId("dock-log").click());
      const first = within(screen.getByTestId("feed-node-vn1"));
      expect(first.getByTestId("vn-nameplate")).toHaveTextContent("Julien");
      expect(first.getByTestId("vn-dialogue")).toHaveTextContent("Encore vous ? La clé n'est pas à vendre.");
      expect(first.getByTestId("vn-dialogue")).not.toHaveTextContent("«");
      expect(first.getByText("La pluie redouble contre la vitrine.")).toHaveClass("vn-narration");
      expect(first.queryByTestId("vn-next")).toBeNull(); // pas le message actif
      const active = within(screen.getByTestId("feed-node-vn2"));
      expect(active.getByTestId("vn-nameplate")).toHaveTextContent("Mara");
      expect(active.getByTestId("vn-next")).toHaveTextContent("▼"); // indicateur de fin de réplique
      expect(screen.getAllByTestId("vn-next")).toHaveLength(1);

      // Scène plein écran (UI-01) : 100vw × 100vh, aucune hauteur codée en dur.
      const stage = screen.getByTestId("vn-stage");
      expect(stage).toHaveClass("ui-stage");
      expect(stage).toHaveAttribute("data-fullscreen", "true");
      expect(stage.className).not.toMatch(/\bh-\d/); // aucune hauteur codée en dur
      expect(screen.getByTestId("sprite-Julien")).toBeInTheDocument();

      // Tour en direct : la réplique streamée s'affiche dans la boîte de dialogue, avec sa nameplate.
      act(() => sessionStore.setState({ live: {
        parentNodeId: "vn2", userInput: "J'écoute.", attempt: 0, criticPending: true, tts: "pending", ttsSegments: [],
        notice: null, error: null,
        events: [{ event: "text_chunk", data: { kind: "dialogue", char: "Julien", text: "Approchez." } }],
      } }));
      expect(screen.getByTestId("vn-dialog-nameplate")).toHaveTextContent("Julien");
      expect(screen.getByTestId("vn-dialog-line")).toHaveTextContent("Approchez.");
      act(() => sessionStore.setState({ live: null }));

      // Le mode clair ne change ni la structure ni les sélecteurs.
      act(() => sessionStore.getState().toggleColorMode());
      expect(document.documentElement.dataset).toMatchObject({ theme: "jrpg-vn", mode: "light", layout: "vn" });
      expect(screen.getAllByTestId("vn-nameplate")).toHaveLength(2);

      // Retour à classic : la prose revient, aucun résidu VN.
      act(() => sessionStore.getState().setTheme("classic"));
      expect(screen.queryByTestId("vn-nameplate")).toBeNull();
      expect(screen.queryByTestId("vn-next")).toBeNull();
    } finally {
      delete NODES.vn1;
      delete NODES.vn2;
    }
  });
});

describe("THEME-05 — thèmes externes", () => {
  it("test_custom_theme_injected_in_registry", async () => {
    const { render, screen, act, within } = await import("@testing-library/react");
    const userEvent = (await import("@testing-library/user-event")).default;
    const { default: App } = await import("../App");
    const { api } = await import("../api/client");
    const { resetSessionStore, sessionStore } = await import("../store/sessionStore");
    const { CUSTOM_THEMES_STYLE_ID, compileThemeCss, loadCustomThemes } = await import("../themes/loader");
    const { mockBackend } = await import("./fixtures");
    resetSessionStore();
    sessionStore.getState().setTheme("classic");
    const backend = mockBackend();
    backend.getThemes.mockResolvedValue({ rejected: [], themes: [
      { id: "aube", label: "Aube", description: "Lever de soleil pastel.", layoutMode: "feed",
        accentPreview: ["#1b1420", "#2a2030", "#ff9e64"],
        tokens: { "--bg-canvas": "light-dark(#fff7f0, #1b1420)", "--accent-primary": ["#c2410c", "#ff9e64"],
                  "--bg-panel": "red; } body { display: none", "color": "#fff" } },
      { id: "cobalt-vn", label: "Cobalt VN", layoutMode: "vn", accentPreview: ["#000000", "#111111", "#3355ff"],
        tokens: { "--stage-height": "50vh" } },
      { id: "classic", label: "Usurpateur", layoutMode: "feed", accentPreview: ["#000000", "#000000", "#000000"],
        tokens: { "--bg-canvas": "#000" } },
    ] });

    // Feuille compilée : paires [clair, sombre] -> light-dark(), valeurs dangereuses et noms invalides écartés.
    expect(compileThemeCss({ id: "x y", label: "", layoutMode: "feed", accentPreview: [], tokens: {} })).toBeNull();
    render(<App />);
    const style = await vi.waitFor(() => {
      const element = document.getElementById(CUSTOM_THEMES_STYLE_ID);
      if (!element?.textContent) throw new Error("feuille non injectée");
      return element;
    });
    expect(style.textContent).toContain(':root[data-theme="aube"] {');
    expect(style.textContent).toContain("--bg-canvas: light-dark(#fff7f0, #1b1420);");
    expect(style.textContent).toContain("--accent-primary: light-dark(#c2410c, #ff9e64);");
    expect(style.textContent).not.toContain("display: none");
    expect(style.textContent).not.toMatch(/^\s*color:/m);
    expect(style.textContent).toContain(':root[data-theme="cobalt-vn"] {');
    expect(style.textContent).not.toContain("Usurpateur");

    // Registre : thèmes externes marqués, thème intégré non usurpable.
    expect(getTheme("aube")).toMatchObject({ isCustom: true, layoutMode: "feed" });
    expect(getTheme("cobalt-vn")?.layoutMode).toBe("vn");
    expect(getTheme("classic")?.label).toBe("Classique");
    expect(sessionStore.getState().themes.map((t) => t.id)).toEqual(["classic", "jrpg-vn", "aube", "cobalt-vn"]);

    // Sélecteur : le thème externe apparaît (badge « externe ») et s'applique à chaud, clair / sombre compris.
    await userEvent.click(within(screen.getByTestId("theme-switcher")).getByRole("button"));
    const option = screen.getByRole("option", { name: /Aube/ });
    expect(option).toHaveTextContent("externe");
    expect(screen.getByRole("option", { name: /Classique/ })).not.toHaveTextContent("externe");
    await userEvent.click(option);
    expect(document.documentElement.dataset).toMatchObject({ theme: "aube", layout: "feed" });
    await userEvent.click(screen.getByTestId("color-mode-toggle"));
    expect(document.documentElement.dataset).toMatchObject({ theme: "aube", mode: "light" });
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe("aube");
    act(() => sessionStore.getState().setTheme("cobalt-vn"));
    expect(document.documentElement.dataset.layout).toBe("vn");

    // Rechargement sans le paquet (fichier retiré côté serveur) : repli sur classic, feuille vidée.
    vi.spyOn(api, "getThemes").mockResolvedValue({ themes: [], rejected: [] });
    await act(async () => {
      await loadCustomThemes();
      sessionStore.getState().refreshThemes();
    });
    expect(getTheme("cobalt-vn")).toBeUndefined();
    expect(document.documentElement.dataset.theme).toBe("classic");
    expect(document.getElementById(CUSTOM_THEMES_STYLE_ID)?.textContent).toBe("");
  });
});
