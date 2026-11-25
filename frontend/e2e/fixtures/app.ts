/**
 * Fixtures des tests fonctionnels : garde d'erreurs navigateur (pageerror, console.error, HTTP 5xx), accès direct à
 * l'API du backend de test et mise en place d'une campagne avec sprites paper-doll et décor.
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { test as base, expect, type APIRequestContext, type Page } from "@playwright/test";
import { decor, spriteBase, spriteExpression, spriteOutfit } from "./png";

const REPO = fileURLToPath(new URL("../../../", import.meta.url));
export const BACKEND_URL = "http://127.0.0.1:8010";
export const DATA_DIR = join(REPO, "data", "playwright");
// Captures de contrôle : `test-results/ui-audit/` par défaut (les audits versionnés de tech_specs/ ne sont jamais
// écrasés par un simple run) ; `UI_AUDIT_DIR=../tech_specs/<audit>` pour régénérer un audit explicitement.
export const AUDIT_DIR = process.env.UI_AUDIT_DIR ?? join(REPO, "frontend", "test-results", "ui-audit");
export const SCENE = "Boutique de Julien, nuit";

export interface Campaign {
  sessionId: string;
  title: string;
  rootId: string;
  julien: string;
  mara: string;
}

interface Guard {
  pageErrors: string[];
  consoleErrors: string[];
  serverErrors: string[];
}

export const test = base.extend<{ guard: Guard; api: APIRequestContext; classicLayout: boolean; layoutPin: void }>({
  // UI-01 (M9) : l'application démarre en Visual Novel plein écran (`jrpg-vn`). Les parcours historiques testent le
  // layout 3 colonnes : sans préférence enregistrée, `classic` est épinglé. `test.use({ classicLayout: false })`
  // teste le vrai lancement (e2e/vn_fullscreen.spec.ts).
  classicLayout: [true, { option: true }],
  layoutPin: [
    async ({ page, classicLayout }, use) => {
      if (classicLayout) {
        await page.addInitScript(() => {
          try {
            if (!localStorage.getItem("better-silly.theme")) localStorage.setItem("better-silly.theme", "classic");
          } catch {
            /* stockage inaccessible */
          }
        });
      }
      await use();
    },
    { auto: true },
  ],
  api: async ({ playwright }, use) => {
    const context = await playwright.request.newContext({ baseURL: BACKEND_URL });
    await use(context);
    await context.dispose();
  },
  // Garde automatique : aucun test ne doit produire d'erreur JavaScript, de console.error ni de réponse 5xx.
  guard: [
    async ({ page }, use) => {
      const guard: Guard = { pageErrors: [], consoleErrors: [], serverErrors: [] };
      page.on("pageerror", (error) => guard.pageErrors.push(error.message));
      page.on("console", (message) => {
        if (message.type() === "error") guard.consoleErrors.push(message.text());
      });
      page.on("response", (response) => {
        if (response.status() >= 500) guard.serverErrors.push(`${response.status()} ${response.url()}`);
      });
      await use(guard);
      expect(guard.pageErrors, "erreurs JavaScript (pageerror)").toEqual([]);
      expect(guard.consoleErrors, "console.error navigateur").toEqual([]);
      expect(guard.serverErrors, "réponses HTTP 5xx").toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

export async function screenshot(page: Page, name: string): Promise<void> {
  mkdirSync(AUDIT_DIR, { recursive: true });
  await page.screenshot({ path: join(AUDIT_DIR, name), fullPage: false, animations: "disabled" });
}

function writeAsset(relative: string, data: Buffer | string): void {
  const path = join(DATA_DIR, "assets", relative);
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, data);
}

/** Session à deux personnages : Julien (sprites base + tenue + expressions) et Mara (sans art), décor indexé. */
export async function createCampaign(api: APIRequestContext, title: string): Promise<Campaign> {
  const response = await api.post("/sessions", {
    data: {
      title,
      entities: [
        { name: "Julien", invariants: { core_traits: ["Méfiant", "Cupide"], appearance: "1boy, merchant" },
          initial_state: { location: "Boutique", inventaire: { cle_rouillee: { qty: 1 } } },
          initial_agendas: { vendre_cle: { objective: "Vendre la clé", progress: 0.2, threshold: 0.8 } } },
        { name: "Mara", invariants: { core_traits: ["Audacieuse"] }, initial_state: { location: "Ruelle" } },
      ],
    },
  });
  expect(response.status()).toBe(201);
  const boot = await response.json();
  const sessionId: string = boot.session.id;
  const julien: string = boot.entities.find((e: { name: string }) => e.name === "Julien").id;
  const mara: string = boot.entities.find((e: { name: string }) => e.name === "Mara").id;
  const url = (rel: string) => `/assets/files/${sessionId}/${rel}?v=e2e`;
  writeAsset(`${sessionId}/${julien}/base.png`, spriteBase([96, 62, 40, 255]));
  writeAsset(`${sessionId}/${julien}/outfit_manteau.png`, spriteOutfit([58, 74, 120, 255]));
  writeAsset(`${sessionId}/${julien}/expr_neutre.png`, spriteExpression("neutre"));
  writeAsset(`${sessionId}/${julien}/expr_méfiant.png`, spriteExpression("méfiant"));
  writeAsset(`${sessionId}/decors/boutique.png`, decor());
  writeAsset(`${sessionId}/decors/index.json`, JSON.stringify({
    [SCENE]: { url: url("decors/boutique.png"), prompt: "dark shop, rain", seed: 1, job_id: "e2e" },
  }));
  const patch = await api.patch(`/entities/${julien}`, {
    data: { sprite_manifest: {
      base: url(`${julien}/base.png`),
      outfits: { manteau: url(`${julien}/outfit_manteau.png`) },
      expressions: { neutre: url(`${julien}/expr_neutre.png`), "méfiant": url(`${julien}/expr_méfiant.png`) },
      default_outfit: "manteau", seed: 1,
    } },
  });
  expect(patch.ok()).toBeTruthy();
  return { sessionId, title, rootId: boot.root_node.node_id, julien, mara };
}

/** Tour joué directement sur l'API (SSE lu en entier), puis attente du commit du Sidecar. */
export async function playTurnApi(api: APIRequestContext, parent: string, text: string): Promise<string> {
  const response = await api.post("/turns/execute", { data: { parent_node_id: parent, user_input: text } });
  expect(response.ok()).toBeTruthy();
  const frame = (await response.text()).split("\n\n").find((f) => f.includes("event: turn_committed"));
  expect(frame, "turn_committed").toBeTruthy();
  const nodeId: string = JSON.parse(frame!.split("data: ")[1]).node.node_id;
  await expect.poll(async () => (await (await api.get(`/nodes/${nodeId}`)).json()).node.sidecar_status,
    { timeout: 30_000 }).toBe("committed");
  return nodeId;
}

/** Ouvre l'application et sélectionne la session par son titre. */
export async function openSession(page: Page, title: string): Promise<void> {
  await page.goto("/");
  const select = page.locator("#session-select");
  await expect(select.locator("option", { hasText: title })).toHaveCount(1);
  await select.selectOption({ label: title });
}

/** Envoie une action depuis la barre de saisie et attend le nouveau nœud actif (statut committed). */
export async function sendAction(page: Page, text: string): Promise<void> {
  const before = await page.getByTestId("xray-panel").getAttribute("data-active-node");
  await page.getByLabel("Action du joueur").fill(text);
  await page.getByRole("button", { name: "Envoyer", exact: true }).click();
  await expect(page.getByTestId("xray-panel")).not.toHaveAttribute("data-active-node", before ?? "");
  await expect(page.getByTestId("xray-panel").locator("header")).toContainText("committed", { timeout: 30_000 });
  await expect(page.getByTestId("actions-lock")).toHaveCount(0); // Sidecar committed : Fork / Multi-Roll libres
}
