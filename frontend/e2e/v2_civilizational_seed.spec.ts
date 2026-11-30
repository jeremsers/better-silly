import { expect, openSession, test } from "./fixtures/app";

const BACKEND_URL = "http://127.0.0.1:8010";

test.use({ classicLayout: false });

test.describe("v2.0.0-civilizational-seed — Parcours E2E complet (UI-02 / LAZY-01 / Forge / X-Ray / P53)", () => {
  test("Genèse 1 phrase + seed, Registre dormant -> Matérialisation P53, Forge située, X-Ray & Contrats UI-02", async ({
    page,
    request,
  }) => {
    const title = `Campagne E2E v2.0.0 ${Date.now().toString(36)}`;
    // 1. Crée une session neuve côté backend et ouvre l'interface VN plein écran
    const sResp = await request.post(`${BACKEND_URL}/sessions`, {
      data: { title },
    });
    expect(sResp.ok()).toBeTruthy();
    const { session } = await sResp.json();

    await openSession(page, title);
    await expect(page.getByTestId("vn-viewport")).toBeVisible();

    // 2. Ouvre la modale Genèse (UI-02.1) depuis le dock VN et génère la civilisation
    await page.getByTestId("dock-genesis").click();
    await expect(page.getByTestId("civilization-genesis-modal")).toBeVisible();
    await page.getByTestId("genesis-phrase-input").fill("L'Empire du Sceau contre le Conclave des Cendres");
    await page.getByTestId("genesis-seed-input").fill("202604");
    await page.getByTestId("genesis-submit").click();

    await expect(page.getByTestId("genesis-preview")).toBeVisible();
    const beforeNode = await page.getByTestId("vn-viewport").getAttribute("data-active-node");
    await page.getByTestId("genesis-enter-game").click();
    await expect(page.getByTestId("civilization-genesis-modal")).toBeHidden();
    // Le nœud de genèse est automatiquement sélectionné (immuabilité P53 : nœud différent de la racine)
    await expect(page.getByTestId("vn-viewport")).not.toHaveAttribute("data-active-node", beforeNode ?? "");

    // 3. Ouvre le Registre Civilisationnel (UI-02.2), filtre les dormants, matérialise un PNJ (LAZY-01.3) et clique Forge
    await page.getByTestId("dock-registry").click();
    await expect(page.getByTestId("civilization-registry-modal")).toBeVisible();
    await page.getByTestId("registry-status-filter").selectOption("dormant");

    const firstMaterializeBtn = page.locator('[data-testid^="materialize-"]').first();
    await expect(firstMaterializeBtn).toBeVisible();
    await firstMaterializeBtn.click();
    await expect(page.getByTestId("registry-notice")).toContainText("matérialisé");

    const firstForgeBtn = page.locator('[data-testid^="forge-alias-"]').first();
    await expect(firstForgeBtn).toBeVisible();
    await firstForgeBtn.click();
    await expect(page.getByTestId("situated-forge-result")).toBeVisible();
    await page.keyboard.press("Escape");

    // 4. Ouvre l'inspecteur X-Ray depuis le dock VN, sélectionne l'onglet Mémoire et vérifie le panneau mémoire/géométrie
    await page.getByTestId("dock-xray").click();
    await expect(page.getByTestId("vn-xray-drawer")).toHaveAttribute("data-open", "true");
    await page.getByTestId("vn-xray-drawer").getByRole("tab", { name: "Mémoire" }).click();
    await expect(page.getByTestId("epistemic-memory")).toBeVisible();
    await page.keyboard.press("Escape");

    // 5. Vérifie les contrats API UI-02 Low-Input (4 choix zéro jargon), Refine 1-clic et SFX silence par défaut
    const chResp = await request.post(`${BACKEND_URL}/sessions/${session.id}/ui/low-input-choices`, {
      data: { scene_context: "Quais du Sceau", seed: 202604 },
    });
    expect(chResp.ok()).toBeTruthy();
    const chBody = await chResp.json();
    expect(chBody.items).toHaveLength(4);

    const refResp = await request.post(`${BACKEND_URL}/sessions/${session.id}/ui/refine`, {
      data: { text: "verifier les caisses", scene_cue: "Quais du Sceau" },
    });
    expect(refResp.ok()).toBeTruthy();
    expect((await refResp.json()).changed).toBe(true);

    const sfxAbs = await request.post(`${BACKEND_URL}/sessions/${session.id}/ui/sfx-dispatch`, {
      data: { cue: "frisson_du_destin" },
    });
    expect((await sfxAbs.json()).played).toBe(false);

    const sfxPhys = await request.post(`${BACKEND_URL}/sessions/${session.id}/ui/sfx-dispatch`, {
      data: { cue: "porte_bois" },
    });
    expect((await sfxPhys.json()).played).toBe(true);
  });
});
