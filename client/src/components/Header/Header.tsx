import { useState } from "react";
import { Moon, Sun } from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";
import { useTheme } from "../../hooks/useTheme";
import styles from "./Header.module.css";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? `${styles.navLink} ${styles.active}` : styles.navLink;

function UserIcon() {
  return (
    <svg
      className={styles.icon}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="8" r="4" />
      <path d="M4.5 20a7.5 7.5 0 0 1 15 0" />
    </svg>
  );
}

function LogoutIcon() {
  return (
    <svg
      className={styles.icon}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3" />
      <path d="M10 17l-5-5 5-5M5 12h11" />
    </svg>
  );
}

function ThemeToggle({
  theme,
  onToggle,
  className,
}: {
  theme: "light" | "dark";
  onToggle: () => void;
  className: string;
}) {
  const isDark = theme === "dark";
  const label = isDark ? "Увімкнути світлу тему" : "Увімкнути темну тему";
  return (
    <button
      type="button"
      className={`${styles.themeToggle} ${className}`}
      onClick={onToggle}
      aria-label={label}
      title={label}
    >
      {isDark ? (
        <Sun className={styles.icon} aria-hidden="true" />
      ) : (
        <Moon className={styles.icon} aria-hidden="true" />
      )}
    </button>
  );
}

export function Header() {
  const { user, status, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [menuPath, setMenuPath] = useState(location.pathname);

  // Закриваємо мобільне меню після переходу на іншу сторінку
  if (menuPath !== location.pathname) {
    setMenuPath(location.pathname);
    setMenuOpen(false);
  }

  const handleLogout = async () => {
    // Спершу йдемо на публічну сторінку, інакше ProtectedRoute
    // перенаправить на /login, щойно стан користувача очиститься
    navigate("/", { replace: true });
    await logout();
  };

  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <div className={styles.bar}>
          <Link to="/" className={styles.logo}>
            <span className={styles.logoMark} aria-hidden="true">
              ♞
            </span>
            Chess Hub
          </Link>

          <div className={styles.barActions}>
            <ThemeToggle
              theme={theme}
              onToggle={toggleTheme}
              className={styles.mobileOnly}
            />
            <button
              type="button"
              className={styles.menuToggle}
              aria-label="Меню"
              aria-expanded={menuOpen}
              aria-controls="main-nav"
              onClick={() => setMenuOpen((open) => !open)}
            >
              {menuOpen ? "✕" : "☰"}
            </button>
          </div>
        </div>

        <div
          id="main-nav"
          className={`${styles.menu} ${menuOpen ? styles.menuOpen : ""}`}
        >
          <nav className={styles.nav} aria-label="Основна навігація">
            <NavLink to="/" end className={navLinkClass}>
              Головна
            </NavLink>
            <NavLink to="/local" className={navLinkClass}>
              Локальна гра
            </NavLink>
            <NavLink to="/lobby" className={navLinkClass}>
              Лобі
            </NavLink>
            {user && (
              <NavLink to="/profile" className={navLinkClass}>
                Профіль
              </NavLink>
            )}
          </nav>

          <div className={styles.account}>
            {status === "loading" ? null : user ? (
              <>
                <Link to="/profile" className={styles.user}>
                  <span className={styles.avatar} aria-hidden="true">
                    {user.username.charAt(0).toUpperCase()}
                  </span>
                  <span className={styles.username}>{user.username}</span>
                </Link>
                <button
                  type="button"
                  className={styles.mintButton}
                  onClick={handleLogout}
                >
                  <LogoutIcon />
                  Вийти
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className={styles.mintButton}>
                  <UserIcon />
                  Увійти
                </Link>
                <Link to="/register" className={styles.primaryButton}>
                  Реєстрація
                </Link>
              </>
            )}
            <ThemeToggle
              theme={theme}
              onToggle={toggleTheme}
              className={styles.desktopOnly}
            />
          </div>
        </div>
      </div>
    </header>
  );
}
