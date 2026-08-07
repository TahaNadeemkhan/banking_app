const SESSION_TOKEN_KEY = "dummy-banking-session-token";

function isBrowser(): boolean {
  return typeof window !== "undefined";
}

export function getSessionToken(): string | null {
  if (!isBrowser()) {
    return null;
  }

  return window.localStorage.getItem(SESSION_TOKEN_KEY);
}

export function persistSessionToken(token: string): void {
  if (!isBrowser()) {
    return;
  }

  window.localStorage.setItem(SESSION_TOKEN_KEY, token);
}

export function clearSessionToken(): void {
  if (!isBrowser()) {
    return;
  }

  window.localStorage.removeItem(SESSION_TOKEN_KEY);
}

export function hasSessionToken(): boolean {
  const token = getSessionToken();
  return typeof token === "string" && token.trim().length > 0;
}
