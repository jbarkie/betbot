"""The pre-built indexes must select exactly the rows a full scan would."""
import pandas as pd

from machine_learning.analysis.mlb_feature_engineering import (
    GameFeatureGenerator, MatchupIndex, TeamDateIndex
)


def _stats(rows):
    return pd.DataFrame(rows, columns=['team_id', 'date', 'value'])


def test_latest_before_is_strict_and_ignores_row_order():
    index = TeamDateIndex(_stats([
        (1, '2025-04-03', 30), (1, '2025-04-01', 10), (2, '2025-04-02', 99), (1, '2025-04-02', 20),
    ]))

    assert index.latest_before(1, pd.Timestamp('2025-04-03'))['value'] == 20
    assert index.latest_before(1, pd.Timestamp('2025-04-03 19:05'))['value'] == 30
    assert index.latest_before(1, pd.Timestamp('2025-04-01')) == {}
    assert index.latest_before(3, pd.Timestamp('2025-04-03')) == {}


def test_latest_before_uses_second_game_of_doubleheader():
    index = TeamDateIndex(_stats([(1, '2025-04-01', 1), (1, '2025-04-01', 2)]))
    assert index.latest_before(1, pd.Timestamp('2025-04-02'))['value'] == 2


def test_empty_frames_have_no_history():
    assert TeamDateIndex(pd.DataFrame()).latest_before(1, pd.Timestamp('2025-04-01')) == {}


def test_head_to_head_matches_for_frame_and_index():
    schedule = pd.DataFrame([
        ('2025-04-01', 1, 2, 5, 3, 'Final'),      # 1 wins, outside the 2-game window
        ('2025-04-02', 2, 1, 5, 3, 'Final'),      # 2 wins at home
        ('2025-04-03', 1, 2, 5, 3, 'Final'),      # 1 wins
        ('2025-04-04', 1, 3, 0, 9, 'Final'),      # other opponent
        ('2025-04-05', 1, 2, 0, 0, 'Postponed'),  # not completed
        ('2025-04-06', 1, 2, 0, 9, 'Final'),      # the game being predicted
    ], columns=['date', 'home_team_id', 'away_team_id', 'home_score', 'away_score', 'status'])
    schedule['date'] = pd.to_datetime(schedule['date'])
    generator = GameFeatureGenerator(head_to_head_window=2)
    cutoff = pd.Timestamp('2025-04-06')

    expected = {'home_win_pct': 0.5, 'away_win_pct': 0.5, 'games_played': 2}
    assert generator._get_head_to_head_features(1, 2, cutoff, schedule) == expected
    assert generator._get_head_to_head_features(1, 2, cutoff, MatchupIndex(schedule)) == expected
