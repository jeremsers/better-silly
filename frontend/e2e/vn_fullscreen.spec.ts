/**
 * Visual Novel plein écran & mode « Flemme / Low-Input » — v1.4.0-extensions (UI-01, M9).
 *
 * Vrai lancement (`classicLayout: false`) : thème `jrpg-vn`, scène 100vw × 100vh sans colonne permanente, boîte de
 * dialogue ancrée, dock d'outils, modales et tiroirs vitrés, 4 cartes de choix (World Updater simulé), saisie libre
 * avec Sublimer en 1 clic, bruitage SSE `sfx` (backend réel, bge-m3 CPU). Captures : `VN_AUDIT_DIR`
 * (ex. `../tech_specs/v1.4.0-extensions_ui_audit`), sinon `test-results/vn-audit/`.
 */
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { createCampaign, expect, openSession, playTurnApi, test } from "./fixtures/app";

const AUDIT_DIR = process.env.VN_AUDIT_DIR ?? join("test-results", "vn-audit");
const unique = (label: string) => `${label} ${Date.now().toString(36)}`;

test.use({ classicLayout: false });

async function capture(page: Page, file: string): Promise<void> {
  mkdirSync(AUDIT_DIR, { recursive: true });
  await page.mouse.move(0, 0);
  await page.screenshot({ path: join(AUDIT_DIR, file), animations: "disabled" });
}

async function vnSession(page: Page, api: Parameters<typeof createCampaign>[0], label: string) {
  const campaign = await createCampaign(api, unique(label));
  const t1 = await playTurnApi(api, campaign.rootId, "Je pousse la porte de la boutique.");
  const t2 = await playTurnApi(api, t1, "Je pose trois pièces d'argent sur le comptoir.");
  await openSession(page, campaign.title);
  await expect(page.getByTestId("vn-viewport")).toHaveAttribute("data-active-node", campaign.rootId);
  return { campaign, t1, t2 };
}

test("Lancement en Visual Novel plein écran : scène 100vw × 100vh, boîte de dialogue, aucun panneau permanent",
  async ({ page, api }) => {
    const campaign = await createCampaign(api, unique("VN plein écran"));
    const t1 = await playTurnApi(api, campaign.rootId, "Je pousse la porte de la boutique.");
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "jrpg-vn");
    await expect(page.locator("html")).toHaveAttribute("data-layout", "vn");
    await expect(page.getByTestId("vn-title")).toBeVisible();
    await openSession(page, campaign.title);

    // Quick-Load vers le tour joué : depuis l'arbre (tiroir), puis fermeture au clavier.
    await page.getByTestId("dock-tree").click();
    await page.getByTestId("vn-tree-drawer").getByTestId(`nav-node-${t1}`).click();
    await expect(page.getByTestId("vn-viewport")).toHaveAttribute("data-active-node", t1);
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("vn-tree-drawer")).toHaveAttribute("data-open", "false");

    const viewport = page.viewportSize()!;
    const stage = (await page.getByTestId("vn-stage").boundingBox())!;
    expect([stage.x, stage.y, stage.width, stage.height]).toEqual([0, 0, viewport.width, viewport.height]);
    for (const id of ["col-left", "col-center", "col-right", "nav-panel", "feed-panel"]) {
      await expect(page.getByTestId(id)).toHaveCount(0);
    }
    await expect(page.getByTestId("sprite-Julien")).toBeVisible();
    const dialog = (await page.getByTestId("vn-dialog").boundingBox())!;
    expect(dialog.width).toBeLessThanOrEqual(1120);
    expect(dialog.y + dialog.height).toBeGreaterThan(viewport.height - 40); // ancrée en bas
    await expect(page.getByTestId("vn-dock").getByRole("button"))
      .toHaveText([/Log/, /Arbre/, /Entités/, /Forge/, /Campagnes/, /X-Ray/, /Audio/, /Mode/]);

    // Feuilleter le tour : joueur, puis Julien (nameplate dynamique), puis narration.
    await expect(page.getByTestId("vn-dialog-nameplate")).toHaveText("Vous");
    await page.getByRole("button", { name: "Réplique suivante" }).click();
    await expect(page.getByTestId("vn-dialog-nameplate")).toHaveText("Julien");
    await expect(page.getByTestId("vn-dialog-line")).toContainText("Vous revoilà");
    await capture(page, "01_vn_fullscreen_dark.png");
  });

test("Mode « Flemme » : 4 cartes pondérées, envoi en 1 clic, crayon vers la saisie libre et Sublimer", async ({ page, api }) => {
  const { t2 } = await vnSession(page, api, "VN Flemme");
  await page.getByTestId("dock-tree").click();
  await page.getByTestId("vn-tree-drawer").getByTestId(`nav-node-${t2}`).click();
  await page.keyboard.press("Escape");

  await page.getByRole("switch", { name: "Mode Flemme (4 choix)" }).check();
  const overlay = page.getByTestId("choice-overlay");
  await expect(overlay).toHaveAttribute("data-source", "llm");
  await expect(overlay.locator(".vn-axis-badge")).toHaveText(["Raison", "Empathie", "Audace", "Détour"]);
  await capture(page, "02_vn_low_input_choices.png");

  // Crayon : copie dans la saisie libre, Sublimer à 1 clic (prévisualisation éditable).
  await overlay.getByRole("button", { name: "Éditer : Rassurer le marchand" }).click();
  await expect(page.getByLabel("Action du joueur")).toHaveValue("Je ne vous veux aucun mal, Julien.");
  await page.getByRole("button", { name: "✨ Sublimer" }).click();
  await expect(page.getByTestId("sublimation-preview")).toBeVisible();
  await capture(page, "03_vn_low_input_sublimate.png");
  await page.getByRole("button", { name: "Rejeter" }).click();

  // Clic principal : envoi immédiat ; `choices` clôt le flux (Sidecar terminé pendant l'attente BGM).
  const turn = page.waitForResponse((r) => r.url().endsWith("/turns/execute"));
  await overlay.getByRole("button", { name: /^Audace — Exiger la clé/ }).click();
  const response = await turn;
  expect(response.request().postDataJSON().user_input).toBe("Donnez-moi cette clé, maintenant.");
  const body = await response.text();
  expect(body.indexOf("event: choices")).toBeGreaterThan(body.indexOf("event: turn_committed"));
  await expect(page.getByTestId("vn-viewport")).not.toHaveAttribute("data-active-node", t2);
  await expect(page.getByTestId("choice-overlay")).toBeVisible({ timeout: 30_000 }); // nouveaux choix du tour
  await expect(page.getByRole("button", { name: "Initiative PNJ" })).toBeEnabled();

  // Saisie libre toujours disponible : une porte qui grince déclenche un bruitage SSE résolu sur CPU.
  const free = page.waitForResponse((r) => r.url().endsWith("/turns/execute"));
  await page.getByLabel("Action du joueur").fill("J'ouvre doucement la porte de l'arrière-boutique.");
  await page.getByRole("button", { name: "Envoyer", exact: true }).click();
  const stream = await (await free).text();
  expect(stream).toContain("event: sfx");
  expect(stream).toContain('"sfx_id": "door_creak"');
});

test("Modales et tiroirs vitrés : Log, Arbre, X-Ray, Audio, Entités, Forge, Campagnes — Esc et clic extérieur",
  async ({ page, api }) => {
    const { t2 } = await vnSession(page, api, "VN Outils");
    await page.getByTestId("dock-tree").click();
    const tree = page.getByTestId("vn-tree-drawer");
    await expect(tree).toHaveAttribute("data-open", "true");
    await tree.getByTestId(`nav-node-${t2}`).click();
    await capture(page, "04_vn_tree_drawer.png");
    await page.locator(".vn-veil").click({ position: { x: 1200, y: 400 } });
    await expect(tree).toHaveAttribute("data-open", "false");

    await page.getByTestId("dock-log").click();
    const log = page.getByRole("dialog", { name: "Journal" });
    await expect(log.getByTestId(`feed-node-${t2}`)).toBeVisible();
    await log.getByLabel("Rechercher dans le journal").fill("pièces");
    await expect(log.locator('[data-testid^="feed-node-"]')).toHaveCount(1);
    await capture(page, "05_vn_log_modal.png");
    await page.keyboard.press("Escape");
    await expect(log).toHaveCount(0);

    await page.getByTestId("dock-xray").click();
    const xray = page.getByTestId("vn-xray-drawer");
    await xray.getByRole("tab", { name: "Mémoire" }).click();
    await expect(xray.getByTestId("epistemic-memory")).toBeVisible();
    await capture(page, "06_vn_xray_drawer.png");
    await page.keyboard.press("Escape");

    await page.getByTestId("dock-audio").click();
    await expect(page.getByTestId("vn-audio-drawer").getByTestId("bgm-bar")).toBeVisible();
    await expect(page.getByTestId("vn-audio-drawer").getByTestId("sfx-controls")).toBeVisible();
    await page.keyboard.press("Escape");

    await page.getByTestId("dock-forge").click();
    await expect(page.getByRole("tab", { name: "Forger avec l'IA (Interne)" })).toHaveAttribute("aria-selected", "true");
    await capture(page, "07_vn_forge_modal.png");
    await page.keyboard.press("Escape");
    await page.getByTestId("dock-campaigns").click();
    await expect(page.getByRole("dialog", { name: "Gestionnaire de campagnes" })).toBeVisible();
    await page.keyboard.press("Escape");
    await page.getByTestId("dock-entities").click();
    await expect(page.getByRole("dialog").first()).toBeVisible();
    await page.keyboard.press("Escape");

    // Polarité claire (Grimoire) : même structure plein écran.
    await page.getByTestId("color-mode-toggle").click();
    await expect(page.locator("html")).toHaveAttribute("data-mode", "light");
    await capture(page, "08_vn_fullscreen_light.png");
    // Mode : retour à la vue Studio (classic, 3 colonnes).
    await page.getByTestId("dock-mode").click();
    await expect(page.getByTestId("col-left")).toBeVisible();
  });
