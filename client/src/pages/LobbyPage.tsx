import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { Lobby } from "../online/Lobby";

export default function LobbyPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  return (
    <Lobby
      user={user ?? undefined}
      signIn={() => {
        void navigate("/login");
      }}
    />
  );
}
