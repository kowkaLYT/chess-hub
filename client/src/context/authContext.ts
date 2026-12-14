import { createContext } from "react";
import type {
  LoginRequest,
  RegisterRequest,
  UserMeResponse,
} from "../types/api";

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

export interface AuthContextValue {
  user: UserMeResponse | null;
  status: AuthStatus;
  login: (payload: LoginRequest) => Promise<UserMeResponse>;
  register: (payload: RegisterRequest) => Promise<UserMeResponse>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<UserMeResponse | null>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
