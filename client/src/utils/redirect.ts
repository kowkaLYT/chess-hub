import type { Location } from "react-router-dom";

/** Стан навігації, у якому ProtectedRoute передає цільову сторінку. */
export interface RedirectState {
  from?: Pick<Location, "pathname" | "search" | "hash">;
}

/**
 * Повертає внутрішній шлях, на який треба повернутися після входу.
 * Допускаються лише відносні шляхи застосунку (захист від open redirect).
 */
export function getRedirectTarget(state: unknown, fallback = "/"): string {
  const from = (state as RedirectState | null)?.from;
  if (!from || typeof from.pathname !== "string") {
    return fallback;
  }
  const { pathname } = from;
  if (!pathname.startsWith("/") || pathname.startsWith("//")) {
    return fallback;
  }
  if (pathname === "/login" || pathname === "/register") {
    return fallback;
  }
  return `${pathname}${from.search ?? ""}${from.hash ?? ""}`;
}
