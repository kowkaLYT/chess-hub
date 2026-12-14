import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client";
import { FormField } from "../components/FormField/FormField";
import { useAuth } from "../hooks/useAuth";
import { getRedirectTarget } from "../utils/redirect";
import styles from "./AuthPage.module.css";

interface LoginErrors {
  identifier?: string;
  password?: string;
}

function validate(identifier: string, password: string): LoginErrors {
  const errors: LoginErrors = {};
  if (!identifier.trim()) {
    errors.identifier = "Вкажіть email або ім'я користувача.";
  } else if (identifier.trim().length < 3) {
    errors.identifier = "Щонайменше 3 символи.";
  }
  if (!password) {
    errors.password = "Вкажіть пароль.";
  }
  return errors;
}

function getLoginErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    switch (error.status) {
      case 401:
        return "Невірний логін або пароль.";
      case 403:
        return "Акаунт деактивовано. Зверніться до адміністратора.";
      case 422:
        return "Перевірте правильність введених даних.";
      case 0:
        return "Сервер недоступний. Спробуйте пізніше.";
      default:
        return error.message;
    }
  }
  return "Не вдалося увійти. Спробуйте ще раз.";
}

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<LoginErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nextErrors = validate(identifier, password);
    setErrors(nextErrors);
    setFormError(null);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await login({ identifier: identifier.trim(), password });
      navigate(getRedirectTarget(location.state), { replace: true });
    } catch (error) {
      setFormError(getLoginErrorMessage(error));
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.heading}>
          <p className={styles.eyebrow}>Chess Hub</p>
          <h1>Вхід</h1>
          <p className={styles.subtitle}>
            Увійдіть, щоб грати онлайн та бачити свою статистику.
          </p>
        </div>

        <form className={styles.form} onSubmit={handleSubmit} noValidate>
          {formError && (
            <div className={styles.alert} role="alert">
              {formError}
            </div>
          )}

          <FormField
            id="identifier"
            label="Email або ім'я користувача"
            autoComplete="username"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            error={errors.identifier}
            autoFocus
          />
          <FormField
            id="password"
            type="password"
            label="Пароль"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
          />

          <button type="submit" className={styles.submit} disabled={submitting}>
            <span>{submitting ? "Вхід…" : "Увійти"}</span>
            <span aria-hidden="true">→</span>
          </button>
        </form>

        <p className={styles.footer}>
          Немає акаунту?{" "}
          <Link to="/register" state={location.state}>
            Зареєструватися
          </Link>
        </p>
      </div>
    </div>
  );
}
