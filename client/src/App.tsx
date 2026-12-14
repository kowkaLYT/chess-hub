import { Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout/AppLayout";
import { GuestRoute } from "./components/GuestRoute";
import { ProtectedRoute } from "./components/ProtectedRoute";
import GamePage from "./pages/GamePage";
import HomePage from "./pages/HomePage";
import JoinPage from "./pages/JoinPage";
import LobbyPage from "./pages/LobbyPage";
import LocalGamePage from "./pages/LocalGamePage";
import LoginPage from "./pages/LoginPage";
import NotFoundPage from "./pages/NotFoundPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import UserProfilePage from "./pages/UserProfilePage";

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<HomePage />} />
        <Route path="local" element={<LocalGamePage />} />
        <Route path="users/:userId" element={<UserProfilePage />} />
        <Route path="u/:username" element={<UserProfilePage />} />

        <Route element={<GuestRoute />}>
          <Route path="login" element={<LoginPage />} />
          <Route path="register" element={<RegisterPage />} />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route path="lobby" element={<LobbyPage />} />
          <Route path="join/:inviteCode" element={<JoinPage />} />
          <Route path="game/:gameId" element={<GamePage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}

export default App;
