import { describe, expect, it } from "vitest";

import { checkNoNetworkAttempt, clearNetworkAttempts } from "./networkGuard";

// Port 9 (discard): if the guard ever breaks, these calls still reach no real service
const URL = "http://127.0.0.1:9/";

describe("network guard", () => {
  it("refuses fetch", () => {
    expect(() => fetch(URL)).toThrow(/called fetch/);
    clearNetworkAttempts(); // Expected refusal: don't fail the test for it
  });

  it("refuses window.fetch too", () => {
    expect(() => window.fetch(URL)).toThrow(/called fetch/);
    clearNetworkAttempts();
  });

  it("refuses XMLHttpRequest", () => {
    expect(() => new XMLHttpRequest()).toThrow(/called XMLHttpRequest/);
    clearNetworkAttempts();
  });

  it("refuses WebSocket", () => {
    expect(() => new WebSocket("ws://127.0.0.1:9/")).toThrow(/called WebSocket/);
    clearNetworkAttempts();
  });

  it("keeps a caught call, so the test still fails", () => {
    try {
      void fetch(URL);
    } catch {
      // What TanStack Query does with a failed request: keep the error, don't throw
    }
    expect(() => checkNoNetworkAttempt()).toThrow(/called fetch/);
    clearNetworkAttempts();
  });
});
