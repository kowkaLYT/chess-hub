export interface UserPublicResponse {
  id: string;
  username: string;
  created_at: string;
}

export interface UserMeResponse extends UserPublicResponse {
  email: string;
  is_active: boolean;
}

export interface UserUpdateRequest {
  username?: string | null;
  email?: string | null;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface UserStatsResponse {
  user_id: string;
  total_games: number;
  wins: number;
  losses: number;
  draws: number;
  win_rate: number;
}

export type PlayerColor = "white" | "black";

export type GameOutcome = "win" | "loss" | "draw";

export type GameResult = "white_win" | "black_win" | "draw";

export type TerminationReason =
  | "checkmate"
  | "resign"
  | "timeout"
  | "stalemate"
  | "insufficient_material"
  | "fifty_move_rule"
  | "threefold_repetition"
  | "agreement";

export interface GameHistoryItem {
  id: string;
  player_color: PlayerColor;
  opponent_id: string | null;
  opponent_username: string | null;
  result: GameResult | null;
  outcome: GameOutcome | null;
  termination_reason: TerminationReason | null;
  time_control: string | null;
  created_at: string;
  finished_at: string | null;
}

export interface PaginatedGameHistoryResponse {
  items: GameHistoryItem[];
  total: number;
  limit: number;
  offset: number;
}
