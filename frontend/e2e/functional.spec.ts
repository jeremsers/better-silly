/**
 * Tests fonctionnels navigateur — v1.0.0-MVP (Chromium headless).
 *
 * Backend FastAPI réel (SQLite, Sidecar, TTS Kokoro CPU, assets, export/import) ; seuls llama-server et ComfyUI sont
 * simulés (`e2e/servers/mock_engines.py`). Chaque test vérifie l'absence d'erreur JavaScript, de console.error et de
 * réponse 5xx (fixture `guard`). Captures de contrôle : `tech_specs/v1.0.0-MVP_ui_audit/`.
 */
import { join } from "node:path";
import {
  createCampaign,
  expect,
  openSession,
  playTurnApi,
  SCENE,
  screenshot,
  sendAction,
  test,
} from "./fixtures/app";

const unique = (label: string) => `${label} ${Date.now().toString(36)}`;
const activeNode = (page: import("@playwright/test").Page) =>
  page.getByTestId("xray-panel").getAttribute("data-active-node");
const dagNodes = (page: import("@playwright/test").Page) => page.locator('[data-testid^="nav-node-"]');

test("Test 1 — Layout 3 colonnes, tours SSE, DAG, Fork, édition inline et State Diff", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("nav-panel")).toBeVisible();
  await expect(page.getByTestId("feed-panel")).toBeVisible();
  await expect(page.getByTestId("xray-panel")).toBeVisible();

  // Création de la session depuis la colonne gauche : Nœud 0 (Origine) actif.
  const title = unique("Parcours DAG");
  await page.getByLabel("Titre de la nouvelle session").fill(title);
  await page.getByRole("button", { name: "Créer", exact: true }).click();
  await expect(page.locator("#session-select")).toHaveValue(/.+/);
  await expect(page.getByTestId("xray-panel").locator("header")).toContainText("Origine");
  const root = await activeNode(page);

  // Deux tours en streaming SSE : la narration s'affiche, le Sidecar commit l'état.
  await sendAction(page, "J'entre dans la boutique.");
  const t1 = await activeNode(page);
  await expect(page.getByTestId(`feed-node-${t1}`)).toContainText("La pluie martèle la vitrine");
  await sendAction(page, "Je demande la clé rouillée.");
  const t2 = await activeNode(page);
  await expect(page.getByTestId(`feed-node-${t1}`)).toBeVisible();
  await expect(page.getByTestId(`feed-node-${t2}`)).toContainText("Vous revoilà");

  // Graphe SVG : 3 nœuds, lignée active surlignée jusqu'au nœud courant.
  await expect(page.getByRole("tree", { name: "DAG de la session (3 nœuds)" })).toBeVisible();
  await expect(dagNodes(page)).toHaveCount(3);
  for (const id of [root, t1, t2]) await expect(page.getByTestId(`nav-node-${id}`)).toBeVisible();

  // « Fork ici » sur le tour 1 : ancre de branche nommée.
  await page.getByTestId(`nav-node-${t1}`).click();
  await expect(page.getByTestId("xray-panel")).toHaveAttribute("data-active-node", t1!);
  const bubble = page.getByTestId(`feed-node-${t1}`);
  await bubble.getByRole("button", { name: "Fork ici" }).click();
  await bubble.getByLabel("Nom de la nouvelle branche").fill("Variante");
  await bubble.getByRole("button", { name: "Créer la branche" }).click();
  await expect(page.getByTestId("xray-panel")).not.toHaveAttribute("data-active-node", t1!);
  const anchor = await activeNode(page);
  await expect(page.getByTestId("active-node-card")).toContainText("Variante");
  await expect(dagNodes(page)).toHaveCount(4);

  // Édition inline de la narration du tour 1 : nœud frère, l'original reste intact.
  await page.getByTestId(`feed-node-${t1}`).getByRole("button", { name: "Modifier" }).click();
  await page.getByLabel("Modifier la narration").fill("Julien garde le silence et range la clé sous le comptoir.");
  await page.getByRole("button", { name: "Enregistrer en nœud frère" }).click();
  await expect(page.getByTestId("xray-panel")).not.toHaveAttribute("data-active-node", anchor!);
  const sibling = await activeNode(page);
  await expect(page.getByTestId("xray-panel").locator("header")).toContainText("committed", { timeout: 30_000 });
  await expect(page.getByTestId(`feed-node-${sibling}`)).toContainText("range la clé sous le comptoir");
  await expect(dagNodes(page)).toHaveCount(5);
  expect([root, t1, t2, anchor, sibling].every(Boolean) && new Set([root, t1, t2, anchor, sibling]).size).toBe(5);

  // State Diff : nœud frère édité vs tour 2 de la branche d'origine.
  await page.getByRole("button", { name: "Comparer…" }).click();
  const modal = page.getByRole("dialog", { name: "Comparateur de branches" });
  await modal.locator("#diff-target").selectOption(t2!);
  await expect(modal.getByTestId("diff-summary")).toContainText("modification(s)");
  await expect(modal.getByTestId("diff-summary")).toContainText(`ancêtre commun ${root!.slice(0, 8)}`);
  await expect(modal.getByTestId("diff-change").first()).toBeVisible();
  await screenshot(page, "02_dag_and_diff.png");
  await modal.getByRole("button", { name: "Fermer" }).click();
  await expect(modal).toHaveCount(0);
});

test("Test 2 — Stage Visual Novel (calques, assombrissement, décor) et lecteur TTS après validation Critic",
  async ({ page, api }) => {
    const campaign = await createCampaign(api, unique("Stage VN"));
    await openSession(page, campaign.title);
    await expect(page.getByTestId("xray-panel")).toHaveAttribute("data-active-node", campaign.rootId);

    // Pendant le stream : Julien parle (réplique JSONL), Mara est assombrie.
    await page.getByLabel("Action du joueur").fill("Je pousse la porte de la boutique.");
    await page.getByRole("button", { name: "Envoyer", exact: true }).click();
    const julien = page.getByTestId("sprite-Julien");
    const mara = page.getByTestId("sprite-Mara");
    await expect(mara).toHaveAttribute("data-dimmed", "true");
    await expect(julien).toHaveAttribute("data-dimmed", "false");

    // Après commit (distribution reconstruite depuis la lignée) : calques base + tenue + expression du manifeste.
    await expect(page.getByTestId("xray-panel")).not.toHaveAttribute("data-active-node", campaign.rootId);
    await expect(page.getByTestId("xray-panel").locator("header")).toContainText("committed", { timeout: 30_000 });
    const layers = julien.locator("img");
    await expect(layers).toHaveCount(3);
    const sources = await layers.evaluateAll((imgs) => imgs.map((img) => decodeURIComponent((img as HTMLImageElement).src)));
    expect(sources[0]).toContain(`/${campaign.julien}/base.png`);
    expect(sources[1]).toContain(`/${campaign.julien}/outfit_manteau.png`);
    expect(sources[2]).toContain(`/${campaign.julien}/expr_méfiant.png`);
    await expect.poll(() => layers.evaluateAll((imgs) => imgs.every((img) => (img as HTMLImageElement).naturalWidth > 0)))
      .toBe(true);
    await expect(julien).toHaveAttribute("data-expression", "méfiant");
    await expect(julien).toHaveAttribute("data-fallback", "false");
    await expect(julien).toContainText("manteau");
    await expect(julien).toHaveAttribute("data-pos", "left");
    await expect(mara.locator("img")).toHaveCount(0); // pas d'art : silhouette
    await expect(mara).toHaveAttribute("data-pos", "right");

    // Décor de la scène (new_scene_cue du Sidecar) résolu dans l'index des décors, flouté.
    await expect(page.getByTestId("stage-scene")).toHaveText(SCENE);
    const background = page.getByTestId("stage-background");
    await expect(background).toHaveAttribute("src", /decors\/boutique\.png/);
    await expect(background).toHaveClass(/blur/);

    // TTS : libéré par le verdict Critic (pass), synthèse Kokoro CPU, lecture de la réplique de Julien.
    const now = page.getByTestId("audio-now");
    await expect(now).toContainText("1/2 · Julien", { timeout: 60_000 });
    await expect(now).toContainText("Vous revoilà");
    await expect(page.getByTestId("audio-player").getByRole("button", { name: "Pause", exact: true })).toBeVisible();
    await expect(julien).toHaveAttribute("data-speaking", "true");
    await expect(mara).toHaveAttribute("data-dimmed", "true");
    await screenshot(page, "01_stage_and_feed.png");
    await expect(now).toContainText("2/2 · Narration", { timeout: 60_000 }); // segment suivant enchaîné
    await expect(julien).toHaveAttribute("data-speaking", "false");
    await expect(julien).toBeVisible(); // la scène reste en place après la lecture
  });

test("Test 3 — Panneau Modules : mode pur à chaud, tour sans Sidecar, réactivation", async ({ page, api }) => {
  const campaign = await createCampaign(api, unique("Mode pur"));
  const t1 = await playTurnApi(api, campaign.rootId, "J'entre dans la boutique.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t1}`).click();
  await expect(page.getByTestId("vn-stage")).toBeVisible();
  await expect(page.getByTestId("audio-player")).toBeVisible();
  await expect(page.getByRole("button", { name: "✨ Sublimer" })).toBeVisible();

  await page.getByRole("tab", { name: "Modules" }).click();
  const panel = page.getByTestId("module-control-panel");
  await expect(panel).toContainText("8/8 modules optionnels actifs");
  await panel.getByRole("button", { name: "Tout couper (mode pur)" }).click();
  await expect(panel.getByTestId("pure-mode")).toHaveText("Mode pur — Narrateur seul");
  for (const id of ["module_b_sublimator", "module_c_pacing", "module_d_critic", "module_e_world_updater",
    "module_f_tts", "module_f_visuals", "module_f_bgm", "module_f_sfx"]) {
    await expect(panel.getByTestId(`module-${id}`)).toHaveAttribute("data-enabled", "false");
  }
  await expect(panel.getByTestId("module-module_c_narrator")).toHaveAttribute("data-enabled", "true");
  await expect(page.getByTestId("vn-stage")).toHaveCount(0);
  await expect(page.getByTestId("audio-player")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "✨ Sublimer" })).toHaveCount(0);
  await screenshot(page, "03_xray_modules.png");

  // Tour en mode pur : committed d'emblée, état T-1 reporté (carry_over), aucun Sidecar.
  const parentState = (await (await api.get(`/nodes/${t1}`)).json()).state;
  await page.getByLabel("Action du joueur").fill("Je patiente en silence.");
  await page.getByRole("button", { name: "Envoyer", exact: true }).click();
  await expect(page.getByTestId("xray-panel")).not.toHaveAttribute("data-active-node", t1);
  const pure = await activeNode(page);
  const view = await (await api.get(`/nodes/${pure}`)).json();
  expect(view.node.sidecar_status).toBe("committed");
  expect(view.node.xray_metadata.critic.enabled).toBe(false);
  expect(view.state.sidecar_metadata.mode).toBe("carry_over");
  expect(view.state.world_state).toEqual(parentState.world_state);
  expect(view.state.sidecar_metadata.scene).toEqual(parentState.sidecar_metadata.scene);
  await expect(page.getByTestId("actions-lock")).toHaveCount(0);

  // Réactivation à chaud : Stage, lecteur et Sublimateur reviennent.
  await panel.getByRole("button", { name: "Réinitialiser" }).click();
  await expect(panel).toContainText("8/8 modules optionnels actifs");
  await expect(page.getByTestId("vn-stage")).toBeVisible();
  await expect(page.getByTestId("audio-player")).toBeVisible();
  await expect(page.getByRole("button", { name: "✨ Sublimer" })).toBeVisible();
});

test("Test 4 — Export .zip réel et réimport de la campagne via CampaignManagerModal", async ({ page, api }, testInfo) => {
  const campaign = await createCampaign(api, unique("Campagne"));
  const t1 = await playTurnApi(api, campaign.rootId, "J'entre dans la boutique.");
  const t2 = await playTurnApi(api, t1, "Je demande la clé rouillée.");
  await openSession(page, campaign.title);
  await page.getByTestId(`nav-node-${t2}`).click();
  await expect(page.locator('[data-testid^="feed-node-"]')).toHaveCount(3);

  await page.getByRole("button", { name: "💾 Campagnes" }).click();
  const dialog = page.getByRole("dialog", { name: "Gestionnaire de campagnes" });
  const downloading = page.waitForEvent("download");
  await dialog.getByRole("button", { name: `Exporter « ${campaign.title} » (.zip)` }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toMatch(/^Campagne_[a-z0-9_]+_\d{4}-\d{2}-\d{2}\.zip$/i);
  const archive = join(testInfo.outputDir, download.suggestedFilename());
  await download.saveAs(archive);
  await expect(dialog.getByRole("status")).toContainText("Archive téléchargée");

  // Réimport du fichier téléchargé : session homonyme => titre suffixé, session ouverte.
  await dialog.getByLabel("Archive de campagne").setInputFiles(archive);
  await dialog.getByRole("button", { name: "Importer" }).click();
  const summary = dialog.getByTestId("campaign-imported");
  await expect(summary).toContainText(`Session « ${campaign.title} (import 2) » importée et ouverte.`);
  // M8 : le faux World Updater indexe un souvenir par tour (témoins, projections) : 2 souvenirs exportés.
  await expect(summary).toContainText("3 nœuds · 2 entités · 0 méta-pins · 2 souvenirs · 6 assets");
  await screenshot(page, "04_campaign_manager.png");
  await dialog.getByRole("button", { name: "Fermer" }).click();

  // La session clonée s'affiche avec tout son historique (nouveaux identifiants).
  const clonedId = await page.locator("#session-select").inputValue();
  expect(clonedId).not.toBe(campaign.sessionId);
  await expect(page.locator("#session-select option:checked")).toHaveText(`${campaign.title} (import 2)`);
  await expect(dagNodes(page)).toHaveCount(3);
  const tree = await (await api.get(`/sessions/${clonedId}/tree`)).json();
  const leaf = tree.nodes.find((n: { node_id: string }) => !tree.nodes.some((m: { parent_id: string }) => m.parent_id === n.node_id));
  expect([t1, t2]).not.toContain(leaf.node_id);
  await page.getByTestId(`nav-node-${leaf.node_id}`).click();
  const feed = page.locator('[data-testid^="feed-node-"]');
  await expect(feed).toHaveCount(3);
  await expect(feed.nth(1)).toContainText("J'entre dans la boutique.");
  await expect(feed.nth(2)).toContainText("Je demande la clé rouillée.");
  await expect(feed.nth(2)).toContainText("Vous revoilà");
  // Sprites et décor du clone servis depuis son propre dossier d'assets.
  await expect(page.getByTestId("stage-background")).toHaveAttribute("src", new RegExp(`${clonedId}/decors/`));
});
