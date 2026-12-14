import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { authApi } from "../api/auth";
import { ApiError, onSessionExpired } from "../api/client";
import type {
  AuthResponse,
  LoginRequest,
  RegisterRequest,
  UserMeResponse,
} from "../types/api";
import { tokenStorage } from "../utils/tokenStorage";
import { AuthContext } from "./authContext";
import type { AuthContextValue, AuthStatus } from "./authContext";

function hasStoredSession() {
  return Boolean(
    tokenStorage.getAccessToken() || tokenStorage.getRefreshToken(),
  );
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserMeResponse | null>(null);
  const [status, setStatus] = useState<AuthStatus>(() =>
    hasStoredSession() ? "loading" : "unauthenticated",
  );

  const applyUser = useCallback((next: UserMeResponse | null) => {
    setUser(next);
    setStatus(next ? "authenticated" : "unauthenticated");
  }, []);

  // Відновлення сесії після перезавантаження сторінки
  useEffect(() => {
    if (!hasStoredSession()) {
      return;
    }
    const controller = new AbortController();
    authApi
      .me(controller.signal)
      .then(applyUser)
      .catch((error: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        if (error instanceof ApiError && [401, 403].includes(error.status)) {
          tokenStorage.clear();
        }
        applyUser(null);
      });
    return () => controller.abort();
  }, [applyUser]);

  // Якщо refresh-токен більше не дійсний — виходимо з акаунту
  useEffect(() => onSessionExpired(() => applyUser(null)), [applyUser]);

  const startSession = useCallback(
    (response: AuthResponse) => {
      tokenStorage.setTokens(response);
      applyUser(response.user);
      return response.user;
    },
    [applyUser],
  );

  const login = useCallback(
    async (payload: LoginRequest) => startSession(await authApi.login(payload)),
    [startSession],
  );

  const register = useCallback(
    async (payload: RegisterRequest) =>
      startSession(await authApi.register(payload)),
    [startSession],
  );

  const logout = useCallback(async () => {
    try {
      if (tokenStorage.getAccessToken()) {
        await authApi.logout();
      }
    } catch {
      // Локальний вихід виконуємо навіть якщо сервер недоступний
    } finally {
      tokenStorage.clear();
      applyUser(null);
    }
  }, [applyUser]);

  const refreshUser = useCallback(async () => {
    if (!hasStoredSession()) {
      applyUser(null);
      return null;
    }
    const me = await authApi.me();
    applyUser(me);
    return me;
  }, [applyUser]);

  const value = useMemo<AuthContextValue>(
    () => ({ user, status, login, register, logout, refreshUser }),
    [user, status, login, register, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
