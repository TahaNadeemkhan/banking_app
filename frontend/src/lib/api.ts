export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL;
export const SESSION_TOKEN_STORAGE_KEY = "dummy-banking-session-token";

export type HealthResponse = {
  status: string;
};

export type BalanceResponse = {
  balance: number;
};

export class ApiError extends Error {
  readonly statusCode: number;

  constructor(message: string, statusCode: number) {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
  }
}

function getApiBaseUrl(): string {
  if (!API_BASE_URL) {
    throw new Error(
      "NEXT_PUBLIC_API_BASE_URL is not set. Define it in frontend/.env.local."
    );
  }

  return API_BASE_URL;
}

function createAuthHeaders(sessionToken: string): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-User-Id": sessionToken
  };
}

export function getSessionToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  return window.localStorage.getItem(SESSION_TOKEN_STORAGE_KEY);
}

export function setSessionToken(sessionToken: string): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.setItem(SESSION_TOKEN_STORAGE_KEY, sessionToken);
}

export function clearSessionToken(): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.removeItem(SESSION_TOKEN_STORAGE_KEY);
}

export async function fetchBalance(sessionToken: string): Promise<BalanceResponse> {
  const response = await fetch(`${getApiBaseUrl()}/balance`, {
    method: "GET",
    headers: createAuthHeaders(sessionToken),
    cache: "no-store"
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;

    try {
      const body = (await response.json()) as { detail?: string };
      if (typeof body.detail === "string" && body.detail.trim() !== "") {
        detail = body.detail;
      }
    } catch {
      // Non-JSON response falls back to status-based detail.
    }

    throw new ApiError(detail, response.status);
  }

  return (await response.json()) as BalanceResponse;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${getApiBaseUrl()}/health`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json"
    },
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }

  return (await response.json()) as HealthResponse;
}
