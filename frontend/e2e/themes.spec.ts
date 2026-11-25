/**
 * Thèmes & polarité clair / sombre — v1.1.0-themes (THEME-04).
 *
 * Bascule à chaud (sans rechargement, sans interrompre le flux SSE ni la lecture TTS), restauration anti-FOUC au
 * rechargement, et audit visuel comparatif 2×2 (classic / jrpg-vn × sombre / clair). Captures :
 * `THEMES_AUDIT_DIR` (ex. `../tech_specs/v1.1.0-themes_ui_audit`), sinon `test-results/themes-audit/`.
 */
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { createCampaign, expect, openSession, playTurnApi, test } from "./fixtures/app";

const AUDIT_DIR = process.env.THEMES_AUDIT_DIR ?? join("test-results", "themes-audit");
const unique = (label: string) => `${label} ${Date.now().toString(36)}`;

async function chooseTheme(page: Page, label: string, id: string): Promise<void> {
  await page.getByTestId("theme-switcher").getByRole("button").click();
  await page.getByRole("option", { name: new RegExp(label) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", id);
}

async function setMode(page: Page, mode: "dark" | "light"): Promise<void> {
  if ((await page.locator("html").getAttribute("data-mode")) !== mode) {
    await page.getByTestId("color-mode-toggle").click();
  }
  await expect(page.locator("html")).toHaveAttribute("data-mode", mode);
}

const stageHeight = async (page: Page) => (await page.getByTestId("vn-stage").boundingBox())!.height;

test("Bascule à chaud thème × mode, sans interrompre le stream SSE ni la lecture TTS", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("Thèmes à chaud"));
  const t1 = await playTurnApi(api, campaign.rootId, "J'entre dans la boutique.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t1}`).click();

  // Premier lancement : classic / sombre, Stage compact (220 px).
  await expect(page.locator("html")).toHaveAttribute("data-theme", "classic");
  await expect(page.locator("html")).toHaveAttribute("data-mode", "dark");
  await expect(page.getByTestId("color-mode-toggle")).toHaveAccessibleName("Basculer mode clair / sombre");
  expect(await stageHeight(page)).toBeCloseTo(220, 0);

  // Bascule pendant le stream SSE : le tour se termine normalement.
  await page.getByLabel("Action du joueur").fill("Je m'approche du comptoir.");
  await page.getByRole("button", { name: "Envoyer", exact: true }).click();
  await expect(page.getByTestId("live-turn")).toBeVisible();
  await setMode(page, "light");
  await chooseTheme(page, "Chronique JRPG", "jrpg-vn");
  // UI-01 (M9) : jrpg-vn = Visual Novel plein écran ; le tour en cours se lit dans la boîte de dialogue.
  await expect(page.getByTestId("vn-viewport")).toBeVisible();
  await expect(page.getByTestId("vn-dialog")).toContainText(/Julien|Narration/);
  await expect(page.getByTestId("vn-viewport")).not.toHaveAttribute("data-active-node", t1, { timeout: 30_000 });
  await page.getByTestId("dock-xray").click();
  await expect(page.getByTestId("vn-xray-drawer").getByTestId("xray-panel").locator("header"))
    .toContainText("committed", { timeout: 30_000 });
  await page.keyboard.press("Escape");
  await expect(page.locator("html")).toHaveAttribute("data-layout", "vn");
  expect(await stageHeight(page)).toBeCloseTo(1000, 0); // 100vh

  // Bascule pendant la lecture TTS : le même segment continue.
  const now = page.getByTestId("audio-now");
  await expect(now).toContainText("1/2 · Julien", { timeout: 60_000 });
  await chooseTheme(page, "Classique", "classic");
  await setMode(page, "dark");
  await expect(now).toContainText("1/2 · Julien");
  await expect(page.getByTestId("audio-player").getByRole("button", { name: "Pause", exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-layout", "feed");

  // Persistance et anti-FOUC : le couple est restauré par le script inline, avant le rendu React.
  await chooseTheme(page, "Chronique JRPG", "jrpg-vn");
  await setMode(page, "light");
  expect(await page.evaluate(() => [localStorage.getItem("better-silly.theme"), localStorage.getItem("better-silly.mode")]))
    .toEqual(["jrpg-vn", "light"]);
  // React neutralisé (module vide) : seul le script inline de index.html peut poser les attributs.
  await page.route("**/src/main.tsx", (route) =>
    route.fulfill({ status: 200, contentType: "text/javascript", body: "export {};" }));
  await page.reload({ waitUntil: "domcontentloaded" });
  expect(await page.evaluate(() => ({ ...document.documentElement.dataset }))).toEqual(
    { theme: "jrpg-vn", mode: "light", layout: "vn" });
  await page.unroute("**/src/main.tsx");
  // Rechargement complet : l'application redémarre dans le couple enregistré, polarité CSS effective.
  await page.reload();
  await expect(page.getByTestId("theme-switcher")).toHaveAttribute("data-theme-id", "jrpg-vn");
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme)).toBe("light");
});

test("Audit visuel comparatif 2×2 — classic / jrpg-vn × sombre / clair", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("Chronique des Égouts"));
  const t1 = await playTurnApi(api, campaign.rootId, "Je pousse la porte de la boutique.");
  const t2 = await playTurnApi(api, t1, "Je pose trois pièces d'argent sur le comptoir.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t2}`).click();
  await expect(page.getByTestId("sprite-Julien").locator("img")).toHaveCount(3);
  mkdirSync(AUDIT_DIR, { recursive: true });

  // UI-01 (M9) : jrpg-vn = Visual Novel plein écran (100vh, aucune colonne) ; classic = layout 3 colonnes.
  const matrix = [
    { file: "01_classic_dark.png", theme: ["Classique", "classic"], mode: "dark", stage: 220, vn: false },
    { file: "02_classic_light.png", theme: ["Classique", "classic"], mode: "light", stage: 220, vn: false },
    { file: "03_jrpg_vn_dark.png", theme: ["Chronique JRPG", "jrpg-vn"], mode: "dark", stage: 1000, vn: true },
    { file: "04_jrpg_vn_light.png", theme: ["Chronique JRPG", "jrpg-vn"], mode: "light", stage: 1000, vn: true },
  ] as const;
  for (const combo of matrix) {
    await chooseTheme(page, combo.theme[0], combo.theme[1]);
    await setMode(page, combo.mode);
    await expect(page.locator("html")).toHaveAttribute("data-layout", combo.vn ? "vn" : "feed");
    expect(await stageHeight(page)).toBeCloseTo(combo.stage, 0);
    // Contrats de test invariants par mise en page : mêmes data-testid quel que soit le mode clair / sombre.
    const ids = combo.vn
      ? ["vn-viewport", "vn-stage", "sprite-Julien", "vn-dialog", "vn-dock", "vn-dialog-nameplate", "theme-switcher",
         "color-mode-toggle"]
      : ["nav-panel", "feed-panel", "xray-panel", "vn-stage", "sprite-Julien", "audio-player", `feed-node-${t2}`,
         `nav-node-${t2}`, "theme-switcher", "color-mode-toggle"];
    for (const id of ids) {
      await expect(page.getByTestId(id)).toBeVisible();
    }
    for (const id of combo.vn ? ["nav-panel", "feed-panel", "xray-panel"] : ["vn-viewport", "vn-dialog"]) {
      await expect(page.getByTestId(id)).toHaveCount(0);
    }
    await expect(page.getByTestId("vn-nameplate")).toHaveCount(0); // cartouches du fil : seulement dans le Log (VN)
    await expect(page.getByTestId("vn-next")).toHaveCount(0);
    // Polarité effective : couleur de fond calculée cohérente avec le mode.
    const luminance = await page.evaluate(() => {
      const [r, g, b] = getComputedStyle(document.body).backgroundColor.match(/\d+(\.\d+)?/g)!.map(Number);
      return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
    });
    expect(combo.mode === "dark" ? luminance < 0.2 : luminance > 0.8).toBe(true);
    await page.mouse.move(0, 0);
    await page.screenshot({ path: join(AUDIT_DIR, combo.file), animations: "disabled" });
  }
});

test("Thème externe data/themes/*.json : chargé, listé, appliqué en clair et en sombre", async ({ page }) => {
  const { DATA_DIR } = await import("./fixtures/app");
  const { mkdirSync: mkdir, writeFileSync, rmSync } = await import("node:fs");
  const dir = join(DATA_DIR, "themes");
  mkdir(dir, { recursive: true });
  writeFileSync(join(dir, "aube.json"), JSON.stringify({
    id: "aube", label: "Aube", description: "Lever de soleil pastel.", layoutMode: "feed",
    accentPreview: ["#1b1420", "#2a2030", "#ff9e64"],
    tokens: { "--bg-canvas": ["#fff7f0", "#1b1420"], "--accent-primary": ["#c2410c", "#ff9e64"] },
  }));
  writeFileSync(join(dir, "pirate.json"), JSON.stringify({
    id: "pirate", label: "Pirate", accentPreview: ["#000000", "#000000", "#000000"],
    tokens: { "--bg-canvas": "red; } body { display: none" },
  }));
  try {
    await page.goto("/");
    await page.getByTestId("theme-switcher").getByRole("button").click();
    await expect(page.getByRole("option", { name: /Aube/ })).toContainText("externe");
    await expect(page.getByRole("option", { name: /Pirate/ })).toHaveCount(0); // rejeté par le backend
    await page.getByRole("option", { name: /Aube/ }).click();
    await setMode(page, "dark");
    const background = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(await background()).toBe("rgb(27, 20, 32)"); // #1b1420 (sombre)
    await setMode(page, "light");
    expect(await background()).toBe("rgb(255, 247, 240)"); // #fff7f0 (clair) : light-dark() compilé
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
