import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";
import { useAuth } from "../hooks/useAuth";

export default function ProfilePage() {
  const { user } = useAuth();
  return (
    <PagePlaceholder title="Мій профіль">
      {user && (
        <p>
          {user.username} · {user.email}
        </p>
      )}
    </PagePlaceholder>
  );
}
