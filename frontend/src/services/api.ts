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
import {
  responses,
  ensure,
  checked,
  checkReply,
  checkReview,
  checkApply,
  checkQuestions,
} from "./contracts";
export class ApiError extends Error {
  constructor(
    message: string,
    readonly code: string,
    readonly retryable: boolean,
  ) {
    super(message);
  }
}
async function call<T>(
  path: keyof typeof responses,
  body?: object,
  timeout = 8000,
) {
  let response: Response;
  let data: unknown;
  try {
    response = await fetch(
      (import.meta.env.VITE_API_URL || "/api").replace(/\/+$/, "") + path,
      {
        signal: AbortSignal.timeout(body ? 310000 : timeout),
        redirect: "error",
        credentials: "omit",
        cache: "no-store",
        ...(body
          ? {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(body),
            }
          : {}),
      },
    );
    data = await response.json().catch((error: unknown) => {
      if (error instanceof SyntaxError) return null;
      throw error;
    });
  } catch (error) {
    if (error instanceof Error && error.name === "TimeoutError")
      throw new ApiError(
        body
          ? "The request timed out. Your work is still here. Retry when ready."
          : "The API is taking longer to start. Your text is safe in this tab.",
        "timeout",
        true,
      );
    throw new ApiError(
      "Could not reach the API. Check your connection or the website's API configuration, then retry.",
      "network",
      true,
    );
  }

  if (response.ok && !data)
    throw new ApiError(
      "The API did not return JSON. It may be starting up. Check the API address if this persists.",
      "invalid_response",
      true,
    );
  if (!response.ok) {
    const failure = data as Partial<ErrorResponse> | null;
    throw new ApiError(
      typeof failure?.message === "string"
        ? failure.message
        : "Backend unavailable. Check the server and retry.",
      typeof failure?.code === "string" ? failure.code : "unavailable",
      typeof failure?.retryable === "boolean"
        ? failure.retryable
        : response.status >= 500,
    );
  }
  if (!responses[path](data))
    throw new ApiError(
      "Unexpected backend response. Your previous work is unchanged.",
      "invalid_response",
      false,
    );
  return { data: data as T, headers: response.headers };
}
export async function health() {
  const { data, headers } = await call<Health>("/health", undefined, 20000);
  const limit = Number(headers.get("X-Max-Request-Length") ?? 5000);
  if (!Number.isSafeInteger(limit) || limit < 1)
    throw new ApiError(
      "Invalid request limit from the API. Reconnect to try again.",
      "invalid_response",
      true,
    );
  return { ...data, limit };
}
export async function sample() {
  return (await call<Request>("/sample")).data.client_request;
}
export async function analyze(client_request: string) {
  const p = checked(
    (await call<Analysis>("/analyze", { client_request })).data.project,
  );
  ensure(
    p.revision === 0 &&
      p.sources.length === 1 &&
      p.sources[0].text === client_request &&
      !p.changeLog.length &&
      p.requirements.every((r) => r.reviewStatus === "pending"),
  );
  return p;
}

export async function review(project: Project, action: ReviewAction) {
  const next = (
    await call<Project>("/review", { project, reviewActions: [action] })
  ).data;
  checkReview(project, next, action);
  return next;
}
export async function generate(project: Project) {
  const result = (await call<BriefResult>("/generate-brief", { project })).data;
  checkQuestions(result.questions, project);
  return result;
}

export async function processReply(project: Project, replyText: string) {
  const result = (
    await call<ReplyResult>("/process-reply", { project, replyText })
  ).data;
  checkReply(result, project, replyText);
  return result;
}
export async function applyUpdates(project: Project, approvedIds: string[]) {
  const data = (
    await call<UpdateResult>("/apply-updates", {
      project,
      proposals: project.pendingUpdates,
      approvedIds,
      baseRevision: project.revision,
    })
  ).data;
  checkApply(project, data, approvedIds);
  return data;
}
