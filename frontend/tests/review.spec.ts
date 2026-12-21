import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
test("review, edit, copy, compare and reset", async ({ page }) => {
  const fixture = process.env.BAKERY_RESPONSE;
  // Capture copies without touching the desktop clipboard.
  await page.addInitScript(() =>
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (text: string) => {
          document.documentElement.dataset.copied = text;
        },
      },
    }),
  );
  const copied = () => page.locator("html").getAttribute("data-copied");
  if (fixture) {
    const result = JSON.parse(readFileSync(fixture, "utf8"));
    await page.route("**/api/health", (route) =>
      route.fulfill({ json: { status: "ok", mode: "live" } }),
    );
    await page.route("**/api/analyze", (route) =>
      route.fulfill({ json: result }),
    );
    await page.goto("/");
    await page.getByText("Local model").waitFor();
    await page
      .getByLabel("Client request")
      .fill(result.project.sources[0].text);
  } else {
    await page.goto("/");
    await page.getByText("Load sample").click();
  }
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const card = (name: RegExp) =>
    page
      .locator("article")
      .filter({ has: page.getByRole("heading", { name }) });
  await button("Analyze request").click();
  const home = card(/^homepage$/i);
  await home.getByRole("heading").getByRole("button").click();
  await expect(page.locator("mark")).toContainText(/homepage/i);
  await home.getByText("Accept", { exact: true }).click();
  await expect(home.getByText("accepted", { exact: true })).toBeVisible();
  const menu = card(/^(menu|product) page$/i);
  await menu.getByText("Accept", { exact: true }).click();
  await expect(menu.getByText("accepted", { exact: true })).toBeVisible();
  await card(/^contact page$/i)
    .getByText("Reject", { exact: true })
    .click();
  await expect(page.getByText("rejected (1)")).toBeVisible();
  const deadline = card(/^(ASAP|deadline)$/i);
  await deadline.locator("fieldset button").first().click();
  await deadline.getByText("Accept", { exact: true }).click();
  await expect(deadline.getByText("accepted", { exact: true })).toBeVisible();
  await expect(deadline.locator(".unclear")).toBeVisible();
  await button("Generate brief").click();
  const scope = page.getByLabel("Confirmed scope", { exact: true });
  await expect(scope).toHaveValue(/homepage/i);
  await expect(scope).toHaveValue(/(menu|product) page/i);
  await expect(page.getByLabel("Timeline", { exact: true })).toHaveValue(
    "To be confirmed",
  );
  await expect(page.getByRole("checkbox")).toHaveCount(2);
  await page.getByRole("checkbox").first().check();
  await button("Copy checklist").click();
  expect(await copied()).toContain("[x]");
  await scope.fill("My revised scope");
  await button("Copy full brief").click();
  expect(await copied()).toContain("My revised scope");
  expect(await copied()).not.toMatch(/contact page/i);
  await page
    .getByLabel(/Q\d+ · .* priority/)
    .first()
    .fill("Which date works?");
  await button("Copy numbered questions").click();
  expect(await copied()).toMatch(/^1\. \[Q\d+\] Which date works\?/);
  await button("Regenerate brief").click();
  await expect(page.getByText("Current draft", { exact: true })).toBeVisible();
  await button("Keep my draft").click();
  await expect(scope).toHaveValue("My revised scope");
  await button("Regenerate brief").click();
  await button("Replace draft").click();
  await expect(scope).toHaveValue(/homepage/i);
  await button("Back to review").click();
  await page.getByText("rejected (1)").click();
  await button("Undo rejection").click();
  await expect(page.getByText("rejected (0)")).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await button("Reset project").click();
  await expect(page.getByLabel("Client request")).toHaveValue("");
});
