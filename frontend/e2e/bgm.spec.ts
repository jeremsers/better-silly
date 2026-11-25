/**
 * Musique d'ambiance adaptative — v1.2.0-bgm (BGM-05).
 *
 * Backend réel (bge-m3 CPU pour la résolution, Sidecar, TTS Kokoro), moteurs simulés (llama-server, ComfyUI avec
 * checkpoint ACE-Step). Vérifie : `bgm_cue` au changement de scène, lecture WebAudio dans Chromium, auto-ducking
 * pendant le TTS, navigation Quick-Load, barre BGM en `classic` / `jrpg-vn` clair / sombre, forge d'une boucle via
 * la modale Pause & Forge. Captures : `BGM_AUDIT_DIR` (ex. `../tech_specs/v1.2.0-bgm_ui_audit`), sinon
 * `test-results/bgm-audit/`.
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { toneWav } from "./fixtures/audio";
import { createCampaign, DATA_DIR, expect, openSession, playTurnApi, test } from "./fixtures/app";

const AUDIT_DIR = process.env.BGM_AUDIT_DIR ?? join("test-results", "bgm-audit");
const unique = (label: string) => `${label} ${Date.now().toString(36)}`;

/** Bibliothèque globale : une ambiance de boutique nocturne et une musique de combat. */
function installLibrary(): void {
  const dir = join(DATA_DIR, "assets", "bgm", "global");
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, "boutique_nuit.wav"), toneWav(6, 220));
  writeFileSync(join(dir, "combat.wav"), toneWav(6, 330));
  writeFileSync(join(dir, "index.json"), JSON.stringify({ tracks: [
    { track_id: "boutique_nuit", title: "Boutique de Julien — Pluie nocturne", file: "boutique_nuit.wav",
      tags: "Boutique de Julien la nuit, night shop, soft rain, quiet piano, calm mystery", tension_range: [0, 0.6] },
    { track_id: "combat", title: "Fracas des lames", file: "combat.wav",
      tags: "epic battle drums, sword fight, brass, intense climax", tension_range: [0.7, 1] },
  ] }));
}

async function chooseTheme(page: Page, label: string, id: string, mode: "dark" | "light"): Promise<void> {
  await page.getByTestId("theme-switcher").getByRole("button").click();
  await page.getByRole("option", { name: new RegExp(label) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", id);
  if ((await page.locator("html").getAttribute("data-mode")) !== mode) await page.getByTestId("color-mode-toggle").click();
  await expect(page.locator("html")).toHaveAttribute("data-mode", mode);
}

test.beforeAll(installLibrary);

test("bgm_cue au changement de scène, lecture WebAudio, auto-ducking pendant le TTS et Quick-Load",
  async ({ page, api }) => {
    const campaign = await createCampaign(api, unique("BGM"));
    await openSession(page, campaign.title);
    const bar = page.getByTestId("bgm-bar");
    await expect(bar).toHaveAttribute("data-track", ""); // racine : pas encore de scène, silence
    await expect(page.getByTestId("bgm-title")).toHaveText("Aucune musique pour cette scène");

    // Tour joué depuis l'interface : le Sidecar ouvre la scène, `bgm_cue` arrive après `turn_committed`.
    const cueSeen = page.waitForResponse((r) => r.url().endsWith("/turns/execute"));
    await page.getByLabel("Action du joueur").fill("J'entre dans la boutique sous la pluie.");
    await page.getByRole("button", { name: "Envoyer", exact: true }).click();
    const body = await (await cueSeen).text();
    expect(body.indexOf("event: bgm_cue")).toBeGreaterThan(body.indexOf("event: turn_committed"));
    await expect(bar).toHaveAttribute("data-track", "boutique_nuit", { timeout: 30_000 });
    await expect(page.getByTestId("bgm-title")).toHaveText("Boutique de Julien — Pluie nocturne");
    await expect(bar).toHaveAttribute("data-state", "playing"); // AudioContext réel de Chromium, piste décodée

    // Réplique TTS : la musique est atténuée, puis remonte à la fin de la lecture.
    await expect(page.getByTestId("audio-now")).toContainText("1/2 · Julien", { timeout: 60_000 });
    await expect(bar).toHaveAttribute("data-ducked", "true");
    await page.getByTestId("audio-player").getByRole("button", { name: "Arrêter" }).click();
    await expect(bar).toHaveAttribute("data-ducked", "false");

    // Quick-Load : retour à la racine (silence) puis au tour (même piste), sans relancer de tour.
    const turnNode = await page.getByTestId("xray-panel").getAttribute("data-active-node");
    await page.getByTestId(`nav-node-${campaign.rootId}`).click();
    await expect(bar).toHaveAttribute("data-track", "");
    await page.getByTestId(`nav-node-${turnNode}`).click();
    await expect(bar).toHaveAttribute("data-track", "boutique_nuit");
    await expect(bar).toHaveAttribute("data-state", "playing");
  });

test("Barre BGM en classic / jrpg-vn, clair / sombre — captures", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("BGM thèmes"));
  const t1 = await playTurnApi(api, campaign.rootId, "J'entre dans la boutique sous la pluie.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t1}`).click();
  const bar = page.getByTestId("bgm-bar");
  await expect(bar).toHaveAttribute("data-track", "boutique_nuit");
  mkdirSync(AUDIT_DIR, { recursive: true });
  const combos = [
    ["Classique", "classic", "dark", "01_bgm_classic_dark.png"],
    ["Classique", "classic", "light", "02_bgm_classic_light.png"],
    ["Chronique JRPG", "jrpg-vn", "dark", "03_bgm_jrpg_vn_dark.png"],
    ["Chronique JRPG", "jrpg-vn", "light", "04_bgm_jrpg_vn_light.png"],
  ] as const;
  for (const [label, id, mode, file] of combos) {
    await chooseTheme(page, label, id, mode);
    // UI-01 (M9) : en Visual Novel plein écran, la barre BGM vit dans le tiroir Audio du dock (toujours monté).
    if (id === "jrpg-vn") await page.getByTestId("dock-audio").click();
    await expect(bar).toBeVisible();
    await expect(bar).toHaveAttribute("data-track", "boutique_nuit");
    await expect(bar.getByRole("slider", { name: "Volume BGM" })).toBeVisible();
    await expect(bar.getByRole("checkbox", { name: "Auto-ducking" })).toBeChecked();
    await page.mouse.move(0, 0);
    await page.screenshot({ path: join(AUDIT_DIR, file), animations: "disabled" });
    if (id === "jrpg-vn") await page.keyboard.press("Escape");
  }
  // Volume persisté, indépendant du TTS.
  await page.getByTestId("dock-audio").click();
  await bar.getByRole("slider", { name: "Volume BGM" }).fill("0.3");
  expect(await page.evaluate(() => localStorage.getItem("better-silly.bgm.volume"))).toBe("0.3");
});

test("Forge d'une boucle musicale via la modale Pause & Forge, indexée pour la scène", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("Forge BGM"));
  const t1 = await playTurnApi(api, campaign.rootId, "J'entre dans la boutique sous la pluie.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t1}`).click();
  await page.getByRole("button", { name: /Pause & Forge/ }).click();
  const modal = page.getByRole("dialog", { name: "Pause & Forge" });
  await expect(modal.getByTestId("forge-status")).toContainText("ComfyUI mock-0.0 disponible");
  await expect(modal.getByTestId("forge-bgm")).toContainText("Modèle : ace_step_v1_3.5b.safetensors");
  // Musique seule : on décoche personnages et décor proposés par défaut.
  for (const box of await modal.locator("fieldset").first().getByRole("checkbox").all()) {
    if (await box.isChecked() && !(await box.isDisabled())) {
      const label = await box.evaluate((el) => el.closest("label")?.textContent ?? "");
      if (!["neutre", "méfiant", "agacé", "amusé", "surpris", "tendu", "hostile"].includes(label.trim())) await box.uncheck();
    }
  }
  const decor = modal.getByLabel("Générer le décor de la scène");
  if (await decor.isChecked()) await decor.uncheck();
  await modal.getByLabel("Forger une boucle musicale pour la scène").check();
  await expect(modal.getByLabel("Scène de la musique")).toHaveValue("Boutique de Julien, nuit");
  await modal.getByLabel("Style musical").fill("melancholic piano, soft rain, nocturnal shop");
  await modal.getByRole("button", { name: "Lancer la forge" }).click();
  await expect(modal.getByTestId("forge-steps")).toContainText("Musique — Boutique de Julien, nuit");
  await expect(modal.getByRole("status")).toContainText("Assets générés", { timeout: 30_000 });
  await page.mouse.move(0, 0);
  mkdirSync(AUDIT_DIR, { recursive: true });
  await page.screenshot({ path: join(AUDIT_DIR, "05_forge_bgm.png"), animations: "disabled" });

  // Piste forgée : OGG Vorbis indexé dans la bibliothèque de session, servi par /assets/files.
  const catalog = await (await api.get(`/sessions/${campaign.sessionId}/bgm`)).json();
  const forged = catalog.tracks.find((t: { scope: string }) => t.scope === "session");
  expect(forged.track_id).toMatch(/^bgm_boutique_de_julien/);
  expect(forged.source).toBe("comfyui_ace_step");
  const file = await api.get(forged.url);
  expect(file.headers()["content-type"]).toBe("audio/ogg");
  expect((await file.body()).subarray(0, 4).toString("ascii")).toBe("OggS");
});
