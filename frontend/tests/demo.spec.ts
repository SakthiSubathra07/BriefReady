import { test, expect } from "@playwright/test";
for (const width of [390, 1280])
  test("sample at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    await page.goto("/");
    await page.getByText("Load sample").click();
    await page.getByText("Analyze request").click();
    await expect(page.locator("article")).toHaveCount(7);
    await expect(page.locator(".confirmed")).toHaveCount(5);
    await expect(page.locator(".unclear")).toHaveCount(2);
    await expect(page.getByText("“ASAP”")).toBeVisible();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  });
