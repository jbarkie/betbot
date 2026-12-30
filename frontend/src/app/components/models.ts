export type Game = {
  id: string;
  sport: string;
  awayTeam: string;
  homeTeam: string;
  date: string;
  time: string;
  homeOdds: string;
  awayOdds: string;
};

export type LoginRequest = {
  username: string;
  password: string;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
};

export type RegisterRequest = {
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  password: string;
};

export type RegisterResponse = {
  access_token: string;
  token_type: string;
};

export interface LoginError {
  status?: number;
  message?: string;
}

export type SettingsRequest = {
  username: string;
  email: string;
  password?: string;
  email_notifications_enabled: boolean;
};

export type SettingsResponse = {
  success: boolean;
  message: string;
  username: string;
  email: string;
  email_notifications_enabled: boolean;
};

export type AnalyticsRequest = {
  gameId: string;
};

export type TeamAnalytics = {
  name: string;
  winning_percentage: number;
  rolling_win_percentage?: number;
  offensive_rating?: number;
  defensive_rating?: number;
  days_rest?: number;
  momentum_score?: number;
};

type NbaRecord = { wins: number; losses: number; ties?: number };

type NbaTeamResults = {
  season_record: NbaRecord;
  recent_record: NbaRecord;
  venue_record: NbaRecord;
  head_to_head_record: NbaRecord;
  season_margin: number | null;
  recent_margin: number | null;
  latest_result: string | null;
  incomplete: boolean;
};

export type AnalyticsResponse = {
  league?: 'NBA' | 'NFL' | 'NHL' | 'MLB';
  id: string;
  home_team: string;
  away_team: string;
  predicted_winner: string | null;
  win_probability: number | null;
  home_analytics?: TeamAnalytics;
  away_analytics?: TeamAnalytics;
  key_factors?: Record<string, string> | null;
  confidence_level?: string;
  ml_model_name?: string;
  ml_confidence?: string;
  home_win_probability?: number | null;
  away_win_probability?: number | null;
  prediction_method?: 'machine_learning' | 'rule_based' | 'market_implied';
  feature_importance?: Record<string, number>;
  team_comparison?: {
    before: string;
    home: NbaTeamResults;
    away: NbaTeamResults;
  } | null;
};
