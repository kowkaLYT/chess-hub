import type {
  AuthResponse,
  LoginRequest,
  LogoutResponse,
  RegisterRequest,
  UserMeResponse,
} from "../types/api";
import { apiRequest } from "./client";

export const authApi = {
  register(payload: RegisterRequest) {
    return apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: payload,
      auth: false,
    });
  },

  login(payload: LoginRequest) {
    return apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: payload,
      auth: false,
    });
  },

  logout() {
    return apiRequest<LogoutResponse>("/auth/logout", { method: "POST" });
  },

  me(signal?: AbortSignal) {
    return apiRequest<UserMeResponse>("/auth/me", { signal });
  },
};
