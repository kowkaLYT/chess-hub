import { useMemo, useRef, useState, type PointerEvent } from "react";
import {
  Chess,
  type Color,
  type Move,
  type PieceSymbol,
  type Square,
} from "chess.js";
import { ChessPieceSvg } from "./pieces";
import styles from "./ChessBoard.module.css";

export type PieceColor = "white" | "black";
export type PlayableColor = "white" | "black" | "both" | "none";
export type PromotionPiece = "q" | "r" | "b" | "n";

export interface BoardMove {
  from: string;
  to: string;
  promotion?: PromotionPiece;
}

export interface ChessBoardProps {
  fen: string;
  orientation: PieceColor;
  playableColor?: PlayableColor;
  lastMove?: { from: string; to: string } | null;
  isCheck?: boolean;
  onMove: (move: BoardMove) => void | Promise<void>;
}

const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"] as const;
const RANKS = ["8", "7", "6", "5", "4", "3", "2", "1"] as const;
const PROMOTION_PIECES: PromotionPiece[] = ["q", "r", "b", "n"];

interface DragState {
  from: Square;
  piece: { color: Color; type: PieceSymbol };
  x: number;
  y: number;
}

export function ChessBoard({
  fen,
  orientation,
  playableColor = "both",
  lastMove = null,
  isCheck,
  onMove,
}: ChessBoardProps) {
  const [selectedSquare, setSelectedSquare] = useState<Square | null>(null);
  const [pendingPromotion, setPendingPromotion] = useState<{
    from: Square;
    to: Square;
    color: Color;
  } | null>(null);
  const [dragState, setDragState] = useState<DragState | null>(null);
  // Клітинка, яку вибрав останній pointerdown (щоб наступний click її не скинув)
  const selectedByPointerRef = useRef<Square | null>(null);

  const game = useMemo(() => {
    try {
      return new Chess(fen);
    } catch {
      return new Chess();
    }
  }, [fen]);

  const turnColor: PieceColor = game.turn() === "w" ? "white" : "black";
  const canInteract = playableColor === "both" || playableColor === turnColor;

  const legalMoves = useMemo<Move[]>(() => {
    if (!selectedSquare || !canInteract) return [];
    return game.moves({ square: selectedSquare, verbose: true });
  }, [game, selectedSquare, canInteract]);

  const legalTargets = useMemo(() => {
    const map = new Map<string, Move[]>();
    for (const move of legalMoves) {
      const existing = map.get(move.to) ?? [];
      existing.push(move);
      map.set(move.to, existing);
    }
    return map;
  }, [legalMoves]);

  const checkedKingSquare = useMemo<string | null>(() => {
    const activeCheck = isCheck ?? game.inCheck();
    if (!activeCheck) return null;

    const currentTurn = game.turn();
    for (const row of game.board()) {
      for (const cell of row) {
        if (cell && cell.type === "k" && cell.color === currentTurn) {
          return cell.square;
        }
      }
    }
    return null;
  }, [game, isCheck]);

  const orderedRanks = orientation === "white" ? RANKS : [...RANKS].reverse();
  const orderedFiles = orientation === "white" ? FILES : [...FILES].reverse();

  const tryExecuteMove = (from: Square, to: Square) => {
    const movesFromSquare = game.moves({ square: from, verbose: true });
    const matching = movesFromSquare.filter((m) => m.to === to);
    if (matching.length === 0) return false;

    const isPromotion = matching.some((m) => Boolean(m.promotion));
    if (isPromotion) {
      setPendingPromotion({ from, to, color: game.turn() });
      setSelectedSquare(null);
      return true;
    }

    setSelectedSquare(null);
    void onMove({ from, to });
    return true;
  };

  const handleSquareClick = (square: Square) => {
    if (!canInteract || pendingPromotion) return;

    // Клік, що завершує натискання, яке щойно вибрало фігуру, не має знімати вибір
    if (selectedByPointerRef.current === square) {
      selectedByPointerRef.current = null;
      return;
    }
    selectedByPointerRef.current = null;

    if (selectedSquare === square) {
      setSelectedSquare(null);
      return;
    }

    if (selectedSquare && legalTargets.has(square)) {
      tryExecuteMove(selectedSquare, square);
      return;
    }

    const piece = game.get(square);
    if (piece && piece.color === game.turn()) {
      setSelectedSquare(square);
    } else {
      setSelectedSquare(null);
    }
  };

  const handlePointerDown = (
    e: PointerEvent<HTMLDivElement>,
    square: Square,
  ) => {
    if (!canInteract || pendingPromotion) return;
    if (e.button !== 0 && e.pointerType === "mouse") return;

    const piece = game.get(square);
    if (!piece || piece.color !== game.turn()) return;

    e.currentTarget.setPointerCapture(e.pointerId);
    selectedByPointerRef.current = selectedSquare === square ? null : square;
    setSelectedSquare(square);
    setDragState({
      from: square,
      piece: { color: piece.color, type: piece.type },
      x: e.clientX,
      y: e.clientY,
    });
  };

  const handlePointerMove = (e: PointerEvent<HTMLDivElement>) => {
    if (!dragState) return;
    setDragState((prev) =>
      prev ? { ...prev, x: e.clientX, y: e.clientY } : null,
    );
  };

  const handlePointerUp = (e: PointerEvent<HTMLDivElement>) => {
    if (!dragState) return;
    const { from } = dragState;
    setDragState(null);

    const elements = document.elementsFromPoint(e.clientX, e.clientY);
    const targetEl = elements.find((el) => el.hasAttribute("data-square")) as
      HTMLElement | undefined;
    const to = targetEl?.dataset.square as Square | undefined;

    if (to && to !== from) {
      tryExecuteMove(from, to);
    }
  };

  const handlePromotionSelect = (promotion: PromotionPiece) => {
    if (!pendingPromotion) return;
    const { from, to } = pendingPromotion;
    setPendingPromotion(null);
    void onMove({ from, to, promotion });
  };

  return (
    <div
      className={styles.boardContainer}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={() => setDragState(null)}
    >
      <div className={styles.board}>
        {orderedRanks.map((rank, rowIndex) =>
          orderedFiles.map((file, colIndex) => {
            const square = `${file}${rank}` as Square;
            const piece = game.get(square);
            // a1 — темна клітинка, h1 — світла
            const isLight = (FILES.indexOf(file) + Number(rank)) % 2 === 0;
            const isLastMove =
              lastMove?.from === square || lastMove?.to === square;
            const isSelected = selectedSquare === square;
            const isKingInCheck = checkedKingSquare === square;
            const isLegalTarget = legalTargets.has(square);
            const isDraggingFromHere = dragState?.from === square;

            const squareClass = [
              styles.square,
              isLight ? styles.light : styles.dark,
              isLastMove ? styles.lastMove : "",
              isSelected ? styles.selected : "",
              isKingInCheck ? styles.inCheck : "",
            ]
              .filter(Boolean)
              .join(" ");

            const coordColor = isLight
              ? styles.coordOnLight
              : styles.coordOnDark;
            const pieceClass = isDraggingFromHere
              ? `${styles.piece} ${styles.hiddenPiece}`
              : styles.piece;

            return (
              <div
                key={square}
                data-square={square}
                className={squareClass}
                onClick={() => handleSquareClick(square)}
                onPointerDown={(e) => handlePointerDown(e, square)}
              >
                {colIndex === 0 && (
                  <span className={`${styles.coordRank} ${coordColor}`}>
                    {rank}
                  </span>
                )}
                {rowIndex === 7 && (
                  <span className={`${styles.coordFile} ${coordColor}`}>
                    {file}
                  </span>
                )}

                {piece && (
                  <ChessPieceSvg
                    color={piece.color}
                    type={piece.type}
                    className={pieceClass}
                  />
                )}

                {isLegalTarget && !piece && (
                  <span className={styles.legalDot} />
                )}
                {isLegalTarget && piece && (
                  <span className={styles.legalCapture} />
                )}
              </div>
            );
          }),
        )}
      </div>

      {dragState && (
        <div
          className={styles.dragGhost}
          style={{ left: dragState.x, top: dragState.y }}
        >
          <ChessPieceSvg
            color={dragState.piece.color}
            type={dragState.piece.type}
          />
        </div>
      )}

      {pendingPromotion && (
        <div
          className={styles.promotionOverlay}
          onClick={() => setPendingPromotion(null)}
        >
          <div
            className={styles.promotionModal}
            onClick={(e) => e.stopPropagation()}
          >
            <p className={styles.promotionTitle}>
              Оберіть фігуру для перетворення
            </p>
            <div className={styles.promotionOptions}>
              {PROMOTION_PIECES.map((promo) => (
                <button
                  key={promo}
                  type="button"
                  className={styles.promotionBtn}
                  onClick={() => handlePromotionSelect(promo)}
                >
                  <ChessPieceSvg color={pendingPromotion.color} type={promo} />
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
