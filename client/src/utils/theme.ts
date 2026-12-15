export type Theme = "light" | "dark";

/** Ключ localStorage; той самий читає inline-скрипт в index.html. */
export const THEME_STORAGE_KEY = "chess-hub.theme";

const systemDarkQuery = () => window.matchMedia("(prefers-color-scheme: dark)");

/** Явний вибір користувача або null, якщо тема має йти за системою. */
export function getStoredTheme(): Theme | null {
  try {
    const value = localStorage.getItem(THEME_STORAGE_KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    return null;
  }
}

export function getSystemTheme(): Theme {
  return systemDarkQuery().matches ? "dark" : "light";
}

export function getActiveTheme(): Theme {
  return getStoredTheme() ?? getSystemTheme();
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
}

export function storeTheme(theme: Theme) {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // Приватний режим тощо: тема діятиме до перезавантаження
  }
}

/** Підписка на зміну системної теми (діє, поки користувач не обрав тему сам). */
export function onSystemThemeChange(listener: (theme: Theme) => void) {
  const query = systemDarkQuery();
  const handler = (event: MediaQueryListEvent) =>
    listener(event.matches ? "dark" : "light");
  query.addEventListener("change", handler);
  return () => query.removeEventListener("change", handler);
}
