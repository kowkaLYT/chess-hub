import type { Color, PieceSymbol } from "chess.js";

const PIECE_GLYPHS: Record<Color, Record<PieceSymbol, string>> = {
  w: { k: "♔", q: "♕", r: "♖", b: "♗", n: "♘", p: "♙" },
  b: { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" },
};

interface ChessPieceSvgProps {
  color: Color;
  type: PieceSymbol;
  className?: string;
}

export function ChessPieceSvg({ color, type, className }: ChessPieceSvgProps) {
  const isWhite = color === "w";

  return (
    <svg
      viewBox="0 0 45 45"
      className={className}
      aria-hidden="true"
    >
      <text
        x="22.5"
        y="34"
        textAnchor="middle"
        fontSize="34"
        fill={isWhite ? "#ffffff" : "#1a1a1a"}
        stroke={isWhite ? "#1a1a1a" : "#ffffff"}
        strokeWidth={isWhite ? "1.3" : "0.6"}
        paintOrder="stroke"
      >
        {PIECE_GLYPHS[color][type]}
      </text>
    </svg>
  );
}
