// client.test.ts - Verifies automatic CSRF retry on csrf_failed and network error fallback.
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiRequest, clearCsrfToken, toApiError } from "./client";

describe("apiRequest", () => {
  afterEach(() => {
    clearCsrfToken();
    vi.restoreAllMocks();
  });

  it("retries once after refreshing CSRF token on csrf_failed", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ csrf_token: "stale" }), { status: 200 })
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ error_code: "csrf_failed", message: "CSRF failed", field_errors: {}, request_id: "r1" }),
          { status: 403 }
        )
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ csrf_token: "fresh" }), { status: 200 })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ ok: true }), { status: 200 })
      );

    const res = await apiRequest<{ ok: boolean }>("/auth/login/", { method: "POST", body: {} });
    expect(res.ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("maps unknown errors cleanly via toApiError", () => {
    const err = toApiError(new Error("boom"), "Fallback message");
    expect(err.errorCode).toBe("network_error");
    expect(err.message).toBe("Fallback message");
  });
});
