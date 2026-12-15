// Клієнтська валідація облікових даних (дзеркалить правила бекенду з docs/api.md)

const USERNAME_PATTERN = /^[A-Za-z0-9_-]+$/;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateUsername(value: string): string | null {
  const username = value.trim();
  if (!username) return "Вкажіть ім'я користувача.";
  if (username.length < 3 || username.length > 32) {
    return "Ім'я користувача має містити від 3 до 32 символів.";
  }
  if (!USERNAME_PATTERN.test(username)) {
    return "Дозволено лише латинські літери, цифри, «_» та «-».";
  }
  return null;
}

export function validateEmail(value: string): string | null {
  const email = value.trim();
  if (!email) return "Вкажіть email.";
  if (email.length > 255 || !EMAIL_PATTERN.test(email)) {
    return "Некоректна адреса email.";
  }
  return null;
}

export function validatePassword(value: string): string | null {
  if (!value) return "Вкажіть пароль.";
  if (value.length < 8 || value.length > 128) {
    return "Пароль має містити від 8 до 128 символів.";
  }
  if (!/\p{L}/u.test(value) || !/\d/.test(value)) {
    return "Пароль має містити щонайменше одну літеру та одну цифру.";
  }
  return null;
}

export function validatePasswordConfirm(
  password: string,
  confirm: string,
): string | null {
  if (!confirm) return "Повторіть пароль.";
  if (password !== confirm) return "Паролі не збігаються.";
  return null;
}
