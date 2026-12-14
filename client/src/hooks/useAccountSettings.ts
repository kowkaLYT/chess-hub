import type { UsersApi } from "../api/users";

import type {
  UserMeResponse,
  UserUpdateRequest,
  ChangePasswordRequest,
} from "../types/users";

interface AccountSettingsOptions {
  api: UsersApi;
  refreshUser: () => Promise<void>;
  logout: () => void | Promise<void>;
  onUserUpdated: (user: UserMeResponse) => void;
  onDeactivated: () => void;
}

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

export function useAccountSettings({
  api,
  refreshUser,
  logout,
  onUserUpdated,
  onDeactivated,
}: AccountSettingsOptions) {
  async function updateProfile(
    data: UserUpdateRequest,
  ): Promise<void> {
    let updatedUser: UserMeResponse;

    try {
      updatedUser = await api.updateMe(data);
    } catch (error) {
      if (getStatus(error) === 409) {
        throw new Error(
          "Ім'я користувача або електронна пошта вже використовується.",
          { cause: error },
        );
      }

      if (getStatus(error) === 422) {
        throw new Error(
          "Перевірте правильність введених даних.",
          { cause: error },
        );
      }

      throw new Error(
        "Не вдалося оновити особисті дані.",
        { cause: error },
      );
    }

    onUserUpdated(updatedUser);

    await refreshUser();
  }

  async function changePassword(
    data: ChangePasswordRequest,
  ): Promise<void> {
    try {
      await api.changePassword(data);
    } catch (error) {
      if (getStatus(error) === 400) {
        throw new Error(
          "Перевірте правильність поточного пароля.",
          { cause: error },
        );
      }

      if (getStatus(error) === 422) {
        throw new Error(
          "Новий пароль не відповідає вимогам безпеки.",
          { cause: error },
        );
      }

      throw new Error(
        "Не вдалося змінити пароль.",
        { cause: error },
      );
    }
  }

  async function deactivateAccount(): Promise<void> {
    try {
      await api.deactivateMe();
    } catch (error) {
      throw new Error(
        "Не вдалося деактивувати акаунт.",
        { cause: error },
      );
    }

    try {
      await logout();
    } finally {
      onDeactivated();
    }
  }

  return {
    updateProfile,
    changePassword,
    deactivateAccount,
  };
}