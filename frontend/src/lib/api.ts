export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL;

const SESSION_TOKEN_STORAGE_KEY = "dummyBankingSessionToken";
const SESSION_USER_ID_STORAGE_KEY = "dummyBankingUserId";

export type HealthResponse = {
  status: string;
};

export type MoneyAction = "deposit" | "withdraw" | "transfer";

export type MoneyActionRequest = {
  amount: string;
  recipientReference?: string;
};

export type MoneyActionResponse = {
  balance: number;
};

function assertApiBaseUrl(): string {
  if (!API_BASE_URL) {
    throw new Error(
      "NEXT_PUBLIC_API_BASE_URL is not set. Define it in frontend/.env.local."
    );
  }

  return API_BASE_URL;
}

function getSessionHeaders(): Record<string, string> {
  if (typeof window === "undefined") {
    return {};
  }

  const token = window.localStorage.getItem(SESSION_TOKEN_STORAGE_KEY);
  const userId = window.localStorage.getItem(SESSION_USER_ID_STORAGE_KEY);

  const headers: Record<string, string> = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  if (userId) {
    headers["X-User-Id"] = userId;
  }

  return headers;
}

async function parseApiError(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: string };
    if (typeof payload.detail === "string" && payload.detail.trim().length > 0) {
      return payload.detail;
    }
  } catch {
    // Swallow JSON parsing errors and return generic fallback message.
  }

  return `Request failed with status ${response.status}.`;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const apiBaseUrl = assertApiBaseUrl();

  const response = await fetch(`${apiBaseUrl}/health`, {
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

export async function submitMoneyAction(
  action: MoneyAction,
  payload: MoneyActionRequest
): Promise<MoneyActionResponse> {
  const apiBaseUrl = assertApiBaseUrl();

  const endpoint =
    action === "deposit" ? "/deposit" : action === "withdraw" ? "/withdraw" : "/transfer";

  const requestBody: {
    amount: string;
    recipient_reference?: string;
  } = {
    amount: payload.amount
  };

  if (action === "transfer" && payload.recipientReference) {
    requestBody.recipient_reference = payload.recipientReference;
  }

  const response = await fetch(`${apiBaseUrl}${endpoint}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getSessionHeaders()
    },
    body: JSON.stringify(requestBody)
  });

  if (!response.ok) {
    throw new Error(await parseApiError(response));
  }

  return (await response.json()) as MoneyActionResponse;
}
