"""Walk forward by season. All models use identical priced, decisive games."""
import sys
from collections import defaultdict
from itertools import groupby
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from .archives import schedules


def context(history, day, home):
    recent = history[-10:]
    venue = [g for g in history if g[2] == home]
    rest = min((day - history[-1][0]).days - 1, 10) if history else 0

    def form(games):
        # Four neutral pseudo-games damp noisy early-season records.
        return sum(np.sign(g[1]) for g in games) / (4 + len(games))

    return np.array([rest / 10, form(history), form(recent), form(venue),
                     sum(np.tanh(g[1] / 5) for g in recent) / 14])


def examples(games):
    history = defaultdict(list)
    for day, batch in groupby(sorted(games, key=lambda g: g.day), key=lambda g: g.day):
        today = list(batch)
        for g in today:
            if g.market is None or not g.margin:
                continue
            home = context(history[g.season, g.home], day, True)
            away = context(history[g.season, g.away], day, False)
            yield [g.season, day.toordinal(), g.margin > 0, logit(g.market), 1, *(home - away), *g.extra]
        # No game on this date can influence another, including doubleheaders.
        for g in today:
            history[g.season, g.home].append((day, g.margin, True))
            history[g.season, g.away].append((day, -g.margin, False))


def predict(train, test, width):
    # Fit small deviations from market log odds, shrinking toward no change.
    x, y = train[:, 3:3 + width], train[:, 2]

    def objective(beta):
        z = train[:, 3] + x @ beta
        loss = (np.logaddexp(0, z) - y * z).sum() + 50 * beta @ beta
        return loss, x.T @ (expit(z) - y) + 100 * beta

    fit = minimize(objective, np.zeros(width), jac=True, method="L-BFGS-B")
    if not fit.success:
        raise RuntimeError(fit.message)
    return expit(test[:, 3] + test[:, 3:3 + width] @ fit.x)


def evaluate(rows, warmup=4):
    for year in np.unique(rows[:, 0])[warmup:]:
        train = rows[rows[:, 0] < year]
        test = rows[rows[:, 0] == year]
        assert max(train[:, 1]) < min(test[:, 1])
        width = train.shape[1] - 3
        columns = [expit(test[:, 3]), predict(train, test, 2), predict(train, test, width)]
        if width > 7:
            columns.append(predict(train, test, 7))
        # Ablate both prices in train and test to measure standalone form.
        blind_train, blind_test = train.copy(), test.copy()
        blind_train[:, 3] = blind_test[:, 3] = 0
        columns.append(predict(blind_train, blind_test, 7))
        probs = np.column_stack(columns)
        yield np.column_stack([test[:, :3], probs])


def interval(rows, candidate, baseline):
    """Paired calendar-week block bootstrap of mean Brier difference."""
    y = rows[:, 2]
    delta = (candidate - y) ** 2 - (baseline - y) ** 2
    _, week = np.unique((rows[:, 1] - 1) // 7, return_inverse=True)
    sums, counts = np.bincount(week, delta), np.bincount(week)
    draw = np.random.default_rng(42).integers(len(sums), size=(2000, len(sums)))
    means = sums[draw].sum(1) / counts[draw].sum(1)
    return np.quantile(means, [.025, .975]).round(6)


def report(rows):
    y, p = rows[:, 2:3], rows[:, 3:]
    brier = (p - y) ** 2
    loss = -np.log(np.where(y, p, 1 - p))
    seasons = np.unique(rows[:, 0])
    label = int(seasons[0]) if len(seasons) == 1 else "Combined"
    print(label, len(rows), 'Brier', brier.mean(0).round(6),
          'log loss', loss.mean(0).round(6))


if __name__ == "__main__":
    for league in ("nba", "nhl", "nfl", "mlb"):
        print(league, "market / calibrated / context / form only")
        folds = list(evaluate(np.array(list(examples(schedules(Path(sys.argv[1]), league))))))
        for fold in folds:
            report(fold)
        all_rows = np.vstack(folds)
        report(all_rows)
        print("Context minus market", interval(all_rows, all_rows[:, 5], all_rows[:, 3]))
        print("Form minus 50%", interval(all_rows, all_rows[:, -1], 0.5))
        if league == "mlb":
            print("Market minus missing-team default", interval(all_rows, all_rows[:, 3], 0.5))
