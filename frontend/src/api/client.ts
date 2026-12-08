import type {
  ApiErrorEnvelope,
  PolicyBindPayload,
  PolicyResponse,
  QuoteCreatePayload,
  QuoteResponse,
} from "../types/insurance";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export class ApiClientError extends Error {
  code: string;
  status: number;
  details?: unknown;
  requestId?: string;

  constructor(message: string, code: string, status: number, details?: unknown, requestId?: string) {
    super(message);
    this.name = "ApiClientError";
    this.code = code;
    this.status = status;
    this.details = details;
    this.requestId = requestId;
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let envelope: ApiErrorEnvelope | null = null;
    try {
      envelope = (await res.json()) as ApiErrorEnvelope;
    } catch {
      // non-JSON response
    }
    if (envelope?.error) {
      throw new ApiClientError(
        envelope.error.message,
        envelope.error.code,
        res.status,
        envelope.error.details,
        envelope.error.request_id
      );
    }
    throw new ApiClientError(`Request failed with status ${res.status}`, "HTTP_ERROR", res.status);
  }
  return (await res.json()) as T;
}

export async function createQuote(
  payload: QuoteCreatePayload,
  idempotencyKey?: string
): Promise<QuoteResponse> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (idempotencyKey) {
    headers["Idempotency-Key"] = idempotencyKey;
  }
  const res = await fetch(`${API_BASE}/quotes`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });
  return handleResponse<QuoteResponse>(res);
}

export async function bindPolicy(
  payload: PolicyBindPayload,
  idempotencyKey: string
): Promise<PolicyResponse> {
  const res = await fetch(`${API_BASE}/policies/bind`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(payload),
  });
  return handleResponse<PolicyResponse>(res);
}

export async function fetchQuotes(): Promise<QuoteResponse[]> {
  const res = await fetch(`${API_BASE}/quotes?limit=25`);
  return handleResponse<QuoteResponse[]>(res);
}

export async function fetchPolicies(): Promise<PolicyResponse[]> {
  const res = await fetch(`${API_BASE}/policies?limit=25`);
  return handleResponse<PolicyResponse[]>(res);
}

export async function fetchHealth(): Promise<{ status: string; database: string; redis: string }> {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}
