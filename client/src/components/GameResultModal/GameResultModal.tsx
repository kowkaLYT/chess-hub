import styles from "./GameResultModal.module.css";

export type GameResultReason =
  | "checkmate"
  | "stalemate"
  | "insufficient_material"
  | "fifty_move_rule"
  | "threefold_repetition"
  | "resign"
  | "timeout"
  | "agreement";

export type GameOutcome = "white" | "black" | "draw";

export interface GameResultModalProps {
  outcome: GameOutcome;
  reason: GameResultReason;
  onNewGame?: () => void;
  onClose?: () => void;
}

const OUTCOME_LABELS: Record<GameOutcome, string> = {
  white: "Перемога білих",
  black: "Перемога чорних",
  draw: "Нічия",
};

const REASON_LABELS: Record<GameResultReason, string> = {
  checkmate: "Мат",
  stalemate: "Пат",
  insufficient_material: "Недостатньо матеріалу",
  fifty_move_rule: "Правило 50 ходів",
  threefold_repetition: "Триразове повторення позиції",
  resign: "Здача",
  timeout: "Закінчився час",
  agreement: "Нічия за згодою",
};

export function GameResultModal({
  outcome,
  reason,
  onNewGame,
  onClose,
}: GameResultModalProps) {
  return (
    <div className={styles.overlay}>
      <div className={styles.modal}>
        <h2 className={styles.title}>{OUTCOME_LABELS[outcome]}</h2>
        <p className={styles.reason}>{REASON_LABELS[reason]}</p>
        <div className={styles.actions}>
          {onNewGame && (
            <button
              type="button"
              className={styles.primaryBtn}
              onClick={onNewGame}
            >
              Нова партія
            </button>
          )}
          {onClose && (
            <button
              type="button"
              className={styles.secondaryBtn}
              onClick={onClose}
            >
              Закрити
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
