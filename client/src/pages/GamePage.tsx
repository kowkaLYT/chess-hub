import { useParams } from "react-router-dom";
import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";

export default function GamePage() {
  const { gameId } = useParams<{ gameId: string }>();
  return (
    <PagePlaceholder title="Онлайн-партія">
      <p>ID партії: {gameId}</p>
    </PagePlaceholder>
  );
}
