import { expect, test } from "@playwright/test";

const BACKEND_URL = "http://127.0.0.1:8010";

test.describe("v2.0.0-civilizational-seed — Parcours E2E complet (UI-02 / LAZY-01 / Forge / P53)", () => {
  test("Genèse 1 phrase + seed, Registre dormant -> Matérialisation P53, Forge située & Contrats UI-02", async ({
    page,
    request,
  }) => {
    // 1. Crée une session neuve côté backend et ouvre l'interface VN plein écran
    const sResp = await request.post(`${BACKEND_URL}/sessions`, {
      data: { title: "Campagne E2E v2.0.0" },
    });
    expect(sResp.ok()).toBeTruthy();
    const { session } = await sResp.json();

    await page.goto("/");
    await expect(page.getByTestId("vn-viewport")).toBeVisible();

    // Sélectionne la session nouvellement créée
    const titleScreen = page.getByTestId("vn-title");
    if (await titleScreen.isVisible()) {
      await titleScreen.getByText("Campagne E2E v2.0.0").click();
    }

    // 2. Ouvre la modale Genèse (UI-02.1) depuis le dock VN et génère la civilisation
    await page.getByRole("button", { name: /Genèse/i }).click();
    await expect(page.getByTestId("civilization-genesis-modal")).toBeVisible();
    await page.getByTestId("genesis-phrase-input").fill("L'Empire du Sceau contre le Conclave des Cendres");
    await page.getByTestId("genesis-seed-input").fill("202604");
    await page.getByTestId("genesis-submit").click();

    await expect(page.getByTestId("genesis-preview")).toBeVisible();
    await page.getByTestId("genesis-enter-game").click();
    await expect(page.getByTestId("civilization-genesis-modal")).toBeHidden();

    // 3. Ouvre le Registre Civilisationnel (UI-02.2), filtre les dormants, matérialise un PNJ (LAZY-01.3) et clique Forge
    await page.getByRole("button", { name: /Registre/i }).click();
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

    // 4. Vérifie les contrats API UI-02 Low-Input (4 choix zéro jargon), Refine 1-clic et SFX silence par défaut
    const chResp = await request.post(`${BACKEND_URL}/sessions/${session.id}/ui/low-input-choices`, {
      data: { scene_context: "Quais du Sceau", seed: 202604 },
    });
    expect(chResp.ok()).toBeTruthy();
    const chBody = await chResp.json();
    expect(chBody.items).toHaveLength(4);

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
