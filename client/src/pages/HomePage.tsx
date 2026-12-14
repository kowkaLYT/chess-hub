import Home from "./Home/Home";
import { useAuth } from "../hooks/useAuth";

export default function HomePage() {
  const { status } = useAuth();

  return <Home isAuthenticated={status === "authenticated"} />;
}
