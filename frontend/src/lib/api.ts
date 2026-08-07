export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL;

export type HealthResponse = {
  status: string;
};

type AuthPayload = {
  username: string;
  password: string;
};

type AuthApiResponse = {
  token?: unknown;
  session_token?: unknown;
  access_token?: unknown;
};

export type AuthResponse = {
  token: string;
};

function getApiBaseUrl(): string {
  if (!API_BASE_URL) {
    throw new Error(
      "NEXT_PUBLIC_API_BASE_URL is not set. Define it in frontend/.env.local."
    );
  }

  return API_BASE_URL;
}

function resolveAuthToken(response: AuthApiResponse): string | null {
  const candidates = [response.token, response.session_token, response.access_token];
  for (const candidate of candidates) {
    if (typeof candidate === "string" && candidate.trim().length > 0) {
      return candidate;
    }
  }

  return null;
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== "object") {
    return fallback;
  }

  const detail = (payload as { detail?: unknown }).detail;
  if (typeof detail === "string" && detail.trim().length > 0) {
    return detail;
  }

  return fallback;
}

async function parseError(response: Response, fallback: string): Promise<Error> {
  try {
    const payload = (await response.json()) as unknown;
    return new Error(extractErrorMessage(payload, fallback));
  } catch {
    return new Error(fallback);
  }
}

async function postAuth(path: string, payload: AuthPayload): Promise<AuthResponse> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw await parseError(response, "Authentication request failed.");
  }

  const data = (await response.json()) as AuthApiResponse;
  const token = resolveAuthToken(data);

  if (!token) {
    throw new Error("Authentication succeeded but no session token was returned.");
  }

  return { token };
}

export async function registerUser(payload: AuthPayload): Promise<AuthResponse> {
  return postAuth("/register", payload);
}

export async function loginUser(payload: AuthPayload): Promise<AuthResponse> {
  return postAuth("/login", payload);
}

export function buildAuthHeaders(sessionToken?: string | null): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json"
  };

  if (sessionToken && sessionToken.trim().length > 0) {
    headers.Authorization = `Bearer ${sessionToken}`;
  }

  return headers;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${getApiBaseUrl()}/health`, {
    method: "GET",
    headers: buildAuthHeaders(),
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }

  return (await response.json()) as HealthResponse;
}
