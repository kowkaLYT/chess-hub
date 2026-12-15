import { useCallback, useEffect, useState } from "react";
import {
  applyTheme,
  getActiveTheme,
  getStoredTheme,
  onSystemThemeChange,
  storeTheme,
} from "../utils/theme";
import type { Theme } from "../utils/theme";

/** Поточна тема (світла/темна) та її перемикач. Вибір зберігається в localStorage. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(getActiveTheme);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  // Поки користувач не обрав тему сам, слідуємо за системною
  useEffect(
    () =>
      onSystemThemeChange((systemTheme) => {
        if (!getStoredTheme()) {
          setTheme(systemTheme);
        }
      }),
    [],
  );

  const toggleTheme = useCallback(() => {
    setTheme((current) => {
      const next: Theme = current === "dark" ? "light" : "dark";
      storeTheme(next);
      return next;
    });
  }, []);

  return { theme, toggleTheme };
}
