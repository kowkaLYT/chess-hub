import type {
  UserPublicResponse,
  UserMeResponse,
  UserUpdateRequest,
  ChangePasswordRequest,
  UserStatsResponse,
  PaginatedGameHistoryResponse,
} from "../types/users";

type ApiRequest = <T>(
  path: string,
  options?: RequestInit,
) => Promise<T>;

export function createUsersApi(request: ApiRequest) {
  return {
    // Отримання власного профілю
    getMe(): Promise<UserMeResponse> {
      return request<UserMeResponse>("/users/me");
    },

    // Оновлення особистих даних
    updateMe(
      data: UserUpdateRequest,
    ): Promise<UserMeResponse> {
      return request<UserMeResponse>("/users/me", {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });
    },

    // Зміна пароля
    changePassword(
      data: ChangePasswordRequest,
    ): Promise<void> {
      return request<void>("/users/me/password", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });
    },

    // Деактивація власного акаунта
    deactivateMe(): Promise<void> {
      return request<void>("/users/me", {
        method: "DELETE",
      });
    },

    // Отримання публічного профілю за ID
    getUserById(
      userId: string,
    ): Promise<UserPublicResponse> {
      return request<UserPublicResponse>(
        `/users/${encodeURIComponent(userId)}`,
      );
    },

    // Отримання профілю за іменем користувача
    getUserByUsername(
      username: string,
    ): Promise<UserPublicResponse> {
      return request<UserPublicResponse>(
        `/users/by-username/${encodeURIComponent(username)}`,
      );
    },

    // Отримання власної статистики
    getMyStats(): Promise<UserStatsResponse> {
      return request<UserStatsResponse>(
        "/users/me/stats",
      );
    },

    // Отримання статистики іншого гравця
    getUserStats(
      userId: string,
    ): Promise<UserStatsResponse> {
      return request<UserStatsResponse>(
        `/users/${encodeURIComponent(userId)}/stats`,
      );
    },

    // Отримання власної історії партій
    getMyGames(
      limit = 10,
      offset = 0,
    ): Promise<PaginatedGameHistoryResponse> {
      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
      });

      return request<PaginatedGameHistoryResponse>(
        `/users/me/games?${params.toString()}`,
      );
    },

    // Отримання історії партій іншого гравця
    getUserGames(
      userId: string,
      limit = 10,
      offset = 0,
    ): Promise<PaginatedGameHistoryResponse> {
      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
      });

      return request<PaginatedGameHistoryResponse>(
        `/users/${encodeURIComponent(userId)}/games?${params.toString()}`,
      );
    },
  };
}

export type UsersApi = ReturnType<typeof createUsersApi>;
