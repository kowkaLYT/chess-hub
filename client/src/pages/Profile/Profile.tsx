import UserStatsCard from "../../components/UserStatsCard/UserStatsCard";
import GameHistoryList from "../../components/GameHistoryList/GameHistoryList";

import type {
  UserPublicResponse,
  UserMeResponse,
  UserStatsResponse,
  PaginatedGameHistoryResponse,
} from "../../types/users";

import styles from "./Profile.module.css";

interface ProfileProps {
  user: UserPublicResponse | UserMeResponse | null;
  stats: UserStatsResponse | null;
  history: PaginatedGameHistoryResponse | null;
  isOwnProfile?: boolean;
  isLoading?: boolean;
  isHistoryLoading?: boolean;
  error?: string | null;
  onPageChange: (offset: number) => void;
  onSettingsClick?: () => void;
}

export default function Profile({
  user,
  stats,
  history,
  isOwnProfile = false,
  isLoading = false,
  isHistoryLoading = false,
  error = null,
  onPageChange,
  onSettingsClick,
}: ProfileProps) {
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.headerContent}>
          <a href="/" className={styles.logo}>
            <span aria-hidden="true">♞</span>
            CHESS HUB
          </a>

          <a href="/" className={styles.homeLink}>
            Головна
          </a>
        </div>
      </header>

      <main className={styles.container}>
        <h1 className={styles.title}>
          {isOwnProfile ? "Мій профіль" : "Профіль гравця"}
        </h1>

        {isLoading ? (
          <div className={styles.message} role="status">
            Завантаження профілю...
          </div>
        ) : error || !user ? (
          <div className={styles.message} role="alert">
            <h2>Не вдалося відкрити профіль</h2>
            <p>{error ?? "Користувача не знайдено."}</p>
            <a href="/" className={styles.returnLink}>
              Повернутися на головну
            </a>
          </div>
        ) : (
          <>
            <section className={styles.userCard}>
              <div className={styles.userInfo}>
                <div
                  className={styles.avatar}
                  aria-hidden="true"
                >
                  {user.username.charAt(0).toUpperCase()}
                </div>

                <div className={styles.userDetails}>
                  <h2>{user.username}</h2>

                  {isOwnProfile && "email" in user && (
                    <p className={styles.email}>
                      {user.email}
                    </p>
                  )}

                  <p className={styles.date}>
                    На платформі з{" "}
                    {new Date(
                      user.created_at,
                    ).toLocaleDateString("uk-UA")}
                  </p>
                </div>
              </div>

              {isOwnProfile && (
                <button
                  type="button"
                  className={styles.settingsButton}
                  onClick={onSettingsClick}
                  disabled={!onSettingsClick}
                >
                  <span aria-hidden="true">⚙</span>
                  Налаштування
                </button>
              )}
            </section>

            {stats && <UserStatsCard stats={stats} />}

            {history && (
              <GameHistoryList
                history={history}
                onPageChange={onPageChange}
                isLoading={isHistoryLoading}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}