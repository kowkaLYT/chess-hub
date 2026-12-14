import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import type { RedirectState } from "../utils/redirect";
import { PageLoader } from "./PageLoader/PageLoader";

/**
 * Пропускає лише авторизованих користувачів. Інших відправляє на /login,
 * зберігаючи цільовий URL (наприклад /join/:inviteCode) для повернення.
 */
export function ProtectedRoute() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return <PageLoader />;
  }

  if (status === "unauthenticated") {
    const state: RedirectState = {
      from: {
        pathname: location.pathname,
        search: location.search,
        hash: location.hash,
      },
    };
    return <Navigate to="/login" replace state={state} />;
  }

  return <Outlet />;
}
