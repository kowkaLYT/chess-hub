import { Navigate, useParams } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { Game } from "../online/Game";
import { tokenStorage } from "../utils/tokenStorage";

export default function GamePage() {
  const { gameId } = useParams<{ gameId: string }>();
  const { user } = useAuth();
  const token = tokenStorage.getAccessToken();

  if (!user || !token) {
    return <Navigate to="/login" replace />;
  }

  if (!gameId) {
    return <Navigate to="/lobby" replace />;
  }

  return (
    <Game
      key={gameId}
      id={gameId}
      player={user}
      token={token}
    />
  );
}
