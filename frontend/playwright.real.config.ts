import { defineConfig, devices } from "@playwright/test";

/**
 * Captures X-Ray sur moteurs réels (M8, `tests/e2e/real_cognition_run.py`) : seul le frontend Vite est démarré
 * (:5175), branché sur le backend réel déjà lancé par le script (`REAL_BACKEND_URL`).
 */
const backend = process.env.REAL_BACKEND_URL ?? "http://127.0.0.1:8030";

export default defineConfig({
  testDir: "e2e/real",
  timeout: 120_000,
  expect: { timeout: 20_000 },
  workers: 1,
  reporter: [["list"]],
  outputDir: "test-results/real",
  use: {
    baseURL: "http://127.0.0.1:5175",
    viewport: { width: 1600, height: 1000 },
    locale: "fr-FR",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1600, height: 1000 } } }],
  webServer: [
    {
      command: "npx vite --port 5175 --strictPort --host 127.0.0.1",
      url: "http://127.0.0.1:5175",
      timeout: 60_000,
      reuseExistingServer: false,
      env: { VITE_API_TARGET: backend },
    },
  ],
});
