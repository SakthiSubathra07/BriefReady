// Build-time only. Never embed private server settings in a Vite bundle.
export function validateBuildTarget(
  value: string | undefined,
  vercel: boolean,
  preview: boolean,
) {
  if (!vercel && (!value || value === "/api")) return;
  const error = new Error(
    "Set VITE_API_URL to the HTTPS API origin followed by /api before building.",
  );
  let url: URL;
  try {
    url = new URL(value ?? "");
  } catch {
    throw error;
  }
  const local = ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname);
  const canonical =
    value === url.origin + "/api" || value === url.origin + "/api/";
  const testOnly = !vercel && preview && local && url.protocol === "http:";
  const hosted =
    url.protocol === "https:" &&
    !local &&
    !url.hostname.endsWith(".localhost") &&
    url.hostname.includes(".") &&
    !/^\d+\.\d+\.\d+\.\d+$/.test(url.hostname);
  if (!canonical || (!hosted && !testOnly)) throw error;
}
