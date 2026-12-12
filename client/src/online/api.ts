import type {
  CreateGameRequest,
  GameStateResponse,
  PaginatedLobbyResponse,
  GamePlayerInfo,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function messageOf(error: unknown) {
  return error instanceof ApiError
    ? error.message
    : "Немає зв’язку із сервером. Спробуйте ще раз.";
}

type Tokens = { access_token: string; refresh_token: string };
type Session = Tokens & { user: GamePlayerInfo };
const key = "chess-hub.session";
const saved = sessionStorage.getItem(key);
let session: Session | null = null;
if (saved) {
  try {
    const value = JSON.parse(saved);
    if (value?.user?.id && value.access_token && value.refresh_token)
      session = value;
  } catch {
    sessionStorage.removeItem(key);
  }
}
const listeners = new Set<() => void>();
export const currentSession = () => session;
export function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
export function setSession(next: Session | null) {
  session = next;
  if (next) sessionStorage.setItem(key, JSON.stringify(next));
  else sessionStorage.removeItem(key);
  listeners.forEach((callback) => callback());
}

async function request<T>(
  path: string,
  method = "GET",
  body?: unknown,
  token?: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    method,
    signal: signal ?? AbortSignal.timeout(15000),
    headers: {
      ...(token && { Authorization: "Bearer " + token }),
      ...(body !== undefined && { "Content-Type": "application/json" }),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    const detail = data?.detail;
    throw new ApiError(
      response.status,
      typeof detail === "string"
        ? detail
        : (detail?.[0]?.msg ?? "Сервер не відповідає. Спробуйте ще раз."),
    );
  }
  return data;
}

export async function authenticate(
  credentials:
    | { username: string; email: string; password: string }
    | { identifier: string; password: string },
) {
  const path = "username" in credentials ? "/auth/register" : "/auth/login";
  setSession(await request<Session>(path, "POST", credentials));
}

let refreshing: Promise<void> | undefined;
export async function refreshSession(stale: string) {
  const previous = session;
  if (!previous || previous.access_token !== stale) return;
  refreshing ??= request<Tokens>("/auth/refresh", "POST", {
    refresh_token: previous.refresh_token,
  })
    .then((tokens) => {
      if (session === previous) setSession({ ...previous, ...tokens });
    })
    .catch((error) => {
      if (
        session === previous &&
        error instanceof ApiError &&
        [401, 403].includes(error.status)
      )
        setSession(null);
      throw error;
    })
    .finally(() => {
      refreshing = undefined;
    });
  return refreshing;
}

async function authenticated<T>(
  path: string,
  method: string,
  body?: unknown,
): Promise<T> {
  const playerId = session?.user.id;
  const token = session?.access_token;
  if (!token) throw new ApiError(401, "Увійдіть у свій обліковий запис.");
  try {
    return await request<T>(path, method, body, token);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    await refreshSession(token);
    if (!session || session.user.id !== playerId) throw error;
    return request<T>(path, method, body, session.access_token);
  }
}

const roomPath = (id: string) => "/games/" + encodeURIComponent(id);
export const games = {
  create: (options: CreateGameRequest) =>
    authenticated<GameStateResponse>("/games", "POST", options),
  lobby: (limit: number, offset: number, signal?: AbortSignal) =>
    request<PaginatedLobbyResponse>(
      `/games/lobby?limit=${limit}&offset=${offset}`,
      "GET",
      undefined,
      undefined,
      signal,
    ),
  join: (id: string) =>
    authenticated<GameStateResponse>(roomPath(id) + "/join", "POST"),
  invite: (code: string) =>
    authenticated<GameStateResponse>(
      "/games/join/" + encodeURIComponent(code),
      "POST",
    ),
  get: (id: string, signal?: AbortSignal) =>
    request<GameStateResponse>(
      roomPath(id),
      "GET",
      undefined,
      undefined,
      signal,
    ),
  cancel: (id: string) => authenticated<void>(roomPath(id), "DELETE"),
};
export function joinError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 400) return "Ви не можете приєднатися до власної гри.";
    if (error.status === 404)
      return "Кімнату не знайдено. Перевірте запрошення.";
    if (error.status === 409) return "Кімната вже зайнята або гру завершено.";
  }
  return messageOf(error);
}