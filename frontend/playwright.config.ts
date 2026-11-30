import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { defineConfig, devices } from "@playwright/test";

/**
 * Tests fonctionnels navigateur (Chromium headless) — v1.0.0-MVP.
 *
 * Trois serveurs démarrés automatiquement :
 * - moteurs simulés (faux llama-server :8091, faux ComfyUI :8092) — `e2e/servers/mock_engines.py` ;
 * - backend FastAPI réel :8010, données isolées et remises à zéro (`data/playwright/`) — `e2e/servers/backend.py` ;
 * - frontend Vite :5174, proxy `/api` vers :8010.
 */
const repo = fileURLToPath(new URL("..", import.meta.url));
const venvPython = `${repo}.venv/Scripts/python.exe`;
const python = process.env.PLAYWRIGHT_PYTHON ?? (existsSync(venvPython) ? `"${venvPython}"` : "python");

export const BACKEND_URL = "http://127.0.0.1:8010";
export const AUDIT_DIR = `${repo}roadmap/v1.0.0-MVP_ui_audit`;

export default defineConfig({
  testDir: "e2e",
  testIgnore: ["real/**"], // captures sur moteurs réels : playwright.real.config.ts (M8)
  timeout: 120_000,
  expect: { timeout: 20_000 },
  fullyParallel: false,
  workers: 1, // un seul backend partagé (bascules de modules globales)
  reporter: [["list"], ["html", { open: "never" }]],
  outputDir: "test-results",
  use: {
    baseURL: "http://127.0.0.1:5174",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "off",
    viewport: { width: 1600, height: 1000 },
    acceptDownloads: true,
    locale: "fr-FR",
    launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] },
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1600, height: 1000 } } }],
  webServer: [
    {
      command: `${python} e2e/servers/mock_engines.py`,
      url: "http://127.0.0.1:8091/health",
      timeout: 60_000,
      reuseExistingServer: process.env.PLAYWRIGHT_REUSE_SERVERS === "1",
      stdout: "ignore",
      stderr: "pipe",
    },
    {
      command: `${python} e2e/servers/backend.py`,
      url: `${BACKEND_URL}/health`,
      timeout: 180_000,
      reuseExistingServer: process.env.PLAYWRIGHT_REUSE_SERVERS === "1",
      stdout: "ignore",
      stderr: "pipe",
    },
    {
      command: "npx vite --port 5174 --strictPort --host 127.0.0.1",
      url: "http://127.0.0.1:5174",
      timeout: 60_000,
      reuseExistingServer: process.env.PLAYWRIGHT_REUSE_SERVERS === "1",
      env: { VITE_API_TARGET: BACKEND_URL },
    },
  ],
});
