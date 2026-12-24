import { defineConfig } from "@playwright/test";
const preview = process.env.BRIEFREADY_PREVIEW === "1";
export default defineConfig({
  workers: 2,
  expect: { timeout: 15000 },
  testDir: "tests",
  use: { channel: "chrome", baseURL: "http://localhost:5187" },
  webServer: [
    {
      timeout: 180000,
      command:
        (process.platform === "win32"
          ? ".venv\\Scripts\\python.exe"
          : ".venv/bin/python") + " -m uvicorn app.main:app --port 8017",
      cwd: "../backend",
      env: {
        APP_ENV: "development",
        BRIEFREADY_LOCAL: ".local/e2e",
        DATABASE_URL: "",
        SMTP_HOST: "",
        LLM_MODE: "demo",
        FRONTEND_ORIGIN: "http://localhost:5187",
      },
      url: "http://127.0.0.1:8017/api/health",
    },
    {
      timeout: 180000,
      command: preview
        ? "npm run preview -- --port 5187 --strictPort"
        : "npm run dev -- --port 5187",
      env: { BRIEFREADY_TEST_API: "http://127.0.0.1:8017" },
      url: "http://localhost:5187",
    },
  ],
});
