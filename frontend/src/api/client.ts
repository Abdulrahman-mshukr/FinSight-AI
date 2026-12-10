import type { ApiEnvelope, ApiErrorEnvelope } from "../types";

const API_BASE = "/api/v1";

export class ApiClientError extends Error {
  status: number;
  code: string;
  requestId: string;

  constructor(status: number, code: string, message: string, requestId: string) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

function makeRequestId(): string {
  return globalThis.crypto?.randomUUID?.() ?? `req-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export async function apiGet<T>(path: string): Promise<T> {
  return apiRequest<T>(path, "GET");
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, "POST", body);
}

async function apiRequest<T>(path: string, method: "GET" | "POST", body?: unknown): Promise<T> {
  const requestId = makeRequestId();
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-Request-ID": requestId
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: "same-origin"
    });
  } catch {
    throw new ApiClientError(0, "API_UNREACHABLE", "The local API is unavailable.", requestId);
  }

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = payload as ApiErrorEnvelope;
    throw new ApiClientError(
      response.status,
      error.error?.code ?? "HTTP_ERROR",
      error.error?.message ?? "The local API request failed.",
      error.request_id ?? requestId
    );
  }
  return (payload as ApiEnvelope<T>).data;
}
