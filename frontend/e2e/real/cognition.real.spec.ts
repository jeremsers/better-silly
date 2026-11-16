/**
 * Captures X-Ray « Mémoire » sur session réelle (gemma-4 + bge-m3), lancées par `tests/e2e/real_cognition_run.py`
 * via `playwright.real.config.ts`. Hors de la suite Playwright par défaut (moteurs simulés).
 */
import { mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "@playwright/test";

const scenario = JSON.parse(readFileSync(process.env.REAL_SCENARIO ?? "", "utf-8")) as {
  title: string;
  nodes: Record<"isolation" | "recall" | "cooldown", string>;
};
const AUDIT_DIR = process.env.COGNITION_AUDIT_DIR ?? join("test-results", "cognition-real");

test("Session réelle : onglet X-Ray « Mémoire » (isolation épistémique, rappel, cooldown)", async ({ page }) => {
  await page.goto("/");
  const select = page.locator("#session-select");
  await expect(select.locator("option", { hasText: scenario.title })).toHaveCount(1);
  await select.selectOption({ label: scenario.title });
  mkdirSync(AUDIT_DIR, { recursive: true });

  const shots = [["isolation", "real_01_isolation_julien_alone.png"], ["recall", "real_02_recall_out_of_bloc4.png"],
                 ["cooldown", "real_03_cooldown_p38.png"]] as const;
  for (const [key, file] of shots) {
    const nodeId = scenario.nodes[key];
    await page.getByTestId(`nav-node-${nodeId}`).click();
    await expect(page.getByTestId("xray-panel")).toHaveAttribute("data-active-node", nodeId);
    await page.getByTestId("xray-panel").getByRole("tab", { name: "Mémoire" }).click();
    await expect(page.getByTestId("epistemic-memory")).toContainText("Mémoire Épistémique & GraphRAG (M8)");
    await page.mouse.move(0, 0);
    await page.screenshot({ path: join(AUDIT_DIR, file), animations: "disabled" });
  }
});
