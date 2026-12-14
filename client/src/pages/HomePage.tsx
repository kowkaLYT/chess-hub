import { Link } from "react-router-dom";
import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";
import { useAuth } from "../hooks/useAuth";

export default function HomePage() {
  const { user } = useAuth();
  return (
    <PagePlaceholder title="Chess Hub">
      <p>
        {user ? `Вітаємо, ${user.username}! ` : ""}
        Грайте <Link to="/local">локально</Link> або знайдіть суперника в{" "}
        <Link to="/lobby">лобі</Link>.
      </p>
    </PagePlaceholder>
  );
}
