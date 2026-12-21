import { test, expect, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
let cases: Record<string, { text: string; json: unknown; status: number }>;
test.beforeAll(() => {
  const cwd = resolve("../backend");
  const python = resolve(
    cwd,
    process.platform === "win32"
      ? ".venv/Scripts/python.exe"
      : ".venv/bin/python",
  );
  cases = JSON.parse(
    execFileSync(python, ["-m", "tests.browser_cases"], {
      cwd,
      encoding: "utf8",
    }),
  );
});
async function run(page: Page, name: string) {
  const { text, ...response } = cases[name];
  await page.route("**/api/analyze", (route) => route.fulfill(response));
  await page.goto("/");
  await page.getByText("Offline demo").waitFor();
  await page.getByLabel("Client request").fill(text);
  await page.getByText("Analyze request").press("Enter");
}
async function fits(page: Page) {
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(page.viewportSize()!.width);
}
test("vague wording, choices and keyboard edit", async ({ page }) => {
  await run(page, "vague");
  await page.getByText("unclear (3)").press("Enter");
  await expect(page.locator("article fieldset button")).toHaveCount(9);
  await page.getByText("confirmed (1)").press("Enter");
  await page.getByText("Edit", { exact: true }).press("Enter");
  await page.getByLabel("Freelancer note").fill("Private idea");
  await page.getByText("Save note").press("Enter");
  await expect(page.getByText("confirmed (0)")).toBeVisible();
  await page.getByText("Generate brief").press("Enter");
  await expect(page.getByLabel("Confirmed scope", { exact: true })).toHaveValue(
    "To be confirmed",
  );
  await expect(page.getByLabel(/Freelancer notes and assumptions/)).toHaveValue(
    /Private idea/,
  );
});
test("count contradiction highlights both excerpts", async ({ page }) => {
  await run(page, "conflict");
  await page.getByText("conflicts (1)").click();
  await expect(page.getByText("Contradiction", { exact: true })).toBeVisible();
  await expect(page.locator("mark")).toHaveText([
    "three-page",
    "Home, About, Products, Gallery and Contact",
  ]);
  await expect(page.locator("article .unclear")).toBeVisible();
});
for (const name of ["fabricated", "injection"])
  test(name + " stays out of accepted scope", async ({ page }) => {
    await run(page, name);
    await page.getByText("unclear (1)").click();
    if (name === "fabricated")
      await expect(page.getByText(/Unverified/)).toBeVisible();
    await page.getByText("Accept", { exact: true }).click();
    await expect(page.getByText("accepted", { exact: true })).toBeVisible();
    await page.getByText("Generate brief").click();
    await expect(
      page.getByLabel("Confirmed scope", { exact: true }),
    ).toHaveValue("To be confirmed");
  });
test("rate limit retains original and permits retry", async ({ page }) => {
  await run(page, "limit");
  await expect(page.getByRole("alert")).toContainText("Try again");
  await expect(page.getByLabel("Client request")).toHaveValue(cases.limit.text);
  await expect(page.getByText("Analyze request")).toBeEnabled();
});
test("Hinglish source and keyboard selection", async ({ page }) => {
  await run(page, "hinglish");
  await page
    .getByRole("button", { name: "menu page", exact: true })
    .press("Enter");
  await expect(page.locator("mark")).toHaveText("menu page");
  await expect(page.locator(".original")).toHaveText(cases.hinglish.text);
});
test("mobile two of five, budget revision, reset cancellation", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.route("**/api/analyze", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    data.project.questions = data.project.questions.slice(0, 5);
    await route.fulfill({ response, json: data });
  });
  await page.goto("/");
  await page.getByText("Load sample").click();
  await page.getByText("Analyze request").click();
  await page.getByText("Generate brief").click();
  const input = page.locator("#replyText");
  await expect(input).toBeVisible();
  await fits(page);
  for (const [i, text] of [
    "Q01: Yes, pay online.\nQ02: ₹25,000",
    "Q02: ₹30,000",
  ].entries()) {
    await input.fill(text);
    await page.getByText("Match reply").click();
    const approve = page.getByRole("button", { name: "Approve", exact: true });
    await expect(approve).toHaveCount(2 - i);
    await fits(page);
    for (const btn of await approve.all()) await btn.click();
    await page.getByRole("button", { name: /Apply decisions/ }).click();
    await expect(page.getByLabel("Budget", { exact: true })).toHaveValue(
      i ? /30,000/ : /25,000/,
    );
    await expect(page.getByLabel(/Q\d+ · .* priority/)).toHaveCount(3);
  }
  await page.getByText(/Approved changes/).click();
  await fits(page);
  page.once("dialog", (d) => d.dismiss());
  await page.getByText("Reset project").click();
  await expect(input).toBeVisible();
});

test("mobile progress, single submission, reply limit and timeout recovery", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 });
  let release!: () => void;
  const wait = new Promise<void>((done) => {
    release = done;
  });
  let calls = 0;
  await page.route("**/api/analyze", async (route) => {
    calls++;
    await wait;
    await route.continue();
  });
  await page.goto("/");
  await page.getByText("Load sample").click();
  const button = page.getByText("Analyze request");
  await button.press("Enter");
  await expect(page.getByRole("status")).toContainText("Extracting");
  await fits(page);
  await expect(page.getByRole("button", { name: /Extracting/ })).toBeDisabled();
  release();
  await page.getByText("Generate brief").click();
  expect(calls).toBe(1);
  const input = page.locator("#replyText");
  await input.fill("a".repeat(5001));
  await expect(page.getByText("Match reply")).toBeDisabled();
  await page.route("**/api/process-reply", (route) =>
    route.fulfill({
      status: 504,
      json: {
        code: "timeout",
        message: "Try again.",
        retryable: true,
        details: null,
      },
    }),
  );
  await input.fill("Q02: ₹12,000");
  await page.getByText("Match reply").click();
  await expect(page.getByRole("alert")).toContainText("Try again.");
  await expect(input).toHaveValue("Q02: ₹12,000");
  await expect(page.getByText("Match reply")).toBeEnabled();
});
