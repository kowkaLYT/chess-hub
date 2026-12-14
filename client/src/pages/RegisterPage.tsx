import { useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client";
import { FormField } from "../components/FormField/FormField";
import { useAuth } from "../hooks/useAuth";
import { getRedirectTarget } from "../utils/redirect";
import {
  validateEmail,
  validatePassword,
  validatePasswordConfirm,
  validateUsername,
} from "../utils/validation";
import styles from "./AuthPage.module.css";

interface RegisterForm {
  username: string;
  email: string;
  password: string;
  passwordConfirm: string;
}

type RegisterErrors = Partial<Record<keyof RegisterForm, string>>;

const EMPTY_FORM: RegisterForm = {
  username: "",
  email: "",
  password: "",
  passwordConfirm: "",
};

function validate(form: RegisterForm): RegisterErrors {
  const errors: RegisterErrors = {};
  const checks: [keyof RegisterForm, string | null][] = [
    ["username", validateUsername(form.username)],
    ["email", validateEmail(form.email)],
    ["password", validatePassword(form.password)],
    [
      "passwordConfirm",
      validatePasswordConfirm(form.password, form.passwordConfirm),
    ],
  ];
  for (const [field, message] of checks) {
    if (message) errors[field] = message;
  }
  return errors;
}

/** Розкладає помилку API на помилки полів та загальне повідомлення. */
function mapApiError(error: unknown): {
  fieldErrors: RegisterErrors;
  formError: string | null;
} {
  if (!(error instanceof ApiError)) {
    return { fieldErrors: {}, formError: "Не вдалося зареєструватися." };
  }

  if (error.status === 409) {
    // Бекенд повертає окремі повідомлення для зайнятого email та username
    const field: keyof RegisterForm = /email/i.test(error.message)
      ? "email"
      : "username";
    return { fieldErrors: { [field]: error.message }, formError: null };
  }

  if (error.status === 422) {
    const fieldErrors: RegisterErrors = {};
    for (const field of ["username", "email", "password"] as const) {
      if (error.fieldErrors[field])
        fieldErrors[field] = error.fieldErrors[field];
    }
    const hasFieldErrors = Object.keys(fieldErrors).length > 0;
    return {
      fieldErrors,
      formError: hasFieldErrors ? null : error.message,
    };
  }

  if (error.status === 0) {
    return {
      fieldErrors: {},
      formError: "Сервер недоступний. Спробуйте пізніше.",
    };
  }

  return { fieldErrors: {}, formError: error.message };
}

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [form, setForm] = useState<RegisterForm>(EMPTY_FORM);
  const [errors, setErrors] = useState<RegisterErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const updateField =
    (field: keyof RegisterForm) => (event: ChangeEvent<HTMLInputElement>) => {
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [field]: value }));
      // Прибираємо помилку поля, щойно користувач почав її виправляти
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nextErrors = validate(form);
    setErrors(nextErrors);
    setFormError(null);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await register({
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      navigate(getRedirectTarget(location.state), { replace: true });
    } catch (error) {
      const mapped = mapApiError(error);
      setErrors(mapped.fieldErrors);
      setFormError(mapped.formError);
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.heading}>
          <p className={styles.eyebrow}>Chess Hub</p>
          <h1>Реєстрація</h1>
          <p className={styles.subtitle}>
            Створіть акаунт, щоб грати з іншими гравцями.
          </p>
        </div>

        <form className={styles.form} onSubmit={handleSubmit} noValidate>
          {formError && (
            <div className={styles.alert} role="alert">
              {formError}
            </div>
          )}

          <FormField
            id="username"
            label="Ім'я користувача"
            autoComplete="username"
            maxLength={32}
            value={form.username}
            onChange={updateField("username")}
            error={errors.username}
            hint="3–32 символи: латинські літери, цифри, «_» або «-»."
            autoFocus
          />
          <FormField
            id="email"
            type="email"
            label="Email"
            autoComplete="email"
            value={form.email}
            onChange={updateField("email")}
            error={errors.email}
          />
          <FormField
            id="password"
            type="password"
            label="Пароль"
            autoComplete="new-password"
            maxLength={128}
            value={form.password}
            onChange={updateField("password")}
            error={errors.password}
            hint="8–128 символів, щонайменше одна літера та одна цифра."
          />
          <FormField
            id="passwordConfirm"
            type="password"
            label="Підтвердження пароля"
            autoComplete="new-password"
            maxLength={128}
            value={form.passwordConfirm}
            onChange={updateField("passwordConfirm")}
            error={errors.passwordConfirm}
          />

          <button type="submit" className={styles.submit} disabled={submitting}>
            <span>{submitting ? "Реєстрація…" : "Зареєструватися"}</span>
            <span aria-hidden="true">→</span>
          </button>
        </form>

        <p className={styles.footer}>
          Вже маєте акаунт?{" "}
          <Link to="/login" state={location.state}>
            Увійти
          </Link>
        </p>
      </div>
    </div>
  );
}
