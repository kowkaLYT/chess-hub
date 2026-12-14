import { useParams } from "react-router-dom";
import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";

/** Публічний профіль: /users/:userId або /u/:username. */
export default function UserProfilePage() {
  const { userId, username } = useParams<{
    userId?: string;
    username?: string;
  }>();
  return (
    <PagePlaceholder title="Профіль гравця">
      <p>{username ? `@${username}` : `ID: ${userId}`}</p>
    </PagePlaceholder>
  );
}
