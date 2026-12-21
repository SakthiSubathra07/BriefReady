import type {
  Health,
  Request,
  Project,
  ReviewAction,
  BriefResult,
  ReplyResult,
  UpdateResult,
  Analysis,
  ErrorResponse,
} from "../types/project";
async function call<T>(path: string, body?: object) {
  let response: Response;
  try {
    response = await fetch(
      (import.meta.env.VITE_API_URL || "/api").replace(/\/+$/, "") + path,
      {
        signal: AbortSignal.timeout(body ? 310000 : 8000),
        ...(body
          ? {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(body),
            }
          : {}),
      },
    );
  } catch {
    throw Error("Could not reach BriefReady. Check the backend and retry.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || !data)
    throw Error(
      (data as ErrorResponse)?.message ||
        "Backend unavailable. Check the server and retry.",
    );
  return { data: data as T, headers: response.headers };
}
export async function health() {
  const { data, headers } = await call<Health>("/health");
  return {
    ...data,
    limit: Number(headers.get("X-Max-Request-Length")) || 5000,
  };
}
export async function sample() {
  return (await call<Request>("/sample")).data.client_request;
}
export async function analyze(client_request: string) {
  return (await call<Analysis>("/analyze", { client_request })).data.project;
}

export async function review(project: Project, action: ReviewAction) {
  return (await call<Project>("/review", { project, reviewActions: [action] }))
    .data;
}
export async function generate(project: Project) {
  return (await call<BriefResult>("/generate-brief", { project })).data;
}

export async function processReply(project: Project, replyText: string) {
  return (await call<ReplyResult>("/process-reply", { project, replyText }))
    .data;
}
export async function applyUpdates(project: Project, approvedIds: string[]) {
  return (
    await call<UpdateResult>("/apply-updates", {
      project,
      proposals: project.pendingUpdates,
      approvedIds,
      baseRevision: project.revision,
    })
  ).data;
}
