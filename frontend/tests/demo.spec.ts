import { test, expect } from "@playwright/test";
for (const width of [390, 1280])
  test("sample at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    await page.goto("/");
    await page.getByText("Load sample").click();
    await page.getByText("Analyze request").click();
    await expect(page.locator("article:has(blockquote)")).toHaveCount(7);
    await expect(page.locator(".confirmed")).toHaveCount(5);
    await expect(page.locator(".unclear")).toHaveCount(2);
    await expect(page.getByText("“ASAP”")).toBeVisible();
    await page.getByRole("button", { name: "Deadline", exact: true }).click();
    await expect(page.locator("mark")).toHaveText("ASAP");
    await page.getByText("Within a week", { exact: true }).click();
    await expect(
      page.getByText("Within a week", { exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator(".missing").first()).toBeVisible();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  });
