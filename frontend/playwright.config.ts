import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  // End-to-end tests only: the unit tests in src/ belong to Vitest
  testDir: "e2e",
  // Chromium only: enough to catch a break between the frontend and the backend
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
