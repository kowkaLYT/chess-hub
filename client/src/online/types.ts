export type Color = "white" | "black";
export type Promotion = "q" | "r" | "b" | "n";
export type TimeControl = "3+0" | "5+0" | "10+0" | "3+2" | "unlimited";
export type Termination =
  | "checkmate"
  | "resign"
  | "timeout"
  | "stalemate"
  | "insufficient_material"
  | "fifty_move_rule"
  | "threefold_repetition"
  | "agreement";
export interface CreateGameRequest {
  time_control: TimeControl;
  color: Color | "random";
  is_public: boolean;
}
export interface GamePlayerInfo {
  id: string;
  username: string;
}
interface Room {
  id: string;
  invite_code: string;
  time_control: string | null;
  initial_time_seconds: number | null;
  increment_seconds: number;
  created_at: string;
}
export interface LobbyGameItem extends Room {
  creator: GamePlayerInfo | null;
  available_color: Color;
}
export interface PaginatedLobbyResponse {
  items: LobbyGameItem[];
  total: number;
  limit: number;
  offset: number;
}
interface Position {
  fen: string;
  pgn: string;
  moves_san: string[];
  turn: Color;
  is_check: boolean;
  white_time_left_ms: number | null;
  black_time_left_ms: number | null;
  draw_offered_by: Color | null;
  server_time: string;
}
export interface GameStateResponse extends Room, Position {
  invite_path: string;
  is_public: boolean;
  status: "waiting" | "active" | "finished";
  white_player: GamePlayerInfo | null;
  black_player: GamePlayerInfo | null;
  created_by_id: string | null;
  last_move_san: string | null;
  last_move_uci: string | null;
  result: "white_win" | "black_win" | "draw" | null;
  termination_reason: Termination | null;
  started_at: string | null;
  last_move_at: string | null;
  finished_at: string | null;
}
export type Move = {
  from_square: string;
  to_square: string;
  promotion?: Promotion;
};
export type ClientMessage =
  | ({ type: "make_move" } & (Move | { uci: string }))
  | {
      type:
        | "resign"
        | "offer_draw"
        | "accept_draw"
        | "decline_draw"
        | "ping"
        | "sync";
    };
export type Presence = Record<Color, boolean>;
export type ServerMessage =
  | { type: "error"; detail: string }
  | ({ server_time: string } & (
      | {
          type: "state_sync";
          game: GameStateResponse;
          connected_players: Presence;
        }
      | { type: "game_started"; game: GameStateResponse }
      | ({
          type: "move_made";
          move: { uci: string; san: string; by: Color };
        } & Position)
      | {
          type: "game_over";
          game: GameStateResponse;
          result: NonNullable<GameStateResponse["result"]>;
          termination_reason: Termination;
        }
      | { type: "draw_offered" | "draw_declined"; by: Color }
      | {
          type: "player_connected" | "player_disconnected";
          user_id: string;
          username: string;
          color: Color;
        }
      | { type: "game_cancelled"; game_id: string }
      | { type: "pong" }
    ));
