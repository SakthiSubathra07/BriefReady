import { it, expect, vi, afterEach } from "vitest";
import { validateBuildTarget } from "../../deployment";
import { health, ApiError } from "../services/api";

afterEach(() => vi.unstubAllGlobals());
it.each([
  undefined,
  "/api",
  "http://api.example.org/api",
  "https://localhost/api",
  "https://127.0.0.1/api",
  "https://api.example.org/",
  "https://api.example.org/api?token=hidden",
  "https://user@example.org/api",
])("rejects unsafe public API configuration %s", (value) => {
  expect(() => validateBuildTarget(value, true, true)).toThrow("VITE_API_URL");
});
it("allows the production HTTPS base and isolated local preview", () => {
  validateBuildTarget("https://api.example.org/api", true, false);
  validateBuildTarget("http://127.0.0.1:8000/api", false, true);
  expect(() =>
    validateBuildTarget("http://127.0.0.1:8000/api", false, false),
  ).toThrow();
});
it("handles a starting service returning HTML", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response("<html>Starting</html>")),
  );
  await expect(health()).rejects.toMatchObject({
    code: "invalid_response",
    retryable: true,
  });
});
it("distinguishes a permanent response mismatch from a timeout", async () => {
  const f = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ status: "ok" }))
    .mockRejectedValueOnce(new DOMException("private", "TimeoutError"));
  vi.stubGlobal("fetch", f);
  await expect(health()).rejects.toMatchObject({ retryable: false });
  const error = await health().catch((e) => e);
  expect(error).toBeInstanceOf(ApiError);
  expect(error.code).toBe("timeout");
  expect(error.message).not.toContain("private");
});

it("uses the configured request limit and rejects invalid limits", async () => {
  const request = vi.fn();
  vi.stubGlobal("fetch", request);
  for (const value of ["1250", "-1", "Infinity", "1.5"]) {
    request.mockResolvedValueOnce(
      Response.json(
        { mode: "demo", status: "ok" },
        { headers: { "X-Max-Request-Length": value } },
      ),
    );
    if (value === "1250") expect((await health()).limit).toBe(1250);
    else
      await expect(health()).rejects.toMatchObject({
        code: "invalid_response",
      });
  }
});
it("recognizes a timeout while reading the response body", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      json: async () => {
        throw new DOMException("late", "TimeoutError");
      },
    }),
  );
  await expect(health()).rejects.toMatchObject({
    code: "timeout",
    retryable: true,
  });
});
