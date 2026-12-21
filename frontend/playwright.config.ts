import { defineConfig } from "@playwright/test";
const preview = process.env.BRIEFREADY_PREVIEW === "1";
export default defineConfig({
  workers: 2,
  testDir: "tests",
  use: { channel: "chrome", baseURL: "http://localhost:5173" },
  webServer: [
    {
      command:
        (process.platform === "win32"
          ? ".venv\\Scripts\\python.exe"
          : ".venv/bin/python") +
        " -m uvicorn app.main:app" +
        (preview ? " --reload --reload-dir app" : ""),
      cwd: "../backend",
      env: { LLM_MODE: "demo", FRONTEND_ORIGIN: "http://localhost:5173" },
      url: "http://127.0.0.1:8000/api/health",
    },
    {
      command: preview
        ? "npm run preview -- --port 5173 --strictPort"
        : "npm run dev",
      url: "http://localhost:5173",
    },
  ],
});
