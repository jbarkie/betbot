from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field


class MarketRecord(BaseModel):
    wins: int
    losses: int
    ties: int = Field(default=0, exclude_if=lambda value: value == 0)


class MarketTeamResults(BaseModel):
    season_record: MarketRecord
    recent_record: MarketRecord
    venue_record: MarketRecord
    head_to_head_record: MarketRecord
    season_margin: Optional[float]
    recent_margin: Optional[float]
    latest_result: Optional[date]
    incomplete: bool


class MarketTeamComparison(BaseModel):
    before: date
    home: MarketTeamResults
    away: MarketTeamResults


class MarketAnalyticsResponse(BaseModel):
    league: str
    id: str
    home_team: str
    away_team: str
    predicted_winner: Optional[str] = None
    win_probability: Optional[float] = None
    home_win_probability: Optional[float] = None
    away_win_probability: Optional[float] = None
    prediction_method: Literal["market_implied"] = "market_implied"
    key_factors: Optional[dict[str, str]] = None
    team_comparison: Optional[MarketTeamComparison] = None
