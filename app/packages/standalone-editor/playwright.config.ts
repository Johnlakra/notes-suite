import { defineConfig } from "@playwright/test";

// Uses the installed Google Chrome, so no browser download is needed.
export default defineConfig({
  testDir: "tests",
  timeout: 15_000,
  expect: { timeout: 3_000 },
  globalTimeout: 60_000,
  fullyParallel: true,
  workers: 4,
  use: { channel: "chrome", viewport: { width: 1100, height: 760 } },
  webServer: {
    command: "node tests/server.mjs",
    port: 4178,
    reuseExistingServer: true
  }
});
