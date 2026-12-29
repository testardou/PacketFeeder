import { defineConfig, devices } from "@playwright/test";

// Dedicated ports: the tests never reach the developer's servers on 5000 and 3000
const BACKEND_PORT = 5100;
const FRONTEND_PORT = 3100;
const BACKEND_URL = `http://localhost:${BACKEND_PORT}`;
const FRONTEND_URL = `http://localhost:${FRONTEND_PORT}`;

export default defineConfig({
  // End-to-end tests only: the unit tests in src/ belong to Vitest
  testDir: "e2e",
  // Chromium only: enough to catch a break between the frontend and the backend
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  use: {
    // page.goto("/") opens the frontend under test
    baseURL: FRONTEND_URL,
    // Kept in test-results/ when a test fails, to see what happened
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  // Started before the tests and stopped after them. reuseExistingServer: false, so the run
  // stops if something already answers on one of these ports, instead of testing against it
  webServer: [
    {
      name: "backend",
      // --no-new-privs: the kernel ignores the capabilities of .venv/bin/python, so the
      // backend can't send packets (tests/e2e_backend.py checks it before starting)
      command: `setpriv --no-new-privs uv run python -m tests.e2e_backend ${BACKEND_PORT}`,
      // From the repo root: python -m imports tests and backend from there
      cwd: "..",
      url: `${BACKEND_URL}/openapi.json`,
      reuseExistingServer: false,
      env: { CORS_ORIGINS: FRONTEND_URL },
    },
    {
      name: "frontend",
      // --strictPort: fail if the port is taken, instead of moving to the next free one
      command: `npm run dev -- --port ${FRONTEND_PORT} --strictPort`,
      url: FRONTEND_URL,
      reuseExistingServer: false,
      env: { VITE_API_URL: BACKEND_URL },
    },
  ],
});
