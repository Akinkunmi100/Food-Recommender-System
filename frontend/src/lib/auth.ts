const ACCESS_TOKEN_KEY = "naijafood.access_token";
const REFRESH_TOKEN_KEY = "naijafood.refresh_token";

function storage(): Storage | null {
  return typeof window === "undefined" ? null : window.sessionStorage;
}

export function getAuthToken(): string | null {
  return storage()?.getItem(ACCESS_TOKEN_KEY) ?? null;
}

export function setAuthTokens(accessToken: string, refreshToken?: string): void {
  storage()?.setItem(ACCESS_TOKEN_KEY, accessToken);
  if (refreshToken) storage()?.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearAuthTokens(): void {
  storage()?.removeItem(ACCESS_TOKEN_KEY);
  storage()?.removeItem(REFRESH_TOKEN_KEY);
}
