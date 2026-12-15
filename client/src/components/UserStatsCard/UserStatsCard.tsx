import type { UserStatsResponse } from "../../types/users";
import styles from "./UserStatsCard.module.css";

interface UserStatsCardProps {
  stats: UserStatsResponse;
}

export default function UserStatsCard({
  stats,
}: UserStatsCardProps) {
  const total = stats.total_games;

  const getPercentage = (value: number) => {
    return total > 0 ? (value / total) * 100 : 0;
  };

  const winsPercent = getPercentage(stats.wins);
  const lossesPercent = getPercentage(stats.losses);
  const drawsPercent = getPercentage(stats.draws);

  return (
    <section className={styles.card}>
      <h2 className={styles.title}>Статистика партій</h2>

      <div className={styles.grid}>
        <div className={`${styles.item} ${styles.total}`}>
          <span>Усього партій</span>
          <strong>{total}</strong>
        </div>

        <div className={`${styles.item} ${styles.wins}`}>
          <span>Перемоги</span>
          <strong>{stats.wins}</strong>
        </div>

        <div className={`${styles.item} ${styles.losses}`}>
          <span>Поразки</span>
          <strong>{stats.losses}</strong>
        </div>

        <div className={`${styles.item} ${styles.draws}`}>
          <span>Нічиї</span>
          <strong>{stats.draws}</strong>
        </div>
      </div>

      <div className={styles.rate}>
        <span>Відсоток перемог</span>
        <strong>{stats.win_rate.toFixed(1)}%</strong>
      </div>

      <div
        className={styles.progress}
        role="img"
        aria-label={`Перемоги: ${winsPercent.toFixed(1)}%, поразки: ${lossesPercent.toFixed(1)}%, нічиї: ${drawsPercent.toFixed(1)}%`}
      >
        <div
          className={styles.winBar}
          style={{ width: `${winsPercent}%` }}
        />

        <div
          className={styles.lossBar}
          style={{ width: `${lossesPercent}%` }}
        />

        <div
          className={styles.drawBar}
          style={{ width: `${drawsPercent}%` }}
        />
      </div>

      <div className={styles.legend}>
        <span>
          <i className={styles.winBar} />
          Перемоги — {winsPercent.toFixed(1)}%
        </span>

        <span>
          <i className={styles.lossBar} />
          Поразки — {lossesPercent.toFixed(1)}%
        </span>

        <span>
          <i className={styles.drawBar} />
          Нічиї — {drawsPercent.toFixed(1)}%
        </span>
      </div>

      {total === 0 && (
        <p className={styles.empty}>
          Ви ще не зіграли жодної партії.
        </p>
      )}
    </section>
  );
}
