"""Independent NFL archive. Use starters and wind only AFTER a game finishes."""
import csv
from collections import defaultdict
from datetime import date
from itertools import groupby
from pathlib import Path
import sys

import numpy as np

from .archives import Game, market
from .evaluate import evaluate, examples, interval, report


def prior(starts):
    if not starts:
        return np.zeros(3)
    recent = starts[-4:]
    qb, wind, margin = recent[-1]
    continuity = sum(game[0] == qb for game in recent) / 4 if qb else 0
    # Test whether the previous margin carries different information in high wind.
    windy = wind is not None and wind >= 15
    return np.array([continuity, float(windy), np.tanh(margin / 14) if windy else 0])


def football_rows(records):
    teams = defaultdict(list)
    games = []
    for day, batch in groupby(sorted(records, key=lambda r: r["gameday"]), lambda r: r["gameday"]):
        updates = []
        for r in batch:
            year = int(r["season"])
            if not 2010 <= year <= 2025 or not r["home_score"] or not r["away_score"]:
                continue
            home, away = r["home_team"], r["away_team"]
            margin = int(r["home_score"]) - int(r["away_score"])
            price = market(r["home_moneyline"], r["away_moneyline"])
            extra = prior(teams[year, home]) - prior(teams[year, away])
            games.append(Game(year, date.fromisoformat(day), home, away, margin, price, tuple(extra)))
            wind = float(r["wind"]) if r["wind"] else None
            for team, side, score in [(home, "home", margin), (away, "away", -margin)]:
                updates.append(((year, team), (r[side + "_qb_id"], wind, score)))
        for key, game in updates:
            teams[key].append(game)
    return np.array(list(examples(games)))


if __name__ == "__main__":
    with (Path(sys.argv[1]) / "games.csv").open() as stream:
        rows = football_rows(csv.DictReader(stream))
    print("NFL: market / calibrated / extended / context / form only")
    folds = list(evaluate(rows, warmup=12))
    for fold in folds:
        report(fold)
    combined = np.vstack(folds)
    report(combined)
    print("Extended minus market", interval(combined, combined[:, 5], combined[:, 3]))
    print("Extended minus context", interval(combined, combined[:, 5], combined[:, 6]))
