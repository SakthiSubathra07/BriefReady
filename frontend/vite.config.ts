import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { validateBuildTarget } from "./deployment";

export default defineConfig(({ command, mode }) => {
  if (command === "build") {
    const env = loadEnv(mode, process.cwd(), "VITE_");
    validateBuildTarget(
      env.VITE_API_URL,
      mode === "vercel" || process.env.VERCEL === "1",
      process.env.BRIEFREADY_PREVIEW === "1",
    );
  }
  return {
    plugins: [react(), tailwindcss()],
    server: {
      strictPort: true,
      proxy: {
        "/api": process.env.BRIEFREADY_TEST_API || "http://127.0.0.1:8000",
      },
    },
    preview: { proxy: {} },
  };
});
