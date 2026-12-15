import { ApiError, apiRequest } from "../api/client";
import type {
  CreateGameRequest,
  GameStateResponse,
  PaginatedLobbyResponse,
} from "./types";

export function messageOf(error: unknown) {
  return error instanceof ApiError
    ? error.message
    : "Немає зв’язку із сервером. Спробуйте ще раз.";
}

const roomPath = (id: string) =>
  "/games/" + encodeURIComponent(id);

export const games = {
  create: (options: CreateGameRequest) =>
    apiRequest<GameStateResponse>("/games", {
      method: "POST",
      body: options,
    }),

  lobby: (limit: number, offset: number, signal?: AbortSignal) =>
    apiRequest<PaginatedLobbyResponse>(
      `/games/lobby?limit=${limit}&offset=${offset}`,
      {
        auth: false,
        signal,
      },
    ),

  join: (id: string) =>
    apiRequest<GameStateResponse>(roomPath(id) + "/join", {
      method: "POST",
    }),

  invite: (code: string) =>
    apiRequest<GameStateResponse>(
      "/games/join/" + encodeURIComponent(code),
      {
        method: "POST",
      },
    ),

  get: (id: string, signal?: AbortSignal) =>
    apiRequest<GameStateResponse>(roomPath(id), {
      signal,
    }),

  cancel: (id: string) =>
    apiRequest<void>(roomPath(id), {
      method: "DELETE",
    }),
};

export function joinError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 400)
      return "Ви не можете приєднатися до власної гри.";

    if (error.status === 404)
      return "Кімнату не знайдено. Перевірте запрошення.";

    if (error.status === 409)
      return "Кімната вже зайнята або гру завершено.";
  }

  return messageOf(error);
}
