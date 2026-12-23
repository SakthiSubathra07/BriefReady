import { test, expect } from "@playwright/test";

test("root reload restores the app with a clean tab workspace", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/");
  await page.getByLabel("Client request").fill("Mobile project");
  await page.getByText("Continue manually").click();
  await expect(page.getByText("Manual project", { exact: true })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.reload();
  await expect(page.getByLabel("Client request")).toHaveValue("");
  await expect(page.getByText("Load sample")).toBeEnabled();
  console.log(
    "Local reload navigation loadEventEnd (ms)",
    await page.evaluate(() =>
      performance
        .getEntriesByType("navigation")
        .map((e) => (e as PerformanceNavigationTiming).loadEventEnd),
    ),
  );
});
test("interrupted submission keeps the original and does not replay it", async ({
  page,
}) => {
  let count = 0;
  await page.route("**/api/analyze", (route) => {
    count++;
    return route.abort("failed");
  });
  await page.goto("/");
  const input = page.getByLabel("Client request");
  await input.fill("Please preserve my text");
  await page.getByText("Analyze request").click();
  await expect(page.getByRole("alert")).toContainText(
    "Could not reach the API",
  );
  await expect(input).toHaveValue("Please preserve my text");
  await page.getByText("Continue manually").click();
  expect(count).toBe(1);
});
