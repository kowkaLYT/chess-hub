import { apiRequest } from "./client";
import type {
  UserPublicResponse,
  UserMeResponse,
  UserUpdateRequest,
  ChangePasswordRequest,
  UserStatsResponse,
  PaginatedGameHistoryResponse,
} from "../types/users";

export const usersApi = {
  getMe(): Promise<UserMeResponse> {
    return apiRequest<UserMeResponse>("/users/me");
  },

  updateMe(data: UserUpdateRequest): Promise<UserMeResponse> {
    return apiRequest<UserMeResponse>("/users/me", {
      method: "PATCH",
      body: data,
    });
  },

  changePassword(data: ChangePasswordRequest): Promise<void> {
    return apiRequest<void>("/users/me/password", {
      method: "PUT",
      body: data,
    });
  },

  deactivateMe(): Promise<void> {
    return apiRequest<void>("/users/me", {
      method: "DELETE",
    });
  },

  getUserById(userId: string): Promise<UserPublicResponse> {
    return apiRequest<UserPublicResponse>(
      `/users/${encodeURIComponent(userId)}`,
      { auth: false },
    );
  },

  getUserByUsername(username: string): Promise<UserPublicResponse> {
    return apiRequest<UserPublicResponse>(
      `/users/by-username/${encodeURIComponent(username)}`,
      { auth: false },
    );
  },

  getMyStats(): Promise<UserStatsResponse> {
    return apiRequest<UserStatsResponse>("/users/me/stats");
  },

  getUserStats(userId: string): Promise<UserStatsResponse> {
    return apiRequest<UserStatsResponse>(
      `/users/${encodeURIComponent(userId)}/stats`,
      { auth: false },
    );
  },

  getMyGames(
    limit = 10,
    offset = 0,
  ): Promise<PaginatedGameHistoryResponse> {
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
    });

    return apiRequest<PaginatedGameHistoryResponse>(
      `/users/me/games?${params.toString()}`,
    );
  },

  getUserGames(
    userId: string,
    limit = 10,
    offset = 0,
  ): Promise<PaginatedGameHistoryResponse> {
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
    });

    return apiRequest<PaginatedGameHistoryResponse>(
      `/users/${encodeURIComponent(userId)}/games?${params.toString()}`,
      { auth: false },
    );
  },
};

export type UsersApi = typeof usersApi;