import { useRef, useState } from "react";
import type { FormEvent } from "react";

import type {
  UserMeResponse,
  UserUpdateRequest,
  ChangePasswordRequest,
} from "../../types/users";

import styles from "./AccountSettings.module.css";

interface AccountSettingsProps {
  user: UserMeResponse;
  onUpdate: (data: UserUpdateRequest) => Promise<void>;
  onChangePassword: (
    data: ChangePasswordRequest,
  ) => Promise<void>;
  onDeactivate: () => Promise<void>;
  onBack: () => void;
}

interface Message {
  type: "success" | "error";
  text: string;
}

function getErrorMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : "Сталася помилка. Спробуйте ще раз.";
}

export default function AccountSettings({
  user,
  onUpdate,
  onChangePassword,
  onDeactivate,
  onBack,
}: AccountSettingsProps) {
  const [username, setUsername] = useState(user.username);
  const [email, setEmail] = useState(user.email);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [profileMessage, setProfileMessage] =
    useState<Message | null>(null);

  const [passwordMessage, setPasswordMessage] =
    useState<Message | null>(null);

  const [deleteMessage, setDeleteMessage] =
    useState<Message | null>(null);

  const [isSaving, setIsSaving] = useState(false);
  const [isChangingPassword, setIsChangingPassword] =
    useState(false);
  const [isDeleting, setIsDeleting] = useState(false);

  const dialogRef = useRef<HTMLDialogElement>(null);

  async function handleUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isBusy) return;
    setProfileMessage(null);

    const trimmedUsername = username.trim();
    const trimmedEmail = email.trim().toLowerCase();

    if (!trimmedUsername || !trimmedEmail) {
      setProfileMessage({
        type: "error",
        text: "Заповніть усі поля.",
      });
      return;
    }

    if (!/^[A-Za-z0-9_-]{3,32}$/.test(trimmedUsername)) {
      setProfileMessage({
        type: "error",
        text: "Ім’я користувача: 3–32 символи, латинські літери, цифри, _ або -.",
      });
      return;
    }

    if (trimmedEmail.length > 255 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setProfileMessage({
        type: "error",
        text: "Введіть коректну електронну пошту (до 255 символів).",
      });
      return;
    }

    const data: UserUpdateRequest = {};

    if (trimmedUsername !== user.username) {
      data.username = trimmedUsername;
    }

    if (trimmedEmail !== user.email) {
      data.email = trimmedEmail;
    }

    if (Object.keys(data).length === 0) {
      setProfileMessage({
        type: "success",
        text: "Немає змін для збереження.",
      });
      return;
    }

    setIsSaving(true);

    try {
      await onUpdate(data);

      setUsername(trimmedUsername);
      setEmail(trimmedEmail);

      setProfileMessage({
        type: "success",
        text: "Особисті дані успішно оновлено.",
      });
    } catch (error) {
      setProfileMessage({
        type: "error",
        text: getErrorMessage(error),
      });
    } finally {
      setIsSaving(false);
    }
  }

  async function handlePassword(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();
    if (isBusy) return;
    setPasswordMessage(null);

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordMessage({
        type: "error",
        text: "Заповніть усі поля.",
      });
      return;
    }

    if ([...newPassword].length < 8 || [...newPassword].length > 128 || [...currentPassword].length > 128) {
      setPasswordMessage({
        type: "error",
        text: "Новий пароль має містити 8–128 символів, поточний — до 128.",
      });
      return;
    }

    if (!/\p{L}/u.test(newPassword) || !/\p{Nd}/u.test(newPassword)) {
      setPasswordMessage({
        type: "error",
        text: "Новий пароль має містити щонайменше одну літеру та одну цифру.",
      });
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordMessage({
        type: "error",
        text: "Нові паролі не збігаються.",
      });
      return;
    }

    if (currentPassword === newPassword) {
      setPasswordMessage({
        type: "error",
        text: "Новий пароль має відрізнятися від поточного.",
      });
      return;
    }

    setIsChangingPassword(true);

    try {
      await onChangePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");

      setPasswordMessage({
        type: "success",
        text: "Пароль успішно змінено.",
      });
    } catch (error) {
      setPasswordMessage({
        type: "error",
        text: getErrorMessage(error),
      });
    } finally {
      setIsChangingPassword(false);
    }
  }

  async function handleDeactivate() {
    if (isBusy) return;
    setDeleteMessage(null);
    setIsDeleting(true);

    try {
      await onDeactivate();
      dialogRef.current?.close();
    } catch (error) {
      setDeleteMessage({
        type: "error",
        text: getErrorMessage(error),
      });
    } finally {
      setIsDeleting(false);
    }
  }

  const isBusy =
    isSaving || isChangingPassword || isDeleting;

  return (
    <div className={styles.page}>
      <main className={styles.container}>
        <button
          type="button"
          className={styles.backButton}
          onClick={onBack}
          disabled={isBusy}
        >
          ← До профілю
        </button>

        <h1 className={styles.title}>
          Налаштування акаунта
        </h1>

        <section className={styles.card}>
          <h2>Особисті дані</h2>

          <form
            className={styles.form}
            onSubmit={handleUpdate}
            noValidate
          >
            <label className={styles.field}>
              Ім&apos;я користувача

              <input
                type="text"
                value={username}
                onChange={(event) =>
                  setUsername(event.target.value)
                }
                autoComplete="username"
                required
                disabled={isBusy}
              />
            </label>

            <label className={styles.field}>
              Електронна пошта

              <input
                type="email"
                value={email}
                onChange={(event) =>
                  setEmail(event.target.value)
                }
                autoComplete="email"
                required
                disabled={isBusy}
              />
            </label>

            {profileMessage && (
              <p
                className={styles[profileMessage.type]}
                role={
                  profileMessage.type === "error"
                    ? "alert"
                    : "status"
                }
              >
                {profileMessage.text}
              </p>
            )}

            <div className={styles.actions}>
              <button
                type="submit"
                className={styles.primaryButton}
                disabled={isBusy}
              >
                {isSaving
                  ? "Збереження..."
                  : "Зберегти зміни"}
              </button>
            </div>
          </form>
        </section>

        <section className={styles.card}>
          <h2>Зміна пароля</h2>

          <form
            className={styles.form}
            onSubmit={handlePassword}
            noValidate
          >
            <label className={styles.field}>
              Поточний пароль

              <input
                type="password"
                value={currentPassword}
                onChange={(event) =>
                  setCurrentPassword(event.target.value)
                }
                placeholder="Введіть поточний пароль"
                autoComplete="current-password"
                required
                disabled={isBusy}
              />
            </label>

            <label className={styles.field}>
              Новий пароль

              <input
                type="password"
                value={newPassword}
                onChange={(event) =>
                  setNewPassword(event.target.value)
                }
                placeholder="Введіть новий пароль"
                autoComplete="new-password"
                minLength={8}
                required
                disabled={isBusy}
              />
            </label>

            <label className={styles.field}>
              Підтвердження нового пароля

              <input
                type="password"
                value={confirmPassword}
                onChange={(event) =>
                  setConfirmPassword(event.target.value)
                }
                placeholder="Повторіть новий пароль"
                autoComplete="new-password"
                required
                disabled={isBusy}
              />
            </label>

            {passwordMessage && (
              <p
                className={styles[passwordMessage.type]}
                role={
                  passwordMessage.type === "error"
                    ? "alert"
                    : "status"
                }
              >
                {passwordMessage.text}
              </p>
            )}

            <div className={styles.actions}>
              <button
                type="submit"
                className={styles.primaryButton}
                disabled={isBusy}
              >
                {isChangingPassword
                  ? "Збереження..."
                  : "Змінити пароль"}
              </button>
            </div>
          </form>
        </section>

        <section
          className={`${styles.card} ${styles.dangerCard}`}
        >
          <h2>Деактивація акаунта</h2>

          <p className={styles.description}>
            Після деактивації ви більше не зможете
            користуватися цим акаунтом.
          </p>

          <div className={styles.actions}>
            <button
              type="button"
              className={styles.dangerButton}
              disabled={isBusy}
              onClick={() => {
                setDeleteMessage(null);
                dialogRef.current?.showModal();
              }}
            >
              Деактивувати акаунт
            </button>
          </div>
        </section>

        <dialog
          ref={dialogRef}
          className={styles.dialog}
          aria-labelledby="deactivate-title"
          onCancel={(event) => {
            if (isDeleting) {
              event.preventDefault();
            }
          }}
        >
          <h2 id="deactivate-title">
            Деактивувати акаунт?
          </h2>

          <p className={styles.description}>
            Ви впевнені, що хочете деактивувати
            свій акаунт?
          </p>

          {deleteMessage && (
            <p className={styles.error} role="alert">
              {deleteMessage.text}
            </p>
          )}

          <div className={styles.actions}>
            <button
              type="button"
              className={styles.cancelButton}
              disabled={isDeleting}
              onClick={() => dialogRef.current?.close()}
            >
              Скасувати
            </button>

            <button
              type="button"
              className={styles.dangerButton}
              disabled={isDeleting}
              onClick={handleDeactivate}
            >
              {isDeleting
                ? "Деактивація..."
                : "Підтвердити"}
            </button>
          </div>
        </dialog>
      </main>
    </div>
  );
}
