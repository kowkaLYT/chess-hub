// Типи REST API автентифікації (див. docs/api.md)

/** Пара JWT-токенів, яку повертають /auth/refresh, /auth/login та /auth/register. */
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

/** Приватний профіль поточного користувача (GET /auth/me, GET /users/me). */
export interface UserMeResponse {
  id: string;
  username: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

/** Відповідь після успішної реєстрації або входу. */
export interface AuthResponse extends TokenResponse {
  user: UserMeResponse;
}

/** Відповідь POST /auth/logout. */
export interface LogoutResponse {
  detail: string;
}

/** Елемент помилки валідації FastAPI/Pydantic (422). */
export interface ValidationErrorItem {
  loc: (string | number)[];
  msg: string;
  type: string;
}

/**
 * Тіло помилки бекенду.
 * Доменні помилки мають `detail: string`, помилки валідації 422 — масив.
 */
export interface ApiErrorBody {
  detail: string | ValidationErrorItem[];
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  identifier: string;
  password: string;
}
