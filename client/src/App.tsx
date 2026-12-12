import { useState, useSyncExternalStore } from "react";
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useParams,
} from "react-router";
import { LogOut, UserRound } from "lucide-react";
import { currentSession, setSession, subscribe } from "./online/api";
import { Lobby, Join } from "./online/Lobby";
import { Game } from "./online/Game";
import { SignIn } from "./online/SignIn";
import s from "./online/Online.module.css";

function RoomRoute({ invite = false }: { invite?: boolean }) {
  const { gameId, inviteCode } = useParams();
  const session = useSyncExternalStore(subscribe, currentSession);
  if (!session) return <SignIn />;
  if (invite && inviteCode) return <Join key={inviteCode} code={inviteCode} />;
  if (gameId)
    return (
      <Game
        key={gameId}
        id={gameId}
        player={session.user}
        token={session.access_token}
      />
    );
  return <Navigate to="/lobby" replace />;
}

export default function App() {
  const session = useSyncExternalStore(subscribe, currentSession);
  const [login, showLogin] = useState(false);
  return (
    <BrowserRouter>
      <header className={s.header}>
        <div>
          <Link className={s.brand} to="/lobby">
            <img src="/knight.svg" alt="" width="38" height="38" />
            Chess Hub
          </Link>
          {session ? (
            <div className={s.account}>
              <UserRound size={18} />
              <strong>{session.user.username}</strong>
              <button
                title="Вийти"
                aria-label="Вийти"
                onClick={() => setSession(null)}
              >
                <LogOut size={18} />
              </button>
            </div>
          ) : (
            <button className={s.secondary} onClick={() => showLogin(true)}>
              <UserRound size={17} />
              Увійти
            </button>
          )}
        </div>
      </header>
      <main className={s.main}>
        <Routes>
          <Route
            path="/lobby"
            element={
              <Lobby user={session?.user} signIn={() => showLogin(true)} />
            }
          />
          <Route path="/join/:inviteCode" element={<RoomRoute invite />} />
          <Route path="/game/:gameId" element={<RoomRoute />} />
          <Route path="*" element={<Navigate to="/lobby" replace />} />
        </Routes>
      </main>
      {login && !session && <SignIn close={() => showLogin(false)} />}
    </BrowserRouter>
  );
}