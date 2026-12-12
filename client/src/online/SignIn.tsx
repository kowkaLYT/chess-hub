import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { X } from "lucide-react";
import { authenticate, messageOf } from "./api";
import s from "./Online.module.css";

export function SignIn({ close }: { close?: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [register, toggle] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const el = dialog.current;
    el?.showModal();
    return () => el?.close();
  }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    const name = String(data.get("name")).trim(),
      password = String(data.get("password"));
    setBusy(true);
    try {
      await authenticate(
        register
          ? {
              username: name,
              email: String(data.get("email")).trim(),
              password,
            }
          : { identifier: name, password },
      );
      close?.();
    } catch (e) {
      setError(messageOf(e));
      setBusy(false);
    }
  }
  const form = (
    <form className={s.form} onSubmit={submit}>
      <h2>{register ? "Реєстрація" : "Вхід до Chess Hub"}</h2>
      <label>
        {register ? "Ім’я гравця" : "Ім’я або пошта"}
        <input
          name="name"
          required
          autoComplete="username"
          placeholder={register ? "Латиниця, 3–32 символи" : "Ім’я або email"}
        />
      </label>
      {register && (
        <label>
          Електронна пошта
          <input name="email" type="email" required autoComplete="email" />
        </label>
      )}
      <label>
        Пароль
        <input
          name="password"
          type="password"
          required
          minLength={register ? 8 : 1}
          autoComplete={register ? "new-password" : "current-password"}
          placeholder={register ? "Від 8 символів, літера та цифра" : ""}
        />
      </label>
      {error && <p role="alert">{error}</p>}
      <button className={s.primary} disabled={busy}>
        {register ? "Зареєструватися" : "Увійти"}
      </button>
      <button
        type="button"
        onClick={() => {
          toggle(!register);
          setError("");
        }}
      >
        {register ? "Уже є акаунт? Увійти" : "Створити акаунт"}
      </button>
      {!close && <Link to="/lobby">До лобі</Link>}
    </form>
  );
  return close ? (
    <dialog className={s.dialog} ref={dialog} onCancel={close}>
      <button className={s.close} aria-label="Закрити" onClick={close}>
        <X size={20} />
      </button>
      {form}
    </dialog>
  ) : (
    <section className={s.center}>{form}</section>
  );
}
