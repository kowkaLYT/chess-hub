import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { getRedirectTarget } from "../utils/redirect";
import { PageLoader } from "./PageLoader/PageLoader";

/** Сторінки лише для гостей (/login, /register): авторизованих перенаправляє далі. */
export function GuestRoute() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return <PageLoader />;
  }

  if (status === "authenticated") {
    return <Navigate to={getRedirectTarget(location.state)} replace />;
  }

  return <Outlet />;
}
