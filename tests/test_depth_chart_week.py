"""Depth chart reading on a game-day run (expert review round 3, 2026-11-15).

Two defects sat behind 2026 Week 10's Sunday run pricing ARI with Gardner Minshew
and MIA with Malik Willis while the chart had listed Carson Beck and Kyle McCord
as QB1 since Wednesday: a chart starter with no NFL games was dropped without a
word, and snapshots were cut off at the WEEK's first kickoff (Thursday).
"""
import pandas as pd

from nflmodel import depth


def _chart():
    rows = [  # team, dt, rank, name, id
        ('ARI', '2026-11-10T07:00:00Z', 1, 'Gardner Minshew II', 'id-minshew'),
        ('ARI', '2026-11-11T07:00:00Z', 1, 'Carson Beck', 'id-beck'),
        ('ARI', '2026-11-11T07:00:00Z', 2, 'Gardner Minshew II', 'id-minshew'),
        ('KC', '2026-11-11T07:00:00Z', 1, 'Old Starter', 'id-old'),
        ('KC', '2026-11-14T07:00:00Z', 1, 'New Starter', 'id-new'),
        ('KC', '2026-11-16T07:00:00Z', 1, 'After The Game', 'id-after'),
    ]
    d = pd.DataFrame(rows, columns=['team', 'dt', 'pos_rank', 'player_name', 'gsis_id'])
    d['pos_abb'] = 'QB'
    return d


def _games():
    return pd.DataFrame({
        'season': [2026, 2026, 2026], 'week': [10, 10, 9],
        'gameday': ['2026-11-12', '2026-11-15', '2026-11-08'],
        'gametime': ['20:15', '13:00', '13:00'],
        'home_team': ['NYG', 'ARI', 'KC'], 'away_team': ['WAS', 'KC', 'DEN'],
        'home_qb_id': [None, None, 'id-old'], 'home_qb_name': [None, None, 'Old Starter'],
        'away_qb_id': [None, 'id-new', 'id-minshew'],
        'away_qb_name': [None, 'New Starter', 'Gardner Minshew'],
        'played': [False, False, True],
    })


def _patch(monkeypatch):
    monkeypatch.setattr(depth, 'load_depth_charts', lambda season, refresh=False: _chart())
    import nflmodel.roster as roster
    monkeypatch.setattr(roster, 'unavailable_ids', lambda *a, **k: set())
    import nflmodel.ratings as ratings
    monkeypatch.setattr(ratings, 'projected_starters', lambda *a, **k: {})


def test_chart_starter_with_no_nfl_games_is_used_and_reported(monkeypatch):
    _patch(monkeypatch)
    g = _games()
    starters, source, _, notes = depth.resolve_starters(
        g, g, 2026, 10, slate_names={'ARI': 'Gardner Minshew', 'KC': 'Old Starter'})
    assert starters['ARI'] == 'Carson Beck', 'rookie QB1 lost to the stale game-file name'
    assert source['ARI'] == depth.SOURCE_DEPTH_CHART
    assert any(t == 'ARI' and 'Carson Beck' in why for t, why in notes), 'the swap must be printed'


def test_sunday_game_reads_the_chart_up_to_its_own_kickoff(monkeypatch):
    _patch(monkeypatch)
    g = _games()
    starters, _, _, _ = depth.resolve_starters(
        g, g, 2026, 10, slate_names={'KC': 'Old Starter'})
    # Saturday's snapshot is after Thursday's game but before KC's Sunday kickoff.
    assert starters['KC'] == 'New Starter'
    # ...and Monday's snapshot (after KC played) is never admitted.
    by_id, _, _ = depth.depth_chart_starters(
        2026, 10, asof=depth.kickoff_cutoffs(g, 2026, 10))
    assert by_id['KC'] == 'id-new'
