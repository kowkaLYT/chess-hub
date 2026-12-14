import type { TokenResponse } from "../types/api";

const ACCESS_TOKEN_KEY = "chess-hub.access_token";
const REFRESH_TOKEN_KEY = "chess-hub.refresh_token";

/** Зберігання пари JWT-токенів у localStorage. */
export const tokenStorage = {
  getAccessToken(): string | null {
    return localStorage.getItem(ACCESS_TOKEN_KEY);
  },

  getRefreshToken(): string | null {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
  },

  setTokens(tokens: Pick<TokenResponse, "access_token" | "refresh_token">) {
    localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  },

  clear() {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};
