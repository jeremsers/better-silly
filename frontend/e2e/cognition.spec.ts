/**
 * Mémoire épistémique « Exocortex-Lite » — v1.3.0-cognition (COG-03).
 *
 * Backend réel (bge-m3 CPU, moteur hybride, défragmentation de lignée, SQLite `rag_trace_json`), moteurs simulés :
 * le faux World Updater indexe la saisie du joueur avec ses témoins (Julien, Mara) et leurs projections colorées.
 * Fenêtre récente du backend E2E : 2 tours (`HISTORY_MAX_TURNS`). Vérifie, dans l'onglet X-Ray « Mémoire » :
 * souvenir rappelé hors Bloc 4 (badge Hop 0, score, wikilinks, points de vue), éviction du Bloc 4, cooldown P38.
 * Captures : `COGNITION_AUDIT_DIR` (ex. `../tech_specs/v1.3.0-cognition_ui_audit`), sinon `test-results/cognition-audit/`.
 */
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { createCampaign, expect, openSession, playTurnApi, test } from "./fixtures/app";

const AUDIT_DIR = process.env.COGNITION_AUDIT_DIR ?? join("test-results", "cognition-audit");
const unique = (label: string) => `${label} ${Date.now().toString(36)}`;

const SECRET = "Je confie à Julien que la fiole de poison bleu est cachée sous le comptoir.";
const TURNS = [
  SECRET,
  "Je commente la pluie battante sur les quais du port.",
  "Je demande des nouvelles du marché aux épices.",
  "Où est la fiole de poison bleu ?",
  "Raconte-moi encore cette histoire de fiole de poison.",
];

async function memoryTab(page: Page, nodeId: string) {
  await page.getByTestId(`nav-node-${nodeId}`).click();
  await expect(page.getByTestId("xray-panel")).toHaveAttribute("data-active-node", nodeId);
  await page.getByTestId("xray-panel").getByRole("tab", { name: "Mémoire" }).click();
  const section = page.getByTestId("epistemic-memory");
  await expect(section).toBeVisible();
  return section;
}

test("X-Ray « Mémoire » : rappel hors Bloc 4, projections colorées, éviction et cooldown", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("Cognition"));
  const ids: string[] = [];
  let parent = campaign.rootId;
  for (const text of TURNS) {
    parent = await playTurnApi(api, parent, text);
    ids.push(parent);
  }

  // Trace persistée (SQLite) et exposée par GET /nodes/{id} : le secret du 1er tour est rappelé au 4e.
  const fourth = (await (await api.get(`/nodes/${ids[3]}`)).json()).memory.rag_trace;
  expect(fourth.injected_node_ids).toContain(ids[0]);
  expect(fourth.injected_node_ids).not.toContain(ids[1]); // Bloc 3 ∩ Bloc 4 = ∅
  expect(fourth.injected_node_ids).not.toContain(ids[2]);
  expect(fourth.evicted_bloc4_count).toBe(2);
  const fifth = (await (await api.get(`/nodes/${ids[4]}`)).json()).memory.rag_trace;
  expect(fifth.cooldown_penalized_ids).toContain(ids[0]); // injecté au tour précédent : période réfractaire

  await openSession(page, campaign.title);
  const section = await memoryTab(page, ids[3]);
  await expect(section.getByText("Mémoire Épistémique & GraphRAG (M8)")).toBeVisible();
  const recalled = section.locator(`[data-testid="rag-memory"][data-node="${ids[0]}"]`);
  await expect(recalled.getByTestId("hop-badge")).toHaveText("Hop 0 (Vecteur + BM25)");
  await expect(recalled).toContainText("fiole de poison bleu");
  await expect(recalled.getByTestId("wikilink").first()).toHaveText("[[Julien]]");
  await expect(recalled.getByTestId("perspective").filter({ hasText: "[Point de vue de Julien]" })).toHaveCount(1);
  // CLN-01 (M9) : le World State situe Mara dans la « Ruelle » ; le recoupement de lieu l'écarte des témoins actifs
  // de la boutique, sa projection colorée reste donc opaque.
  await expect(recalled.getByTestId("perspective").filter({ hasText: "[Point de vue de Mara]" })).toHaveCount(0);
  await expect(section.getByTestId("count-evicted")).toHaveText("2");
  await expect(section).toContainText("En scène : Julien");
  await expect(section).not.toContainText("En scène : Julien, Mara");
  await page.mouse.move(0, 0);
  mkdirSync(AUDIT_DIR, { recursive: true });
  await page.screenshot({ path: join(AUDIT_DIR, "01_xray_memory_recall.png"), animations: "disabled" });

  const cooled = await memoryTab(page, ids[4]);
  await expect(cooled.getByTestId("count-cooldown")).toHaveText("1");
  await page.mouse.move(0, 0);
  await page.screenshot({ path: join(AUDIT_DIR, "02_xray_memory_cooldown.png"), animations: "disabled" });
});
