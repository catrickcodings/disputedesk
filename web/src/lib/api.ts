// Server-only client for the DisputeDesk API.
// The API key lives ONLY here (server env). Importing this file from a Client
// Component is a build error thanks to "server-only".
import "server-only";

import type { Case, CaseStatus, CaseSummary } from "./types";

const API_URL = (process.env.API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const API_KEY = process.env.APP_API_KEY ?? "";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init: RequestInit & { timeoutMs?: number } = {}): Promise<T> {
  const { timeoutMs = 15_000, ...rest } = init;
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...rest,
      cache: "no-store", // case data must always be fresh
      signal: AbortSignal.timeout(timeoutMs),
      headers: {
        "Content-Type": "application/json",
        ...(API_KEY ? { "X-API-Key": API_KEY } : {}),
        ...rest.headers,
      },
    });
  } catch (err) {
    const timedOut = err instanceof Error && err.name === "TimeoutError";
    throw new ApiError(503, timedOut ? "The DisputeDesk API took too long to respond." : "The DisputeDesk API is unreachable.");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<{ status: string }>("/health", { timeoutMs: 4_000 }),
  listCases: (status?: CaseStatus) =>
    request<CaseSummary[]>(`/cases${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  getCase: (id: number) => request<Case>(`/cases/${id}`),
  // The agent loop can take 10-30s (several LLM calls + tools), so allow longer.
  triage: (customerId: string, text: string) =>
    request<Case>("/triage", {
      method: "POST",
      body: JSON.stringify({ customer_id: customerId, text }),
      timeoutMs: 90_000,
    }),
  approve: (id: number, reviewer: string, editedReply?: string) =>
    request<Case>(`/cases/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ reviewer, edited_reply: editedReply || null }),
    }),
  reject: (id: number, reviewer: string, reason: string) =>
    request<Case>(`/cases/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ reviewer, reason }),
    }),
};
