import { useEffect, useRef } from "react";
import type { Color, GameStateResponse } from "./types";
import s from "./Online.module.css";

function display(ms: number | null) {
  if (ms === null) return "∞";
  const seconds = Math.ceil(Math.max(0, ms) / 1000);
  const pad = (value: number) => String(value).padStart(2, "0");
  return pad(Math.floor(seconds / 60)) + ":" + pad(seconds % 60);
}

export function GameClock({
  game,
  color,
  receivedAt,
}: {
  game: GameStateResponse;
  color: Color;
  receivedAt: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);
  const remaining =
    game.time_control === "unlimited"
      ? null
      : game[color === "white" ? "white_time_left_ms" : "black_time_left_ms"];
  const running =
    game.status === "active" && game.turn === color && remaining !== null;
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (!running) {
      el.textContent = display(remaining);
      return;
    }
    // The server already deducted time through server_time, including on reconnect.
    const sampled = Date.parse(game.server_time);
    const lastMove = game.last_move_at;
    // The test SQLite driver may return a UTC timestamp without the zone suffix.
    const turnStart = lastMove
      ? Date.parse(
          /Z|[+-]\d\d:\d\d$/.test(lastMove) ? lastMove : lastMove + "Z",
        )
      : sampled;
    const tick = () => {
      const now = sampled + performance.now() - receivedAt;
      const elapsed = Math.max(0, now - Math.max(turnStart, sampled));
      el.textContent = display(remaining - elapsed);
    };
    tick();
    const timer = window.setInterval(tick, 100);
    return () => clearInterval(timer);
  }, [running, remaining, receivedAt, game.last_move_at, game.server_time]);
  return (
    <span
      ref={ref}
      className={s.clock}
      data-active={running}
      aria-label={color === "white" ? "Час білих" : "Час чорних"}
    />
  );
}
