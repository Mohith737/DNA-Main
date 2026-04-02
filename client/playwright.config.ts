import { defineConfig } from "@playwright/test";

/**
 * Playwright configuration for DNA E2E tests.
 *
 * Assumes:
 * - Backend is running at http://localhost:8000 with ALLOW_IMPERSONATE=true
 * - Frontend dev server is running at http://localhost:5173
 */
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  expect: { timeout: 5_000 },
  fullyParallel: false, // sequential — tests share a logical flow
  retries: 0,
  reporter: "list",
  globalSetup: "./e2e/setup/admin-auth.ts",
  use: {
    baseURL: "http://localhost:5173",
    storageState: "./e2e/.auth/storage-state.json",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { browserName: "chromium" },
    },
  ],
});
