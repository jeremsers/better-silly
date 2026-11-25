/**
 * Captures Visual Novel plein écran sur session réelle (gemma-4 + bge-m3), lancées par
 * `tests/e2e/real_extensions_run.py` via `playwright.real.config.ts`. Hors de la suite Playwright par défaut.
 */
import { mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Page } from "@playwright/test";

const scenario = JSON.parse(readFileSync(process.env.REAL_SCENARIO ?? "", "utf-8")) as { title: string; node: string };
const AUDIT_DIR = process.env.VN_AUDIT_DIR ?? join("test-results", "vn-real");

async function shot(page: Page, file: string) {
  mkdirSync(AUDIT_DIR, { recursive: true });
  await page.mouse.move(0, 0);
  await page.screenshot({ path: join(AUDIT_DIR, file), animations: "disabled" });
}

test("Session réelle : Visual Novel plein écran, 4 choix du World Updater, X-Ray et Forge", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("data-layout", "vn");
  await page.locator("#session-select").selectOption({ label: scenario.title });
  await page.getByTestId("dock-tree").click();
  await page.getByTestId("vn-tree-drawer").getByTestId(`nav-node-${scenario.node}`).click();
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("vn-viewport")).toHaveAttribute("data-active-node", scenario.node);
  await page.getByRole("button", { name: "Réplique suivante" }).click();
  await shot(page, "real_01_vn_fullscreen.png");

  await page.getByRole("switch", { name: "Mode Flemme (4 choix)" }).check();
  await expect(page.getByTestId("choice-overlay").locator(".vn-axis-badge")).toHaveCount(4);
  await shot(page, "real_02_vn_low_input_choices.png");

  await page.getByTestId("dock-xray").click();
  await page.getByTestId("vn-xray-drawer").getByRole("tab", { name: "World State" }).click();
  await shot(page, "real_03_vn_xray_world_state.png");
  await page.keyboard.press("Escape");

  await page.getByTestId("dock-log").click();
  await expect(page.getByRole("dialog", { name: "Journal" })).toBeVisible();
  await shot(page, "real_04_vn_log.png");
});
