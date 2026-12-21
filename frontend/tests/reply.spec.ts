import { test, expect } from "@playwright/test";
test("reply approval, draft comparison, source switch and second round", async ({
  page,
}) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.addInitScript(() =>
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (text: string) => {
          document.documentElement.dataset.copied = text;
        },
      },
    }),
  );
  await page.goto("/");
  await button("Load sample").click();
  await button("Analyze request").click();
  await button("Generate brief").click();
  await button("Copy numbered questions").click();
  const copied = await page.locator("html").getAttribute("data-copied");
  expect(copied).toContain("[Q01] Should customers pay online?");
  expect(copied).toContain("[Q02] What is your exact budget?");
  expect(copied).toContain("[Q03] What is your deadline?");
  const scope = page.getByLabel("Confirmed scope", { exact: true });
  await scope.fill("My manual scope");
  const input = page.locator("#replyText");
  await input.fill(
    "Q01: Yes, online payments are required.\nQ02: My budget is ₹25,000.\nQ03: January 20, 2027.\nQ99: Unrelated",
  );
  await button("Match reply").click();
  await expect(button("Approve")).toHaveCount(3);
  await expect(page.getByText("Unmatched answers")).toBeVisible();
  await expect(scope).toHaveValue("My manual scope");
  await expect(page.getByLabel("Budget", { exact: true })).toHaveValue(
    "To be confirmed",
  );
  await button("Approve").nth(0).click();
  await button("Approve").nth(1).click();
  await expect(page.locator(".reply mark")).toHaveText("My budget is ₹25,000.");
  await button("Reject").nth(2).click();
  await button("Apply decisions (2 approved)").click();
  await expect(page.getByText("Current draft", { exact: true })).toBeVisible();
  await expect(page.locator("pre").first()).toContainText("My manual scope");
  await expect(page.locator("pre").last()).toContainText("₹25,000");
  await button("Keep my draft").click();
  await expect(scope).toHaveValue("My manual scope");
  await button("Back to review").click();
  await button("Budget").click();
  await expect(page.locator(".original mark")).toHaveText(
    "My budget is ₹25,000.",
  );
  await page.getByLabel("Source", { exact: true }).selectOption("S1");
  await expect(page.locator(".original")).toContainText("e-commerce website");
  await button("Open draft").click();
  await input.fill("Q03: January 20, 2027.");
  await button("Match reply").click();
  await button("Approve").click();
  await button("Apply decisions (1 approved)").click();
  await button("Replace draft").click();
  await expect(page.getByLabel("Timeline", { exact: true })).toHaveValue(
    /January 20/,
  );
  await page.getByText("Approved changes (3) · Revision 2").click();
  await expect(page.locator("details")).toContainText("₹25,000");
});
