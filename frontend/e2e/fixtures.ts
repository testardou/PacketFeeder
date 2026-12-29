import { test as base } from "@playwright/test";

export { expect } from "@playwright/test";

// Routes that make the backend send packets (backend/runs/, backend/routes/replay_*.py)
const SENDING_PATHS = /^\/api\/(runs|replay-)/;

type GuardFixtures = {
  /** Sends the test attempted: each one was aborted in the browser, before the backend. */
  blockedSends: string[];
};

export const test = base.extend<GuardFixtures>({
  blockedSends: [
    async ({ context }, use) => {
      const blocked: string[] = [];
      // Every request from the test's pages goes through here. Not the `request` fixture
      // (calls made by the test itself, outside the page): end-to-end tests go through the page,
      // and the backend can't send anyway (tests/e2e_backend.py)
      await context.route(
        (url) => SENDING_PATHS.test(url.pathname),
        async (route) => {
          const request = route.request();
          if (request.method() !== "POST") {
            await route.fallback();
            return;
          }
          blocked.push(`POST ${new URL(request.url()).pathname}`);
          await route.abort("blockedbyclient");
        },
      );
      await use(blocked);
      if (blocked.length > 0) {
        throw new Error(
          `Blocked by e2e/fixtures.ts: the test sent ${blocked.join(", ")}. ` +
            "End-to-end tests never start a replay.",
        );
      }
    },
    // Applies to every test, even those that don't ask for blockedSends
    { auto: true },
  ],
});
