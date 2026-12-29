import type { Page } from "@playwright/test";

import { expect, test } from "./fixtures";

/**
 * Send a request from the page, like the app's fetch calls; return "answered" or the error.
 * The path is relative to the frontend: the guard looks at the path whatever the server, and a
 * request it lets through reaches Vite, never the backend.
 */
async function sendFromPage(page: Page, method: string, path: string): Promise<string> {
  return page.evaluate(
    async ({ method, path }) => {
      try {
        await fetch(path, { method });
        return "answered";
      } catch (error) {
        return String(error);
      }
    },
    { method, path },
  );
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test.describe("send guard", () => {
  for (const path of ["/api/runs", "/api/replay-realtime/"]) {
    test(`aborts a POST to ${path}`, async ({ page, blockedSends }) => {
      expect(await sendFromPage(page, "POST", path)).toBe("TypeError: Failed to fetch");
      expect(blockedSends).toEqual([`POST ${path}`]);
      blockedSends.length = 0; // Expected: don't fail the test for it
    });
  }

  test("lets a GET through", async ({ page, blockedSends }) => {
    expect(await sendFromPage(page, "GET", "/api/runs")).toBe("answered");
    expect(blockedSends).toEqual([]);
  });

  test("fails the test when the page catches the error", async ({ page }) => {
    // Expected to fail: the page swallows the failed fetch, like TanStack Query, and the
    // fixture fails the test at the end anyway
    test.fail();
    await sendFromPage(page, "POST", "/api/runs");
  });
});
