import { useEffect, useState } from "react";

import type { UsersApi } from "../api/users";

import type {
  UserMeResponse,
  UserPublicResponse,
  UserStatsResponse,
  PaginatedGameHistoryResponse,
} from "../types/users";

const PAGE_SIZE = 10;

interface ProfileData {
  user: UserMeResponse | UserPublicResponse | null;
  stats: UserStatsResponse | null;
  history: PaginatedGameHistoryResponse | null;
}

const emptyData: ProfileData = {
  user: null,
  stats: null,
  history: null,
};

function getStatus(error: unknown): number | undefined {
  if (
    typeof error === "object" &&
    error !== null &&
    "status" in error &&
    typeof error.status === "number"
  ) {
    return error.status;
  }

  return undefined;
}

export function useProfile(
  api: UsersApi,
  userId?: string,
) {
  const isOwnProfile = userId === undefined;

  const [data, setData] =
    useState<ProfileData>(emptyData);

  const [offset, setOffset] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isHistoryLoading, setIsHistoryLoading] =
    useState(false);

  const [error, setError] = useState<string | null>(null);
  const [historyError, setHistoryError] =
    useState<string | null>(null);

  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      setIsLoading(true);
      setError(null);
      setData(emptyData);
      setOffset(0);

      try {
        const [user, stats] = await Promise.all([
          userId === undefined
            ? api.getMe()
            : api.getUserById(userId),

          userId === undefined
            ? api.getMyStats()
            : api.getUserStats(userId),
        ]);

        if (active) {
          setData((previous) => ({
            ...previous,
            user,
            stats,
          }));
        }
      } catch (requestError) {
        if (active) {
          setError(
            getStatus(requestError) === 404
              ? "Користувача не знайдено."
              : "Не вдалося завантажити профіль.",
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadProfile();

    return () => {
      active = false;
    };
  }, [api, userId, revision]);

  useEffect(() => {
    let active = true;

    async function loadHistory() {
      setIsHistoryLoading(true);
      setHistoryError(null);

      try {
        const history =
          userId === undefined
            ? await api.getMyGames(PAGE_SIZE, offset)
            : await api.getUserGames(
                userId,
                PAGE_SIZE,
                offset,
              );

        if (active) {
          setData((previous) => ({
            ...previous,
            history,
          }));
        }
      } catch {
        if (active) {
          setHistoryError(
            "Не вдалося завантажити історію партій.",
          );
        }
      } finally {
        if (active) {
          setIsHistoryLoading(false);
        }
      }
    }

    void loadHistory();

    return () => {
      active = false;
    };
  }, [api, userId, offset, revision]);

  function reload() {
    setRevision((previous) => previous + 1);
  }

  function updateUser(user: UserMeResponse) {
    setData((previous) => ({
      ...previous,
      user,
    }));
  }

  return {
    ...data,
    isOwnProfile,
    isLoading,
    isHistoryLoading,
    error,
    historyError,
    offset,
    setOffset,
    reload,
    updateUser,
  };
}
