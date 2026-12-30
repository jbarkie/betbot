from datetime import date
from zipfile import ZipFile

import numpy as np
import pytest

from machine_learning.replay.archives import Game, baseball, market
from machine_learning.replay.evaluate import evaluate, examples, interval


def game(day, margin, season=2020, price=.55):
    return Game(season, date(season, 5, day), "A", "B", margin, price)


def test_date_batching_and_unpriced_history():
    rows = list(examples([game(3, 2), game(1, 3), game(1, -1), game(2, 1, price=None)]))
    assert len(rows) == 3
    assert rows[0][3:] == rows[1][3:]
    assert rows[2][6] == pytest.approx(2 / 7)
    assert list(examples([game(1, 0)])) == []


def test_walk_forward_ignores_test_labels_and_future_games():
    games = [game(1, 1 if year % 2 else -1, year) for year in range(2010, 2016)]
    first, second = evaluate(np.array(list(examples(games))))
    games[4:] = [game(1, 1, 2014), game(1, -1, 2015)]
    changed = next(evaluate(np.array(list(examples(games)))))
    assert first[0, 0] == 2014 and second[0, 0] == 2015
    np.testing.assert_allclose(first[:, 3:], changed[:, 3:])
    np.testing.assert_array_equal(interval(first, first[:, 3], first[:, 3]), [0, 0])


def test_baseball_excludes_suspended_and_unprices_ambiguous_games(tmp_path):
    (tmp_path / "2015.csv").write_text("bos,nyy,3-1,130,-150\nbos,nyy,2-1,130,-150\n")
    with ZipFile(tmp_path / "2015.zip", "w") as archive:
        archive.writestr("gl2015.txt", "\n".join([
            "20150501,,,BOS,,,NYA,,,3,1,,,20150528",
            "20150502,,,BOS,,,NYA,,,2,1,,,",
            "20150503,,,BOS,,,NYA,,,2,1,,,",
        ]))
    games = list(baseball(tmp_path, 2015))
    assert [g.day.day for g in games] == [2, 3]
    assert all(g.market is None for g in games)


def test_price_orientation():
    assert market(-150, 130) == pytest.approx(69 / 119)
    assert market(130, -150) == pytest.approx(50 / 119)
    assert market(-150, None) is None
    assert market(200, 200) is None


def test_current_wind_and_starters_are_never_pregame_features():
    from machine_learning.replay.football import football_rows

    first = dict(season="2022", gameday="2022-09-01", home_team="A", away_team="B",
                 home_moneyline="-150", away_moneyline="130", home_score="21", away_score="7",
                 wind="18", home_qb_id="a", away_qb_id="b")
    second = dict(first, gameday="2022-09-08")
    actual = football_rows([second, first])
    changed = football_rows([dict(first, wind="", home_qb_id=""), second])
    np.testing.assert_array_equal(actual[0], changed[0])
    assert actual[1, -1] > 0 and changed[1, -1] == 0
    assert actual[1, -3] == 0 and changed[1, -3] < 0
