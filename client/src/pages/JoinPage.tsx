import { useParams } from "react-router-dom";
import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";

export default function JoinPage() {
  const { inviteCode } = useParams<{ inviteCode: string }>();
  return (
    <PagePlaceholder title="Приєднання до партії">
      <p>Код запрошення: {inviteCode}</p>
    </PagePlaceholder>
  );
}
