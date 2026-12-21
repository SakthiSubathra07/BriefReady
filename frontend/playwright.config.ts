import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  use: { channel: "chrome", baseURL: "http://localhost:5173" },
  webServer: [
    {
      command:
        process.platform === "win32"
          ? ".venv\\Scripts\\python.exe -m uvicorn app.main:app"
          : ".venv/bin/python -m uvicorn app.main:app",
      cwd: "../backend",
      env: { LLM_MODE: "demo" },
      url: "http://127.0.0.1:8000/api/health",
    },
    { command: "npm run dev", url: "http://localhost:5173" },
  ],
});
