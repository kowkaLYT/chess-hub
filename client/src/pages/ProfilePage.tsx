import { useNavigate } from "react-router-dom";
import { usersApi } from "../api/users";
import { useAuth } from "../hooks/useAuth";
import Profile from "./Profile/ProfilePage";

export default function ProfilePage() {
  const { refreshUser, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <Profile
      api={usersApi}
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
