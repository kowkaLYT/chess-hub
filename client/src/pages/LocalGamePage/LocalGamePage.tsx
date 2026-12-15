import { useRef, useState } from "react";
import { Chess } from "chess.js";
import {
  ChessBoard,
  type BoardMove,
  type PieceColor,
} from "../../components/ChessBoard/ChessBoard";
import { MoveList } from "../../components/MoveList/MoveList";
import {
  GameResultModal,
  type GameOutcome,
  type GameResultReason,
} from "../../components/GameResultModal/GameResultModal";
import styles from "./LocalGamePage.module.css";

const INITIAL_FEN = new Chess().fen();

interface GameResult {
  outcome: GameOutcome;
  reason: GameResultReason;
}

function detectGameResult(game: Chess): GameResult | null {
  if (game.isCheckmate()) {
    return {
      outcome: game.turn() === "w" ? "black" : "white",
      reason: "checkmate",
    };
  }
  if (game.isStalemate()) {
    return { outcome: "draw", reason: "stalemate" };
  }
  if (game.isInsufficientMaterial()) {
    return { outcome: "draw", reason: "insufficient_material" };
  }
  if (game.isThreefoldRepetition()) {
    return { outcome: "draw", reason: "threefold_repetition" };
  }
  if (game.isDraw()) {
    return { outcome: "draw", reason: "fifty_move_rule" };
  }
  return null;
}

function getTurnFromFen(fen: string): "w" | "b" {
  const parts = fen.split(" ");
  return parts[1] === "b" ? "b" : "w";
}

export function LocalGamePage() {
  const gameRef = useRef(new Chess());
  const [fen, setFen] = useState<string>(INITIAL_FEN);
  const [isCheck, setIsCheck] = useState<boolean>(false);
  const [movesSan, setMovesSan] = useState<string[]>([]);
  const [lastMove, setLastMove] = useState<{ from: string; to: string } | null>(
    null,
  );
  const [orientation, setOrientation] = useState<PieceColor>("white");
  const [result, setResult] = useState<GameResult | null>(null);
  const [showModal, setShowModal] = useState(false);

  const syncState = () => {
    const game = gameRef.current;
    const history = game.history({ verbose: true });
    const latest = history[history.length - 1];

    setFen(game.fen());
    setIsCheck(game.inCheck());
    setMovesSan(game.history());
    setLastMove(latest ? { from: latest.from, to: latest.to } : null);

    const detected = detectGameResult(game);
    setResult(detected);
    setShowModal(Boolean(detected));
  };

  const handleMove = (move: BoardMove) => {
    try {
      const made = gameRef.current.move({
        from: move.from,
        to: move.to,
        promotion: move.promotion,
      });
      if (made) {
        syncState();
      }
    } catch {
      // нелегальный ход игнорируется
    }
  };

  const handleUndo = () => {
    gameRef.current.undo();
    syncState();
  };

  const handleNewGame = () => {
    gameRef.current.reset();
    syncState();
  };

  const handleFlip = () => {
    setOrientation((prev) => (prev === "white" ? "black" : "white"));
  };

  const turnLabel = getTurnFromFen(fen) === "w" ? "Хід білих" : "Хід чорних";

  return (
    <div className={styles.page}>
      <div className={styles.layout}>
        <ChessBoard
          fen={fen}
          orientation={orientation}
          playableColor={result ? "none" : "both"}
          lastMove={lastMove}
          isCheck={isCheck}
          onMove={handleMove}
        />

        <aside className={styles.sidebar}>
          <div className={styles.turnBadge}>{turnLabel}</div>

          <div className={styles.controls}>
            <button
              type="button"
              className={styles.button}
              onClick={handleFlip}
            >
              Перевернути дошку
            </button>
            <button
              type="button"
              className={styles.button}
              onClick={handleUndo}
              disabled={movesSan.length === 0}
            >
              Скасувати хід
            </button>
            <button
              type="button"
              className={styles.button}
              onClick={handleNewGame}
            >
              Нова партія
            </button>
          </div>

          <MoveList movesSan={movesSan} />
        </aside>
      </div>

      {result && showModal && (
        <GameResultModal
          outcome={result.outcome}
          reason={result.reason}
          onNewGame={handleNewGame}
          onClose={() => setShowModal(false)}
        />
      )}
    </div>
  );
}
