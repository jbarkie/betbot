"""
Feature enginering utilities for MLB game predictions.
"""
from bisect import bisect_left
from datetime import datetime
from typing import Dict, Optional, Union
import numpy as np
import pandas as pd


class TeamDateIndex:
    """
    Rows of a (team_id, date) frame grouped by team in date order, so the latest
    row before a date is a binary search instead of a scan of the whole frame.
    """
    def __init__(self, df: pd.DataFrame):
        self._teams = {}
        if df.empty:
            return
        df = df.assign(date=pd.to_datetime(df['date'])).dropna(subset=['date'])
        # Stable sort: rows sharing a date (doubleheaders) keep their input order.
        for team_id, rows in df.sort_values('date', kind='stable').groupby('team_id'):
            self._teams[team_id] = (rows['date'].tolist(), rows)

    @classmethod
    def of(cls, data: Union[pd.DataFrame, 'TeamDateIndex']) -> 'TeamDateIndex':
        """Return data unchanged if already indexed, otherwise index it."""
        return data if isinstance(data, cls) else cls(data)

    def latest_before(self, team_id: int, cutoff: datetime) -> Dict:
        """Return the team's last row dated strictly before cutoff, or {}."""
        dates, rows = self._teams.get(team_id, ((), None))
        position = bisect_left(dates, pd.Timestamp(cutoff))
        return rows.iloc[position - 1].to_dict() if position else {}


class MatchupIndex:
    """
    Completed games grouped by the pair of teams, in date order, regardless of
    which team was at home.
    """
    def __init__(self, schedule_df: pd.DataFrame):
        self._matchups = {}
        games = schedule_df[schedule_df['status'] == 'Final']
        games = games.assign(date=pd.to_datetime(games['date'])).dropna(subset=['date'])
        games = games.sort_values('date', kind='stable')
        for date, home, away, home_score, away_score in zip(
            games['date'], games['home_team_id'], games['away_team_id'],
            games['home_score'], games['away_score']
        ):
            winner = home if home_score > away_score else away if away_score > home_score else None
            dates, winners = self._matchups.setdefault(frozenset((home, away)), ([], []))
            dates.append(date)
            winners.append(winner)

    @classmethod
    def of(cls, data: Union[pd.DataFrame, 'MatchupIndex']) -> 'MatchupIndex':
        """Return data unchanged if already indexed, otherwise index it."""
        return data if isinstance(data, cls) else cls(data)

    def recent_winners(self, team_a: int, team_b: int, cutoff: datetime, limit: int) -> list:
        """Winning team ids of the last `limit` meetings strictly before cutoff."""
        dates, winners = self._matchups.get(frozenset((team_a, team_b)), ((), []))
        position = bisect_left(dates, pd.Timestamp(cutoff))
        return winners[max(0, position - limit):position]


class GameFeatureGenerator:
    """
    Generates features for a given MLB game using current season data.
    """
    def __init__(
        self,
        rolling_window: int = 10,
        head_to_head_window: int = 5
    ):
        """
        Initialize the feature generator.
        
        Args:
            rolling_window: Number of games to include in rolling calculations
            head_to_head_window: Number of recent matchups to consider for head-to-head features
        """
        self.rolling_window = rolling_window
        self.head_to_head_window = head_to_head_window

    def generate_game_features(
        self,
        home_team_id: int,
        away_team_id: int,
        game_date: datetime,
        rolling_stats: Union[pd.DataFrame, TeamDateIndex],
        offensive_stats: Union[pd.DataFrame, TeamDateIndex],
        defensive_stats: Union[pd.DataFrame, TeamDateIndex],
        schedule_df: Union[pd.DataFrame, MatchupIndex],
        home_pitcher: Optional[Dict] = None,
        away_pitcher: Optional[Dict] = None
    ) -> Dict[str, float]:
        """
        Generate features for a single game.

        The frame arguments may also be passed pre-indexed (TeamDateIndex for the
        three stats frames, MatchupIndex for the schedule). Do that when calling
        in a loop; plain frames are re-indexed on every call.

        Args:
            home_team_id: ID of the home team
            away_team_id: ID of the away team
            game_date: Date of the game
            rolling_stats: DataFrame containing rolling statistics calculated for all teams
            offensive_stats: DataFrame containing offensive statistics for all teams
            defensive_stats: DataFrame containing defensive statistics for all teams
            schedule_df: DataFrame containing game schedule and results
            home_pitcher: Optional dict with era/whip/k9 for the home starting pitcher
            away_pitcher: Optional dict with era/whip/k9 for the away starting pitcher

        Returns:
            Dictionary containing engineered features for the game. Starting pitcher
            features are NaN when the pitcher is unknown or has no prior start, which
            callers are expected to impute — filling them with zero would read as a
            flawless pitcher rather than a missing one.
        """
    
        latest_home_stats = self._get_recent_stats(
            home_team_id, game_date, rolling_stats
        )
        latest_away_stats = self._get_recent_stats(
            away_team_id, game_date, rolling_stats
        )
        h2h_features = self._get_head_to_head_features(
            home_team_id, away_team_id, game_date, schedule_df
        )
        home_season_stats = self._get_current_season_stats(
            home_team_id, game_date, offensive_stats, defensive_stats
        )
        away_season_stats = self._get_current_season_stats(
            away_team_id, game_date, offensive_stats, defensive_stats
        )
        temporal_features = self._generate_temporal_features(game_date)

        features = {
            # Momentum features
            'home_rolling_win_pct': latest_home_stats.get('rolling_win_pct', 0.0),
            'away_rolling_win_pct': latest_away_stats.get('rolling_win_pct', 0.0),
            'home_rolling_runs_scored': latest_home_stats.get('rolling_runs_scored', 0.0),
            'away_rolling_runs_scored': latest_away_stats.get('rolling_runs_scored', 0.0),
            'home_rolling_runs_allowed': latest_home_stats.get('rolling_runs_allowed', 0.0),
            'away_rolling_runs_allowed': latest_away_stats.get('rolling_runs_allowed', 0.0),

            # Rest advantage
            'home_days_rest': latest_home_stats.get('days_rest', 0.0),
            'away_days_rest': latest_away_stats.get('days_rest', 0.0),

            # Season-long performance metrics
            'home_batting_avg': home_season_stats.get('team_batting_average', 0.0),
            'away_batting_avg': away_season_stats.get('team_batting_average', 0.0),
            'home_obp': home_season_stats.get('on_base_percentage', 0.0),
            'away_obp': away_season_stats.get('on_base_percentage', 0.0),
            'home_slg': home_season_stats.get('slugging_percentage', 0.0),
            'away_slg': away_season_stats.get('slugging_percentage', 0.0),
            'home_era': home_season_stats.get('team_era', 0.0),
            'away_era': away_season_stats.get('team_era', 0.0),
            'home_whip': home_season_stats.get('whip', 0.0),
            'away_whip': away_season_stats.get('whip', 0.0),
            'home_strikeouts': home_season_stats.get('strikeouts', 0.0),
            'away_strikeouts': away_season_stats.get('strikeouts', 0.0),

            # Head-to-head features
            'h2h_home_win_pct': h2h_features.get('home_win_pct', 0.0),
            'h2h_away_win_pct': h2h_features.get('away_win_pct', 0.0),
            'h2h_games_played': h2h_features.get('games_played', 0),

            # Temporal features
            'month': temporal_features['month'],
            'day_of_week': temporal_features['day_of_week'],
            'is_weekend': temporal_features['is_weekend'],

            # Starting pitcher features (cumulative pre-game, NaN when unknown)
            'home_starter_era': self._pitcher_stat(home_pitcher, 'era'),
            'home_starter_whip': self._pitcher_stat(home_pitcher, 'whip'),
            'home_starter_k9': self._pitcher_stat(home_pitcher, 'k9'),
            'away_starter_era': self._pitcher_stat(away_pitcher, 'era'),
            'away_starter_whip': self._pitcher_stat(away_pitcher, 'whip'),
            'away_starter_k9': self._pitcher_stat(away_pitcher, 'k9'),
        }

        return features

    @staticmethod
    def _pitcher_stat(pitcher: Optional[Dict], key: str) -> float:
        """
        Read one rate stat from a starting pitcher record.

        Returns NaN rather than 0.0 for a missing pitcher or missing stat, so that
        downstream imputation can distinguish "unknown" from "genuinely zero".
        """
        if not pitcher:
            return np.nan

        value = pitcher.get(key)
        if value is None:
            return np.nan

        try:
            return float(value)
        except (TypeError, ValueError):
            return np.nan
    
    def _get_recent_stats(
        self,
        team_id: int,
        game_date: datetime,
        rolling_stats: Union[pd.DataFrame, TeamDateIndex]
    ) -> Dict[str, float]:
        """
        Get the most recent rolling statistics for a team prior to a given date.
        
        Args:
            team_id: ID of the team 
            game_date: Date to get statstics before
            rolling_stats: DataFrame containing rolling statistics for all teams
            
        Returns:
            Dictionary containing recent statistics for given team
        """
        return TeamDateIndex.of(rolling_stats).latest_before(team_id, game_date)
    
    def _get_head_to_head_features(
        self,
        home_team_id: int,
        away_team_id: int,
        game_date: datetime,
        schedule_df: Union[pd.DataFrame, MatchupIndex]
    ) -> Dict[str, float]:
        """
        Calculate head-to-head statistics between two teams.

        Args:
            home_team_id: ID of home team
            away_team_id: ID of away team
            game_date: Date of the game to get statistics before
            schedule_df: DataFrame containing game schedule and results

        Returns:
            Dictionary containing head-to-head statistics
        """
        winners = MatchupIndex.of(schedule_df).recent_winners(
            home_team_id, away_team_id, game_date, self.head_to_head_window
        )
        games_played = len(winners)

        if not games_played:
            return {
                'home_win_pct': 0.0,
                'away_win_pct': 0.0,
                'games_played': 0
            }

        return {
            'home_win_pct': round(winners.count(home_team_id) / games_played, 3),
            'away_win_pct': round(winners.count(away_team_id) / games_played, 3),
            'games_played': games_played
        }
    
    def _get_current_season_stats(
        self,
        team_id: int,
        game_date: datetime,
        offensive_stats: Union[pd.DataFrame, TeamDateIndex],
        defensive_stats: Union[pd.DataFrame, TeamDateIndex]
    ) -> Dict[str, float]:
        """
        Get the latest cumulative snapshot for a team from the game's own season,
        taken strictly before the game date. A snapshot dated on the game date
        already includes that game's result, and one from an earlier season
        describes a different roster.

        Args:
            team_id: ID of the team
            game_date: Date of the game to get statistics before 
            offensive_stats: DataFrame containing cumulative offensive statistics for all teams
            defensive_stats: DataFrame containing cumulative defensive statistics for all teams

        Returns:
            Dictionary containing current season statistics for the team
        """
        # Compare calendar dates: a midnight snapshot from the game's own day must
        # not qualify just because the game starts later that day.
        game_day = pd.Timestamp(game_date).normalize()
        latest_offense = TeamDateIndex.of(offensive_stats).latest_before(team_id, game_day)
        latest_defense = TeamDateIndex.of(defensive_stats).latest_before(team_id, game_day)

        stats = {}
        if latest_offense and latest_offense['date'].year == game_day.year:
            stats.update({
                'team_batting_average': latest_offense.get('team_batting_average', 0.0),
                'on_base_percentage': latest_offense.get('on_base_percentage', 0.0),
                'slugging_percentage': latest_offense.get('slugging_percentage', 0.0)
            })

        if latest_defense and latest_defense['date'].year == game_day.year:
            stats.update({
                'team_era': latest_defense.get('team_era', 0.0),
                'whip': latest_defense.get('whip', 0.0),
                'strikeouts': latest_defense.get('strikeouts', 0)
            })

        return stats
    
    def _generate_temporal_features(
        self,
        game_date: datetime
    ) -> Dict[str, float]:
        """
        Generate time-based features for a game.

        Args:
            game_date: Date of the game

        Returns:
            Dictionary containing temporal features.
        """
        # Ensure game_date is datetime-like for attribute access
        import pandas as pd
        if isinstance(game_date, pd.Timestamp):
            dt = game_date
        elif hasattr(game_date, 'to_pydatetime'):
            dt = game_date.to_pydatetime()
        else:
            dt = game_date

        return {
            "month": dt.month,
            # day of week represented by int with value in range of 0-6 (0 being Monday, 6 being Sunday)
            "day_of_week": dt.weekday(),
            "is_weekend": int(dt.weekday() >= 5)
        }