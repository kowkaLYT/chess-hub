import { useEffect, useState } from "react";
import {
  Navigate,
  useNavigate,
  useParams,
} from "react-router-dom";
import { usersApi } from "../api/users";
import { useAuth } from "../hooks/useAuth";
import Profile from "./Profile/ProfilePage";

function UsernameProfile({ username }: { username: string }) {
  const [userId, setUserId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadUser() {
      try {
        const user = await usersApi.getUserByUsername(username);

        if (active) {
          setUserId(user.id);
        }
      } catch {
        if (active) {
          setError("Не вдалося знайти користувача.");
        }
      }
    }

    void loadUser();

    return () => {
      active = false;
    };
  }, [username]);

  if (error) {
    return <p role="alert">{error}</p>;
  }

  if (userId) {
    return <Navigate to={`/users/${userId}`} replace />;
  }

  return <p role="status">Завантаження профілю...</p>;
}

export default function UserProfilePage() {
  const { userId, username } = useParams();
  const { refreshUser, logout } = useAuth();
  const navigate = useNavigate();

  if (username) {
    return (
      <UsernameProfile key={username} username={username} />
    );
  }

  if (!userId) {
    return <Navigate to="/" replace />;
  }

  return (
    <Profile
      api={usersApi}
      userId={userId}
      refreshUser={async () => {
        await refreshUser();
      }}
      logout={logout}
      onDeactivated={() => {
        void navigate("/", { replace: true });
      }}
    />
  );
}