// client.ts - Executes credentialed CSRF-protected API requests and parses the Arvo error envelope.
import { API_BASE_URL, API_V1_PREFIX } from "@/config/env";
import type { ErrorEnvelope } from "@/lib/api/types";

export class ApiError extends Error {
  readonly status: number;
  readonly errorCode: string;
  readonly fieldErrors: Record<string, unknown>;
  readonly requestId: string;

  constructor(status: number, envelope: ErrorEnvelope) {
    super(envelope.message || "Request failed.");
    this.name = "ApiError";
    this.status = status;
    this.errorCode = envelope.error_code || "request_error";
    this.fieldErrors = envelope.field_errors ?? {};
    this.requestId = envelope.request_id ?? "";
  }
}

let cachedCsrfToken: string | null = null;

export function clearCsrfToken(): void {
  cachedCsrfToken = null;
}

export async function ensureCsrfToken(): Promise<string> {
  if (cachedCsrfToken) {
    return cachedCsrfToken;
  }
  const response = await fetch(`${API_BASE_URL}${API_V1_PREFIX}/auth/csrf/`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw await parseApiError(response);
  }
  const body = (await response.json()) as { csrf_token?: string };
  cachedCsrfToken = body.csrf_token ?? "";
  return cachedCsrfToken;
}

export function toApiError(err: unknown, fallbackMessage: string): ApiError {
  if (err instanceof ApiError) {
    return err;
  }
  return new ApiError(0, {
    error_code: "network_error",
    message: fallbackMessage,
    field_errors: {},
    request_id: "",
  });
}

async function parseApiError(response: Response): Promise<ApiError> {
  const headerRequestId = response.headers.get("X-Request-ID") ?? "";
  try {
    const json = (await response.json()) as Partial<ErrorEnvelope>;
    return new ApiError(response.status, {
      error_code: json.error_code ?? "request_error",
      message: json.message ?? `Request failed (${response.status}).`,
      field_errors: json.field_errors ?? {},
      request_id: json.request_id ?? headerRequestId,
    });
  } catch {
    return new ApiError(response.status, {
      error_code: "request_error",
      message: `Request failed (${response.status}).`,
      field_errors: {},
      request_id: headerRequestId,
    });
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const url = `${API_BASE_URL}${API_V1_PREFIX}${path.startsWith("/") ? path : `/${path}`}`;
  const send = async (): Promise<Response> => {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (method !== "GET") {
      headers["X-CSRFToken"] = await ensureCsrfToken();
      headers["Content-Type"] = "application/json";
    }
    if (options.idempotencyKey) {
      headers["Idempotency-Key"] = options.idempotencyKey;
    }
    return fetch(url, {
      method,
      credentials: "include",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });
  };

  let response = await send();
  if (!response.ok && method !== "GET" && response.status === 403) {
    const parsed = await parseApiError(response);
    if (parsed.errorCode === "csrf_failed") {
      clearCsrfToken();
      response = await send();
      if (!response.ok) {
        throw await parseApiError(response);
      }
    } else {
      throw parsed;
    }
  } else if (!response.ok) {
    throw await parseApiError(response);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function fieldErrorText(error: ApiError | null, field: string): string | undefined {
  if (!error) {
    return undefined;
  }
  const value = error.fieldErrors[field];
  if (Array.isArray(value) && value.length > 0) {
    return String(value[0]);
  }
  if (typeof value === "string") {
    return value;
  }
  return undefined;
}
