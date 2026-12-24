import { test, expect } from "./workspace";

test("keyboard theme choice persists, native privacy dialog restores focus", async ({
  page,
}) => {
  await page.goto("/");
  const theme = page.getByRole("button", { name: "Switch to day mode" });
  await theme.press("Enter");
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Switch to night mode" }),
  ).toBeVisible();
  const privacy = page.getByRole("button", { name: "Data privacy" });
  await privacy.press("Space");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(privacy).toBeFocused();
  await page.getByLabel("Client request").fill("Sensitive sample");
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain(
    "Sensitive sample",
  );
});
test("night and day layouts at seven widths with reduced motion", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByText("Offline demo").waitFor();
  await page.evaluate(() => document.fonts.ready);
  for (const day of [false, true]) {
    if (day)
      await page.getByRole("button", { name: "Switch to day mode" }).click();
    await expect(page.locator("body")).toHaveCSS(
      "background-color",
      day ? "rgb(247, 240, 220)" : "rgb(5, 9, 11)",
    );
    for (const width of [360, 390, 768, 1024, 1280, 1440, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      await expect(
        page.getByRole("button", { name: /Switch to (day|night) mode/ }),
      ).toHaveCSS("transition-duration", "0s");
      if (width === 390 || width === 1280)
        await page.screenshot({
          path: info.outputPath((day ? "day" : "night") + "-" + width + ".png"),
          fullPage: true,
        });
    }
  }
});
