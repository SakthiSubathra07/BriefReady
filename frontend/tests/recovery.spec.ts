import { test, expect } from "@playwright/test";

test("extraction outage preserves source and supports manual review and draft", async ({
  page,
}) => {
  let count = 0;
  await page.route("**/api/analyze", (route) => {
    count++;
    return route.fulfill({
      status: 503,
      json: {
        code: "network",
        message: "Model unavailable.",
        retryable: true,
        details: null,
      },
    });
  });
  await page.goto("/");
  await page.getByLabel("Client request").fill("Need a logo");
  await page.getByText("Analyze request").click();
  await page.getByText("Continue manually").click();
  await expect(page.locator(".original")).toHaveText("Need a logo");
  await page.getByText("Add requirement").click();
  await page.getByLabel("Title", { exact: true }).fill("Logo");
  await page.getByLabel("Freelancer note").fill("Check dimensions");
  await page.getByText("Save note").click();
  await page.getByLabel(/Organize note/).selectOption("Scope");
  await page.getByText("Generate brief").click();
  await expect(page.getByLabel(/Freelancer notes and assumptions/)).toHaveValue(
    /Check dimensions/,
  );
  await expect(page.getByLabel("Confirmed scope", { exact: true })).toHaveValue(
    "To be confirmed",
  );
  await page.getByText("Back to review").click();
  await expect(page.getByLabel(/Organize note/)).toHaveValue("Scope");
  expect(count).toBe(1);
});

test("keeps input while reconnecting to the API", async ({ page }) => {
  let calls = 0;
  await page.route("**/api/health", (route) => {
    calls++;
    if (calls === 1)
      return route.fulfill({
        status: 503,
        json: {
          code: "network",
          message: "API offline",
          retryable: true,
          details: null,
        },
      });
    return route.continue();
  });
  await page.goto("/");
  await expect(page.getByText("API offline")).toBeVisible();
  const input = page.getByLabel("Client request");
  await input.fill("Preserve this request");
  await expect(page.getByText("Analyze request")).toBeEnabled();
  await expect(input).toHaveValue("Preserve this request");
  expect(calls).toBe(2);
});
