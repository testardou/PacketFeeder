import { vi } from "vitest";

// Attempts during the running test, kept to fail it even when the code under test catches the
// error (TanStack Query, for one, stores a failed request in its state instead of throwing)
export const networkAttempts: string[] = [];

function refuse(api: string): never {
  const message =
    `Blocked by src/test/networkGuard.ts: the test called ${api}. ` +
    "Unit tests never use the network: mock the call instead.";
  networkAttempts.push(message);
  throw new Error(message);
}

/** Replace the browser's network APIs with versions that refuse every call. */
export function blockNetwork(): void {
  vi.stubGlobal("fetch", () => refuse("fetch"));
  vi.stubGlobal(
    "XMLHttpRequest",
    class {
      constructor() {
        refuse("XMLHttpRequest");
      }
    },
  );
  vi.stubGlobal(
    "WebSocket",
    class {
      constructor() {
        refuse("WebSocket");
      }
    },
  );
}

export function clearNetworkAttempts(): void {
  networkAttempts.length = 0;
}

/** Throw if the test tried to use the network, even when the error was caught. */
export function checkNoNetworkAttempt(): void {
  if (networkAttempts.length > 0) {
    throw new Error(networkAttempts.join("\n"));
  }
}
