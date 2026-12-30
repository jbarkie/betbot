import asyncio

from fastapi import HTTPException

from api.src.models.market_analytics import MarketAnalyticsResponse
from api.src.models.tables import Odds
from api.src.team_results import get_team_comparison
from shared.moneylines import home_probability
from shared.database import connect_to_db


def _read_game(game_id: str, league: str) -> Odds:
    with connect_to_db() as session:
        game = session.query(Odds).filter_by(id=game_id, sport=league).one_or_none()
        if game is None:
            raise HTTPException(status_code=404, detail=f"{league} game not found")
        return game


async def get_market_analytics(game_id: str, league: str) -> MarketAnalyticsResponse:
    game = await asyncio.to_thread(_read_game, game_id, league)
    comparison = (
        await get_team_comparison(game.home_team, game.away_team, game.time.date(), league)
        if game.time is not None else None
    )

    return market_response(game, league, comparison)


def market_response(game: Odds, league: str, comparison=None) -> MarketAnalyticsResponse:
    analytics = MarketAnalyticsResponse(
        league=league, id=game.id, home_team=game.home_team, away_team=game.away_team, team_comparison=comparison,
    )

    home = home_probability(game.home_odds, game.away_odds)
    if home is None:
        return analytics

    analytics.home_win_probability = home
    analytics.away_win_probability = 1 - home
    analytics.win_probability = max(home, 1 - home)
    if home != 0.5:
        analytics.predicted_winner = game.home_team if home > 0.5 else game.away_team

    analytics.key_factors = {
        "moneylines": f"Cached FanDuel moneylines: {game.away_team} {game.away_odds}, "
                      f"{game.home_team} {game.home_odds}.",
        "method": "Probabilities are normalized to 100%; this is not an independent prediction.",
    }
    return analytics
