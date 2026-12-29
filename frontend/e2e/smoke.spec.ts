import { expect, test } from "./fixtures";

const NAVBAR_LINKS = ["Files", "Replay", "Mitre", "Scenario", "Live"];

test("the app loads and reaches the backend", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  // Set before goto: the Replay page asks for the file list as soon as it loads
  const fileList = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/pcaps" && response.request().method() === "GET",
  );

  await page.goto("/");

  await expect(page).toHaveURL(/\/replay$/);
  await expect(page.getByText("PacketFeeder", { exact: true })).toBeVisible();
  for (const name of NAVBAR_LINKS) {
    await expect(page.getByRole("link", { name, exact: true })).toBeVisible();
  }
  expect((await fileList).status()).toBe(200);
  expect(pageErrors).toEqual([]);
});
