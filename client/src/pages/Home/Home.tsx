import styles from "./Home.module.css";

interface HomeProps {
  isAuthenticated?: boolean;
}

export default function Home({
  isAuthenticated = false,
}: HomeProps) {
  const profilePath = isAuthenticated ? "/profile" : "/login";

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.headerContent}>
          <a href="/" className={styles.brand}>
            <span className={styles.logo}>♞</span>
            Chess Hub
          </a>

          <a href={profilePath} className={styles.loginButton}>
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              aria-hidden="true"
            >
              <circle cx="12" cy="8" r="4" />
              <path d="M4 21v-2a8 8 0 0 1 16 0v2" />
            </svg>

            {isAuthenticated ? "Профіль" : "Увійти"}
          </a>
        </div>
      </header>

      <main className={styles.container}>
        <div className={styles.heading}>
          <span className={styles.label}>CHESS HUB</span>
          <h1>Головна</h1>
        </div>

        <section
          className={styles.cards}
          aria-label="Режими гри"
        >
          <a href="/local" className={styles.card}>
            <div className={styles.illustration}>
              <div className={styles.chessboard} />

              <span
                className={styles.localKnight}
                aria-hidden="true"
              >
                ♞
              </span>

              <span
                className={styles.localRook}
                aria-hidden="true"
              >
                ♜
              </span>
            </div>

            <div className={styles.cardContent}>
              <h2>Локальна гра</h2>
              <p>Два гравці на одному пристрої.</p>

              <span className={styles.cardButton}>
                Грати локально
                <span aria-hidden="true">→</span>
              </span>
            </div>
          </a>

          <a href="/lobby" className={styles.card}>
            <div className={styles.illustration}>
              <svg
                className={styles.globe}
                viewBox="0 0 200 200"
                fill="none"
                aria-hidden="true"
              >
                <circle cx="100" cy="100" r="85" />
                <ellipse
                  cx="100"
                  cy="100"
                  rx="42"
                  ry="85"
                />
                <path d="M15 100H185" />
                <path d="M30 55H170" />
                <path d="M30 145H170" />
              </svg>

              <span
                className={styles.onlineKnight}
                aria-hidden="true"
              >
                ♞
              </span>

              <span
                className={styles.star}
                aria-hidden="true"
              >
                ✦
              </span>

              <span
                className={styles.smallStar}
                aria-hidden="true"
              >
                ✦
              </span>
            </div>

            <div className={styles.cardContent}>
              <h2>Онлайн-гра</h2>
              <p>Партії з іншими гравцями.</p>

              <span className={styles.cardButton}>
                Перейти до лобі
                <span aria-hidden="true">→</span>
              </span>
            </div>
          </a>
        </section>

        <a href={profilePath} className={styles.profileCard}>
          <div className={styles.profileIcon}>
            <svg
              width="28"
              height="28"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.6"
              aria-hidden="true"
            >
              <circle cx="12" cy="8" r="4" />
              <path d="M4 21v-2a8 8 0 0 1 16 0v2" />
            </svg>
          </div>

          <div className={styles.profileContent}>
            <h2>Мій профіль</h2>
            <p>Статистика, історія партій та налаштування.</p>
          </div>

          <span className={styles.arrow} aria-hidden="true">
            →
          </span>
        </a>
      </main>
    </div>
  );
}
