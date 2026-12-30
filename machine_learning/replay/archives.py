"""Offline adapters. No network or production database access."""
import csv
import json
from collections import defaultdict
from datetime import date, datetime
from io import TextIOWrapper
from typing import NamedTuple, Optional
from zipfile import ZipFile

from shared.moneylines import home_probability


class Game(NamedTuple):
    season: int
    day: date
    home: str
    away: str
    margin: int
    market: Optional[float]
    extra: tuple = ()


def market(home, away):
    try:
        prices = [float(home), float(away)]
    except (ValueError, TypeError):
        return None
    if not all(100 <= abs(p) <= 10000 for p in prices):
        return None
    h, a = [100 / (100 + p) if p > 0 else -p / (100 - p) for p in prices]
    if not all(p.is_integer() for p in prices) or not 1 <= h + a <= 1.15:
        return None
    return home_probability(*(f"{int(p):+d}" for p in prices))


ALIASES = {
    "nba": {"Golden State": "Warriors", "Oklahoma City": "Thunder", "LA Clippers": "Clippers"},
    "nhl": {"WinnipegJets": "Jets", "Kraken": "SeattleKraken", "Arizonas": "Coyotes",
            "Tampa Bay": "Lightning", "Tampa": "Lightning", "NY Islanders": "Islanders"},
    "nfl": {"BuffaloBills": "Bills", "KCChiefs": "Chiefs", "LVRaiders": "Raiders",
            "Tampa": "Buccaneers", "Washingtom": "Commanders", "Kansas": "Chiefs"},
}


def schedules(root, league):
    if league == "mlb":
        for year in range(2008, 2016):
            yield from baseball(root, year)
        return
    for row in json.loads((root / f"{league}.json").read_text()):
        year = row["season"]
        # The archive misdates pandemic restarts and the delayed NHL opener.
        if league in ("nba", "nhl") and year in (2019, 2020):
            continue
        home, away = row["home_team"], row["away_team"]
        home, away = (ALIASES[league].get(t, t) for t in (home, away))
        if home == away or not all(isinstance(t, str) and t not in ("", "0") for t in (home, away)):
            continue
        try:
            day = datetime.strptime(str(int(row["date"])), "%Y%m%d").date()
            margin = int(row["home_final"]) - int(row["away_final"])
        except (TypeError, ValueError):
            continue
        if date(year, 8, 1) <= day < date(year + 1, 8, 1):
            yield Game(year, day, home, away, margin, market(row["home_close_ml"], row["away_close_ml"]))


_CODES = dict(zip("ANA CHA CHN FLO KCA LAN NYA NYN SDN SFN SLN TBA WAS".split(),
                  "laa chw chc mia kc lad nyy nym sd sf stl tb wsh".split()))


def baseball(root, year):
    # OddsPortal export lacks dates. Never guess between repeated scorelines.
    quotes = defaultdict(list)
    with (root / f"{year}.csv").open(encoding="latin1") as stream:
        for away, home, score, a, h in csv.reader(stream):
            quotes[away, home, score].append(market(h, a))
    games = defaultdict(list)
    suspended = set()
    with ZipFile(root / f"{year}.zip") as archive:
        with archive.open(f"gl{year}.txt") as stream:
            for row in csv.reader(TextIOWrapper(stream, encoding="latin1")):
                day = datetime.strptime(row[0], "%Y%m%d").date()
                away, home = (_CODES.get(code, code.lower()) for code in (row[3], row[6]))
                key = away, home, f"{row[9]}-{row[10]}"
                if row[13]:  # Delayed completion. Its final was unavailable on the start date.
                    suspended.add(key)
                games[key].append(Game(year, day, home, away, int(row[10]) - int(row[9]), None))
    for key, matches in games.items():
        if key in suspended:
            continue
        price = quotes[key][0] if len(matches) == len(quotes[key]) == 1 else None
        for game in matches:
            yield game._replace(market=price)
