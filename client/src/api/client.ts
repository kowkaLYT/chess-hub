import type {
  ApiErrorBody,
  TokenResponse,
  ValidationErrorItem,
} from "../types/api";
import { tokenStorage } from "../utils/tokenStorage";

export const API_BASE_URL = "/api/v1";

/** Помилка HTTP-запиту з розібраним тілом `{ detail }`. */
export class ApiError extends Error {
  readonly status: number;
  /** Помилки валідації по полях (для 422), ключ — назва поля. */
  readonly fieldErrors: Record<string, string>;

  constructor(
    status: number,
    message: string,
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

/** Код статусу для мережевих помилок (сервер недоступний). */
export const NETWORK_ERROR_STATUS = 0;

function isValidationErrorList(value: unknown): value is ValidationErrorItem[] {
  return (
    Array.isArray(value) &&
    value.every((item) => typeof item === "object" && item && "msg" in item)
  );
}

async function parseError(response: Response): Promise<ApiError> {
  let body: Partial<ApiErrorBody> | null = null;
  try {
    body = (await response.json()) as Partial<ApiErrorBody>;
  } catch {
    // Тіло відсутнє або не JSON
  }

  const detail = body?.detail;
  if (typeof detail === "string") {
    return new ApiError(response.status, detail);
  }
  if (isValidationErrorList(detail)) {
    // Pydantic додає префікс "Value error, " до повідомлень field_validator
    const cleanMsg = (msg: string) => msg.replace(/^Value error, /, "");
    const fieldErrors: Record<string, string> = {};
    for (const item of detail) {
      const field = item.loc[item.loc.length - 1];
      if (typeof field === "string" && !(field in fieldErrors)) {
        fieldErrors[field] = cleanMsg(item.msg);
      }
    }
    const message = detail.map((item) => cleanMsg(item.msg)).join("; ");
    return new ApiError(response.status, message, fieldErrors);
  }
  return new ApiError(
    response.status,
    response.statusText || `Помилка запиту (${response.status})`,
  );
}

// ---------------------------------------------------------------------------
// Сповіщення про втрату сесії (refresh не вдався) — на нього підписується AuthProvider
// ---------------------------------------------------------------------------

type SessionExpiredListener = () => void;
const sessionExpiredListeners = new Set<SessionExpiredListener>();

export function onSessionExpired(listener: SessionExpiredListener) {
  sessionExpiredListeners.add(listener);
  return () => {
    sessionExpiredListeners.delete(listener);
  };
}

function expireSession() {
  tokenStorage.clear();
  sessionExpiredListeners.forEach((listener) => listener());
}

// ---------------------------------------------------------------------------
// Оновлення токенів із захистом від паралельних запитів
// ---------------------------------------------------------------------------

let refreshPromise: Promise<boolean> | null = null;

async function performRefresh(): Promise<boolean> {
  const refreshToken = tokenStorage.getRefreshToken();
  if (!refreshToken) {
    return false;
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } catch {
    // Мережева помилка: сесію не скидаємо, лише повідомляємо про збій
    throw new ApiError(NETWORK_ERROR_STATUS, "Сервер недоступний.");
  }

  // Лише відмова за самим токеном означає, що сесія втрачена
  if ([401, 403, 422].includes(response.status)) {
    return false;
  }
  if (!response.ok) {
    // Тимчасовий збій сервера (5xx тощо): сесію не скидаємо
    throw await parseError(response);
  }

  const tokens = (await response.json()) as TokenResponse;
  tokenStorage.setTokens(tokens);
  return true;
}

/**
 * Оновлює пару токенів. Паралельні виклики очікують один і той самий запит,
 * тож на /auth/refresh завжди йде не більше одного запиту одночасно.
 */
export function refreshTokens(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = performRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

// ---------------------------------------------------------------------------
// Основна обгортка над fetch
// ---------------------------------------------------------------------------

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  /** Додавати заголовок Authorization (за замовчуванням true). */
  auth?: boolean;
  signal?: AbortSignal;
}

async function send(
  path: string,
  options: RequestOptions,
  accessToken: string | null,
): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }

  try {
    return await fetch(`${API_BASE_URL}${path}`, {
      method: options.method ?? "GET",
      headers,
      body:
        options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiError(NETWORK_ERROR_STATUS, "Сервер недоступний.");
  }
}

/**
 * Виконує запит до REST API.
 * Для авторизованих запитів при 401 автоматично оновлює токени та повторює
 * запит один раз; якщо оновити не вдалося — завершує сесію.
 */
export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const useAuth = options.auth ?? true;
  const accessToken = useAuth ? tokenStorage.getAccessToken() : null;

  let response = await send(path, options, accessToken);

  if (response.status === 401 && useAuth && accessToken) {
    // Токен міг уже оновити інший паралельний запит — тоді просто повторюємо
    const tokenChanged = tokenStorage.getAccessToken() !== accessToken;
    const refreshed = tokenChanged || (await refreshTokens());

    if (!refreshed) {
      expireSession();
      throw await parseError(response);
    }

    response = await send(path, options, tokenStorage.getAccessToken());
    if (response.status === 401) {
      expireSession();
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}
