import { Link } from "react-router-dom";

import type {
  GameOutcome,
  TerminationReason,
  PaginatedGameHistoryResponse,
} from "../../types/users";

import styles from "./GameHistoryList.module.css";

interface GameHistoryListProps {
  history: PaginatedGameHistoryResponse;
  onPageChange: (offset: number) => void;
  isLoading?: boolean;
}

const outcomeLabels: Record<GameOutcome, string> = {
  win: "Перемога",
  loss: "Поразка",
  draw: "Нічия",
};

const reasonLabels: Record<TerminationReason, string> = {
  checkmate: "Мат",
  resign: "Здача",
  timeout: "Вичерпано час",
  stalemate: "Пат",
  insufficient_material: "Недостатньо матеріалу",
  fifty_move_rule: "Правило 50 ходів",
  threefold_repetition: "Триразове повторення позиції",
  agreement: "Нічия за згодою",
};

function formatDate(date: string | null) {
  if (!date) {
    return "—";
  }

  return new Date(date).toLocaleDateString("uk-UA");
}

export default function GameHistoryList({
  history,
  onPageChange,
  isLoading = false,
}: GameHistoryListProps) {
  const { items, total, limit, offset } = history;

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <section className={styles.card} aria-busy={isLoading}>
      <div className={styles.header}>
        <h2>Історія партій</h2>
        <span>Усього: {total}</span>
      </div>

      {isLoading && (
        <p className={styles.empty} role="status">
          Завантаження...
        </p>
      )}

      {!isLoading && items.length === 0 && (
        <div className={styles.empty}>
          <span aria-hidden="true">♞</span>
          <p>Завершених партій поки немає.</p>
        </div>
      )}

      <div className={styles.list}>
        {items.map((game) => (
          <article className={styles.game} key={game.id}>
            <div className={styles.player}>
              <div
                className={styles.piece}
                title={
                  game.player_color === "white"
                    ? "Білі"
                    : "Чорні"
                }
                aria-hidden="true"
              >
                {game.player_color === "white" ? "♙" : "♟"}
              </div>

              <div className={styles.opponent}>
                {game.opponent_id ? (
                  <Link
                    to={`/users/${encodeURIComponent(game.opponent_id)}`}
                  >
                    {game.opponent_username ?? "Гравець"}
                  </Link>
                ) : (
                  <span>Видалений гравець</span>
                )}

                <small>
                  {game.player_color === "white"
                    ? "Білі"
                    : "Чорні"}
                </small>
              </div>
            </div>

            <div className={styles.details}>
              <span>
                {game.termination_reason
                  ? reasonLabels[game.termination_reason] ?? "—"
                  : "—"}
              </span>

              <small>
                {game.time_control ?? "Без обмежень часу"}
              </small>
            </div>

            <div className={styles.result}>
              <span
                className={`${styles.badge} ${
                  game.outcome
                    ? styles[game.outcome]
                    : styles.unknown
                }`}
              >
                {game.outcome
                  ? outcomeLabels[game.outcome]
                  : "Невідомо"}
              </span>

              <time dateTime={game.finished_at ?? undefined}>
                {formatDate(game.finished_at)}
              </time>
            </div>
          </article>
        ))}
      </div>

      {totalPages > 1 && (
        <nav
          className={styles.pagination}
          aria-label="Сторінки історії партій"
        >
          <button
            type="button"
            disabled={offset === 0 || isLoading}
            onClick={() =>
              onPageChange(Math.max(0, offset - limit))
            }
            aria-label="Попередня сторінка"
          >
            ←
          </button>

          <span aria-live="polite">
            {currentPage} / {totalPages}
          </span>

          <button
            type="button"
            disabled={offset + limit >= total || isLoading}
            onClick={() => onPageChange(offset + limit)}
            aria-label="Наступна сторінка"
          >
            →
          </button>
        </nav>
      )}
    </section>
  );
}
