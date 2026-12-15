import { Navigate, useParams } from "react-router-dom";
import { Join } from "../online/Lobby";

export default function JoinPage() {
  const { inviteCode } = useParams<{ inviteCode: string }>();

  if (!inviteCode) {
    return <Navigate to="/lobby" replace />;
  }

  return <Join key={inviteCode} code={inviteCode} />;
}
