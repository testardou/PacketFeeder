// Runs before each test file (vite.config.ts, test.setupFiles)
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";

import { blockNetwork, checkNoNetworkAttempt, clearNetworkAttempts } from "./networkGuard";

blockNetwork();

beforeEach(() => {
  clearNetworkAttempts();
});

afterEach(({ task }) => {
  // Unmount what the test rendered, so the next test starts from an empty page
  cleanup();
  // A test that already failed (an uncaught refusal) is reported once, with its own error
  if (task.result?.state !== "fail") {
    checkNoNetworkAttempt();
  }
});
