import { useMemo, useState, type CSSProperties } from "react";
import { Chess, type Square } from "chess.js";
import { Chessboard } from "react-chessboard";
import type { Color, Move, Promotion } from "./types";
import s from "./Online.module.css";

const promotions: Record<Promotion, string> = {
  q: "Ферзь",
  r: "Тура",
  b: "Слон",
  n: "Кінь",
};
interface Props {
  fen: string;
  color: Color;
  enabled: boolean;
  lastMove: string | null;
  check: boolean;
  onMove: (move: Move) => void;
}

export function ChessBoard({
  fen,
  color,
  enabled,
  lastMove,
  check,
  onMove,
}: Props) {
  const chess = useMemo(() => new Chess(fen), [fen]);
  const [selected, select] = useState<Square | null>(null);
  const [promoting, promote] = useState<Move | null>(null);
  const highlights: Record<string, CSSProperties> = {};
  if (lastMove) {
    for (const square of [lastMove.slice(0, 2), lastMove.slice(2, 4)])
      highlights[square] = { backgroundColor: "var(--board-last-move)" };
  }
  if (check) {
    const king = chess.findPiece({ type: "k", color: chess.turn() })[0];
    highlights[king] = { backgroundColor: "var(--board-check)" };
  }
  const interactive = enabled && !promoting;
  if (selected && interactive) {
    highlights[selected] = { backgroundColor: "var(--board-selected)" };
    for (const move of chess.moves({ square: selected, verbose: true })) {
      const marker =
        chess.squareColor(move.to) === "dark"
          ? "var(--board-hint-on-dark)"
          : "var(--board-hint-on-light)";
      highlights[move.to] = {
        ...highlights[move.to],
        backgroundImage: move.captured
          ? `radial-gradient(circle, transparent 56%, ${marker} 57%)`
          : `radial-gradient(circle, ${marker} 19%, transparent 20%)`,
      };
    }
  }
  function play(from: Square, to: string) {
    const legal = chess
      .moves({ square: from, verbose: true })
      .find((move) => move.to === to);
    if (!legal) return false;
    select(null);
    const command = { from_square: from, to_square: to };
    if (legal.promotion) promote(command);
    else onMove(command);
    return true;
  }
  return (
    <div className={s.board} aria-label="Шахівниця">
      <Chessboard
        options={{
          position: fen,
          boardOrientation: color,
          allowDragging: interactive,
          allowDrawingArrows: false,
          lightSquareStyle: { backgroundColor: "var(--board-light)" },
          darkSquareStyle: { backgroundColor: "var(--board-dark)" },
          lightSquareNotationStyle: { color: "var(--board-coord-on-light)" },
          darkSquareNotationStyle: { color: "var(--board-coord-on-dark)" },
          squareStyles: highlights,
          canDragPiece: ({ piece }) => piece.pieceType[0] === color[0],
          onSquareClick: ({ square }) => {
            if (!interactive) return;
            if (selected && play(selected, square)) return;
            const target = square as Square;
            select(
              selected !== target && chess.get(target)?.color === chess.turn()
                ? target
                : null,
            );
          },
          onPieceDrop: ({ sourceSquare, targetSquare }) => {
            if (interactive && targetSquare)
              play(sourceSquare as Square, targetSquare);
            // Keep the controlled position until the server confirms the move.
            return false;
          },
        }}
      />
      {promoting && enabled && (
        <div
          className={s.promotion}
          role="group"
          aria-label="Перетворення пішака"
        >
          <strong>Оберіть фігуру</strong>
          {(Object.keys(promotions) as Promotion[]).map((piece) => (
            <button
              key={piece}
              onClick={() => {
                onMove({ ...promoting, promotion: piece });
                promote(null);
              }}
            >
              {promotions[piece]}
            </button>
          ))}
          <button onClick={() => promote(null)}>Скасувати</button>
        </div>
      )}
    </div>
  );
}
