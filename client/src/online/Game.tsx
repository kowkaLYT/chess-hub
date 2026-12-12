import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { ArrowLeft, Check, Copy, Flag, Handshake, Radio } from "lucide-react";
import { games, messageOf } from "./api";
import { ChessBoard } from "./ChessBoard";
import { GameClock } from "./GameClock";
import { MoveList } from "./MoveList";
import { useGameSocket } from "./useGameSocket";
import type {
  Color,
  GamePlayerInfo,
  GameStateResponse,
  Termination,
} from "./types";
import s from "./Online.module.css";

const reasons: Record<Termination, string> = {
  checkmate: "Мат",
  resign: "Гравець здався",
  timeout: "Вичерпано час",
  stalemate: "Пат",
  insufficient_material: "Недостатньо фігур",
  fifty_move_rule: "Правило 50 ходів",
  threefold_repetition: "Триразове повторення позиції",
  agreement: "За згодою гравців",
};
function Waiting({ game, owner }: { game: GameStateResponse; owner: boolean }) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const link =
    location.origin + "/join/" + encodeURIComponent(game.invite_code);
  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      setError("");
    } catch {
      setError("Виділіть посилання та скопіюйте його вручну.");
    }
  }
  async function cancel() {
    setBusy(true);
    try {
      await games.cancel(game.id);
      navigate("/lobby", { replace: true });
    } catch (e) {
      setError(messageOf(e));
      setBusy(false);
    }
  }
  return (
    <div className={s.waiting}>
      <Radio size={30} />
      <h2>Очікуємо на суперника</h2>
      <p>
        {game.is_public
          ? "Кімната відкрита в лобі. Також можна поділитися посиланням."
          : "Лише гравець із запрошенням зможе приєднатися."}
      </p>
      <input
        aria-label="Посилання на гру"
        readOnly
        value={link}
        onFocus={(event) => event.target.select()}
      />
      <button className={s.primary} onClick={copy}>
        {copied ? <Check size={18} /> : <Copy size={18} />}
        {copied ? "Скопійовано" : "Скопіювати посилання"}
      </button>
      {owner && (
        <button className={s.danger} disabled={busy} onClick={cancel}>
          Скасувати гру
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

interface Props {
  id: string;
  token: string;
  player: GamePlayerInfo;
}
export function Game({ id, token, player }: Props) {
  const { match, connection, notice, fatal, presence, pending, send } =
    useGameSocket(id, token);
  const back = (
    <Link className={s.back} to="/lobby">
      <ArrowLeft size={17} />
      До лобі
    </Link>
  );
  if (fatal)
    return (
      <section className={s.center}>
        <h2 role="alert">{fatal}</h2>
        {back}
      </section>
    );
  const online = connection === "online";
  const status =
    connection === "reconnecting" ? "Відновлюємо з’єднання…" : "З’єднуємося…";
  if (!match)
    return (
      <section className={s.center}>
        <h2>{status}</h2>
        {back}
      </section>
    );
  const { game, receivedAt } = match;
  const me =
    game.white_player?.id === player.id
      ? "white"
      : game.black_player?.id === player.id
        ? "black"
        : null;
  if (!me)
    return (
      <section className={s.center}>
        <h2>Ви не є учасником цієї партії.</h2>
        {back}
      </section>
    );
  const opponent = me === "white" ? "black" : "white";
  const active = game.status === "active";
  const finished = game.status === "finished";
  const canAct = online && active && !pending;
  const result =
    game.result === "draw"
      ? "Нічия"
      : game.result === me + "_win"
        ? "Ви перемогли"
        : "Ви програли";
  function playerBar(color: Color) {
    const info = color === "white" ? game.white_player : game.black_player;
    return (
      <div className={s.player}>
        <i className={s[color]} />
        <strong>{info?.username ?? "Суперник"}</strong>
        <small>
          {color === me
            ? "Ви"
            : info && online
              ? presence[color]
                ? "Онлайн"
                : "Офлайн"
              : ""}
        </small>
        <GameClock game={game} receivedAt={receivedAt} color={color} />
      </div>
    );
  }
  return (
    <>
      <div className={s.gameNav}>
        {back}
        <span>
          {game.is_public ? "Публічна" : "Приватна"} партія ·{" "}
          {game.time_control === "unlimited" ? "∞" : (game.time_control ?? "∞")}
        </span>
      </div>
      {!online && (
        <p role="status" className={s.alert}>
          {status}
        </p>
      )}
      <div className={s.match}>
        <section aria-label="Партія">
          {playerBar(opponent)}
          <ChessBoard
            key={game.fen}
            fen={game.fen}
            enabled={canAct && game.turn === me}
            color={me}
            lastMove={game.last_move_uci}
            check={game.is_check}
            onMove={(move) => send({ type: "make_move", ...move })}
          />
          {playerBar(me)}
        </section>
        <aside className={s.panel}>
          {game.status === "waiting" ? (
            <Waiting game={game} owner={game.created_by_id === player.id} />
          ) : (
            <>
              <div aria-live="polite">
                <h1>
                  {finished
                    ? result
                    : game.turn === me
                      ? "Ваш хід"
                      : "Хід суперника"}
                </h1>
                {finished && game.termination_reason && (
                  <p>{reasons[game.termination_reason]}</p>
                )}
                {active && game.is_check && <strong>Шах!</strong>}
              </div>
              <MoveList moves={game.moves_san} />
              {active && (
                <div className={s.actions}>
                  {game.draw_offered_by === opponent ? (
                    <>
                      <strong>Суперник пропонує нічию</strong>
                      <button
                        className={s.primary}
                        disabled={!canAct}
                        onClick={() => send({ type: "accept_draw" })}
                      >
                        Прийняти
                      </button>
                      <button
                        className={s.secondary}
                        disabled={!canAct}
                        onClick={() => send({ type: "decline_draw" })}
                      >
                        Відхилити
                      </button>
                    </>
                  ) : (
                    <button
                      className={s.secondary}
                      disabled={!canAct || !!game.draw_offered_by}
                      onClick={() => send({ type: "offer_draw" })}
                    >
                      <Handshake size={18} />
                      {game.draw_offered_by
                        ? "Нічию запропоновано"
                        : "Запропонувати нічию"}
                    </button>
                  )}
                  <button
                    className={s.danger}
                    disabled={!canAct}
                    onClick={() => {
                      if (window.confirm("Здатися й завершити партію?"))
                        send({ type: "resign" });
                    }}
                  >
                    <Flag size={17} />
                    Здатися
                  </button>
                </div>
              )}
              {finished && (
                <Link className={s.primary} to="/lobby">
                  Нова гра
                </Link>
              )}
            </>
          )}
          {notice && <p role="status">{notice}</p>}
        </aside>
      </div>
    </>
  );
}
