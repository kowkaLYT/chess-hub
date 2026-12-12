import { useEffect, useRef, useState } from "react";
import { games, refreshSession, setSession } from "./api";
import type {
  ClientMessage,
  GameStateResponse,
  Presence,
  ServerMessage,
} from "./types";

interface Match {
  game: GameStateResponse;
  receivedAt: number;
}
type Connection = "connecting" | "online" | "reconnecting" | "closed";
const closeMessages: Record<number, string> = {
  4001: "Сесія завершилася. Увійдіть знову.",
  4003: "Ви не є учасником цієї партії.",
  4004: "Партію не знайдено.",
};
const heartbeat = 10000;

export function useGameSocket(id: string, token: string) {
  const [match, setMatch] = useState<Match | null>(null);
  const [connection, setConnection] = useState<Connection>("connecting");
  const [fatal, setFatal] = useState("");
  const [notice, setNotice] = useState("");
  const [presence, setPresence] = useState<Presence>({
    white: false,
    black: false,
  });
  const [pending, setPending] = useState(false);
  const socket = useRef<WebSocket | null>(null);
  const refreshed = useRef(false);

  useEffect(() => {
    let stopped = false,
      attempt = 0,
      retry = 0;
    const controller = new AbortController();
    // REST is a fallback while connecting. A late HTTP response must never replace WS state.
    games
      .get(id, controller.signal)
      .then((game) => {
        const receivedAt = performance.now();
        if (!stopped) setMatch((current) => current ?? { game, receivedAt });
      })
      .catch(() => {
        /* The socket returns definitive access and room errors. */
      });

    function connect() {
      if (stopped) return;
      const url = new URL("/ws/games/" + encodeURIComponent(id), location.href);
      url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
      url.searchParams.set("token", token);
      const ws = new WebSocket(url);
      socket.current = ws;
      let lastReply = performance.now(),
        pingAt = 0,
        offset: number | undefined;
      const ping = () => {
        pingAt = performance.now();
        ws.send(JSON.stringify({ type: "ping" }));
      };
      const interval = window.setInterval(() => {
        if (performance.now() - lastReply > heartbeat * 2) ws.close();
        else if (ws.readyState === WebSocket.OPEN) ping();
      }, heartbeat);

      ws.onmessage = (event) => {
        if (stopped || ws !== socket.current) return;
        const now = performance.now();
        let msg: ServerMessage;
        try {
          msg = JSON.parse(event.data);
        } catch {
          ws.close();
          return;
        }
        if (msg.type === "pong") {
          lastReply = now;
          if (pingAt && now - pingAt < 2000) {
            const estimate = Date.parse(msg.server_time) - (pingAt + now) / 2;
            offset = estimate;
            setMatch(
              (current) =>
                current && {
                  ...current,
                  receivedAt: Date.parse(current.game.server_time) - estimate,
                },
            );
          }
          return;
        }
        if (
          msg.type === "player_connected" ||
          msg.type === "player_disconnected"
        ) {
          setPresence((current) => ({
            ...current,
            [msg.color]: msg.type === "player_connected",
          }));
          return;
        }
        setPending(false);
        if (msg.type === "error") {
          setNotice(msg.detail);
          return;
        }
        if (msg.type === "game_cancelled") {
          stopped = true;
          setFatal("Гру скасовано.");
          setConnection("closed");
          clearInterval(interval);
          ws.close();
          return;
        }
        if (msg.type === "state_sync") {
          refreshed.current = false;
          attempt = 0;
          lastReply = now;
          setConnection("online");
          setPresence(msg.connected_players);
          ping();
        }
        const receivedAt =
          offset === undefined ? now : Date.parse(msg.server_time) - offset;
        if ("game" in msg) {
          setMatch({ game: msg.game, receivedAt });
          setNotice("");
        } else if (msg.type === "move_made") {
          const { move, ...position } = msg;
          setMatch(
            (current) =>
              current && {
                receivedAt,
                game: {
                  ...current.game,
                  fen: position.fen,
                  pgn: position.pgn,
                  moves_san: position.moves_san,
                  turn: position.turn,
                  is_check: position.is_check,
                  draw_offered_by: position.draw_offered_by,
                  white_time_left_ms: position.white_time_left_ms,
                  black_time_left_ms: position.black_time_left_ms,
                  server_time: position.server_time,
                  last_move_at: position.server_time,
                  last_move_uci: move.uci,
                  last_move_san: move.san,
                },
              },
          );
          setNotice("");
        } else if (
          msg.type === "draw_offered" ||
          msg.type === "draw_declined"
        ) {
          setMatch(
            (current) =>
              current && {
                ...current,
                game: {
                  ...current.game,
                  draw_offered_by: msg.type === "draw_offered" ? msg.by : null,
                },
              },
          );
          setNotice(
            msg.type === "draw_declined" ? "Пропозицію нічиєї відхилено." : "",
          );
        }
      };
      ws.onclose = async ({ code }) => {
        clearInterval(interval);
        if (stopped || socket.current !== ws) return;
        socket.current = null;
        setPending(false);
        if (code === 4001 && !refreshed.current) {
          refreshed.current = true;
          setConnection("reconnecting");
          try {
            await refreshSession(token);
            return;
          } catch {
            if (stopped) return;
            // A transient network failure should not sign the player out.
            refreshed.current = false;
            retry = window.setTimeout(connect, 3000);
            return;
          }
        }
        if (closeMessages[code] || code === 1008) {
          setConnection("closed");
          setFatal(closeMessages[code] ?? "Некоректний ідентифікатор партії.");
          if (code === 4001) setSession(null);
          return;
        }
        setConnection("reconnecting");
        retry = window.setTimeout(
          connect,
          Math.min(1000 * 2 ** attempt++, 15000),
        );
      };
    }
    function sync() {
      if (!document.hidden && socket.current?.readyState === WebSocket.OPEN)
        socket.current.send(JSON.stringify({ type: "sync" }));
    }
    connect();
    document.addEventListener("visibilitychange", sync);
    window.addEventListener("online", sync);
    return () => {
      stopped = true;
      controller.abort();
      clearTimeout(retry);
      document.removeEventListener("visibilitychange", sync);
      window.removeEventListener("online", sync);
      socket.current?.close();
      socket.current = null;
    };
  }, [id, token]);

  function send(command: ClientMessage) {
    if (
      connection !== "online" ||
      socket.current?.readyState !== WebSocket.OPEN ||
      pending
    )
      return;
    socket.current.send(JSON.stringify(command));
    if (command.type !== "sync" && command.type !== "ping") setPending(true);
    setNotice("");
  }
  return { match, connection, notice, fatal, presence, pending, send };
}
