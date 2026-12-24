import { test as base } from "@playwright/test";
export { expect, type Page } from "@playwright/test";
// Existing workflow tests exercise a returning user.
export const test = base.extend({
  page: async ({ page }, use) => {
    await page.addInitScript(() =>
      sessionStorage.setItem("briefready.workspace", "Test workspace"),
    );
    await use(page);
  },
});
