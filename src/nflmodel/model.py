"""
model.py — the prediction pipeline.

Ties ratings, adjustments, and market math into a single object that takes a
game and returns a bet recommendation with a stake attached.

The chain is:

    team + QB ratings  ->  projected margin  ->  cover / win probabilities
                                             ->  compare vs de-vigged market
                                             ->  edge  ->  Kelly stake
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .adjustments import total_adjustment, adjustment_breakdown
from .config import (ADJUSTMENTS, ADVISORY_MODE, MARKET, RATINGS, STAKING,
                     THRESHOLDS, Adjustments, Market, RatingsParams, Staking,
                     Thresholds)
from .market import (MarginModel, american_to_prob, devig, format_spread,
                     kelly_stake, prob_to_american, vig_pct)
from .ratings import (REPLACEMENT_QB, blend_with_prior, fit_market_ratings,
                      fit_ratings_qb, qb_value, ratings_table)


@dataclass
class GameProjection:
    """Everything the model concluded about one game."""
    game_id: str
    home_team: str
    away_team: str
    week: int

    projected_margin: float
    fair_spread: float
    situational_adj: float

    spread_line: float | None
    home_cover_prob: float
    push_prob: float
    away_cover_prob: float
    spread_edge_pts: float

    home_win_prob: float
    home_ml: float | None
    away_ml: float | None
    home_ml_fair: float
    away_ml_fair: float
    ml_edge_home: float
    ml_edge_away: float

    recommendation: str
    bet_market: str
    bet_side: str
    bet_odds: float
    stake: float
    confidence: str

    # Whether the bet is on the team the model picks to win, and why, in plain
    # words. Set in project(); blank on NO BET rows.
    bet_type: str = ""
    bet_why: str = ""
    # Weekly self-tune nudge already included in projected_margin (points,
    # home perspective). 0 when self-tune is off.
    selftune_adj: float = 0.0
    # Correction from confirmed miss-trends (trends.py), already included in
    # projected_margin. 0 when no trend applies to this game.
    trend_adj: float = 0.0
    # Game factors beyond ratings/QB/home (factors.live_factor_shifts):
    # non-QB injuries, efficiency, rest. Already included in projected_margin.
    factor_adj: float = 0.0

    def as_row(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


WITH_PICK = "ON MODEL'S PICK"
AGAINST_PICK = "VALUE — AGAINST PICK"


def _payout(odds: float) -> float:
    """Profit per $1 staked at American odds."""
    return odds / 100 if odds > 0 else 100 / abs(odds)


def bet_chance(r) -> float:
    """
    The model's chance the bet on this row WINS: spread cover with pushes
    left out (a push returns the stake), or the moneyline win %. NaN on a
    NO BET row. This is what the weekly card ranks on (config.Staking.card_max).
    """
    side = str(r.get("bet_side") or "")
    if not side:
        return float("nan")
    is_home = side.split()[0] == r.get("home_team")
    if r.get("bet_market") == "MONEYLINE":
        wp = float(r["home_win_prob"])
        return wp if is_home else 1.0 - wp
    p_win = float(r["home_cover_prob"] if is_home else r["away_cover_prob"])
    p_lose = 1.0 - p_win - float(r["push_prob"])
    return p_win / max(1e-9, p_win + p_lose)


def explain_bet(market, team, pick, pick_margin, ticket=None, odds=None,
                model_p=None, market_p=None) -> str:
    """
    One sentence saying what has to happen for a bet to win and why the
    model wants it.

    `ticket` is the spread number as printed on the bet for `team` (+8.5 when
    getting points, -3.0 when laying). `model_p` / `market_p` are that team's
    win chance from the model and from the de-vigged price.
    """
    if market == "SPREAD" and ticket is not None:
        head = f"Model: {pick} by {abs(pick_margin):.1f}."
        n = float(ticket)
        whole = n.is_integer()
        if n < 0:
            cond = f"{team} wins by {math.floor(-n) + 1}+"
        elif n > 0:
            k = math.ceil(n) - 1
            cond = f"{team} wins or loses by {k} or less" if k > 0 else f"{team} wins"
        else:
            cond = f"{team} wins"
        if whole and n != 0:
            cond += f" (push at {abs(n):.0f})"
        return f"{head} {team} {n:+g} — bet wins if {cond}."
    if market == "MONEYLINE" and model_p is not None and market_p is not None:
        if team == pick:
            return (f"Model gives {team} {model_p:.0%} to win; the {odds:+.0f} price "
                    f"only assumes {market_p:.0%}. Bet wins if {team} wins.")
        return (f"Model still picks {pick} to win, but gives {team} {model_p:.0%} — "
                f"the {odds:+.0f} price assumes only {market_p:.0%}. "
                f"Bet wins only if {team} pulls the upset.")
    return ""


# American prices on one scale, 1 step per cent, so a walk crosses even money:
# +101 -> 1, +100 -> 0, -101 -> -1. Prices below are steps on this scale.
SPREAD_BEST_STEP = 50                                  # +150
SPREAD_WORST_STEP = -400                               # -500


def _price_step(price: float) -> int:
    return int(round(price - 100 if price >= 100 else price + 100))


def _american_at(step: int) -> float:
    return float(step + 100 if step >= 0 else step - 100)


def _last_true(start: int, stop: int, pred) -> int:
    """
    Walking from `start` (pred true) toward `stop`, the last step where pred
    still holds. Bisects, so pred must flip once along the way.
    """
    if pred(stop):
        return stop
    good, bad = start, stop
    while abs(good - bad) > 1:
        mid = (good + bad) // 2
        if pred(mid):
            good = mid
        else:
            bad = mid
    return good


class NFLModel:
    """Fit once per week, then project every game on the slate."""

    def __init__(
        self,
        params: RatingsParams = RATINGS,
        staking: Staking = STAKING,
        thresholds: Thresholds = THRESHOLDS,
        market_cfg: Market = MARKET,
        adjust_cfg: Adjustments = ADJUSTMENTS,
        qb_lambda: float = 40.0,
    ):
        self.params = params
        self.staking = staking
        self.thresholds = thresholds
        self.market_cfg = market_cfg
        self.adjust_cfg = adjust_cfg
        self.qb_lambda = qb_lambda

        self.team_ratings: dict[str, float] = {}
        self.qb_ratings: dict[str, float] = {}
        self.hfa: float = 0.0
        self.margin_model = MarginModel(sigma=market_cfg.margin_sigma)
        self.market_prior_weight_used = 0.0
        # Weekly self-tune (selftune.live_corrections). Empty = frozen model.
        self.team_adjust: dict[str, float] = {}
        self.max_tune: float | None = None
        # Confirmed miss-trend fixes (trends.py / data/trends.json).
        # game_adjust: game_id -> points added to the home side.
        # calibration: {a, b} recalibration of home win probability.
        self.game_adjust: dict[str, float] = {}
        self.calibration: dict | None = None
        # Game factors (config.FACTORS): game_id -> points added to the home side.
        self.factor_adjust: dict[str, float] = {}
        # no_bet_teams: game_id -> teams that cannot be bet (qb_rule.py).
        self.no_bet_teams: dict[str, set] = {}

    # -- fitting -----------------------------------------------------------

    def fit(self, history: pd.DataFrame, season: int, week: int,
            market_games: pd.DataFrame | None = None) -> "NFLModel":
        """
        Fit on everything strictly before (season, week).

        If market_games is supplied, the fitted ratings are blended toward
        ratings backed out of this season's posted spreads, weighted by how
        little current-season data exists. In Week 1 that blend is nearly all
        market, which is correct: the model has seen no 2026 football, while
        the line has absorbed every offseason move. Without this the model
        invents five-point "edges" out of last season's ratings and its own
        ignorance.

        The blend decays to zero as real games accumulate.
        """
        self.team_ratings, self.qb_ratings, self.hfa = fit_ratings_qb(
            history, season, week, self.params, qb_lambda=self.qb_lambda
        )

        if market_games is not None:
            played = history[
                (history["season"] == season)
                & (history["week"] < week)
                & history["played"]
            ]
            games_played = len(played) / 16.0   # in team-weeks

            # asof_week is mandatory here. Without it, replaying a completed
            # season lets the market prior see every closing line in the year,
            # including games that have not happened at the simulated moment.
            # That leak moved ratings by 0.8 pts and fabricated a 56% ATS
            # hold-out result -- the single most dangerous kind of bug in a
            # betting model, because it looks like success.
            market, market_hfa = fit_market_ratings(
                market_games, season, self.params, asof_week=week
            )
            if any(abs(v) > 1e-9 for v in market.values()):
                self.team_ratings = blend_with_prior(
                    self.team_ratings, market, games_played, self.params
                )
                w = self.params.prior_decay_games / (
                    self.params.prior_decay_games + max(games_played, 0.0)
                ) * self.params.market_prior_weight
                self.hfa = (1 - w) * self.hfa + w * market_hfa
                self.market_prior_weight_used = w

        return self

    def set_residuals(self, residuals: np.ndarray,
                      margins: np.ndarray | None = None) -> "NFLModel":
        """
        Install the empirical distributions used to turn a projected margin
        into probabilities.

        `margins` is the historical distribution of actual game margins, which
        is what carries the 3-and-7 key-number structure. Pass it. Without it
        the model falls back to smooth noise and reports a flat push
        probability at every line, which is wrong by a factor of nine on a
        three-point spread.
        """
        self.margin_model = MarginModel(
            residuals=residuals, sigma=self.market_cfg.margin_sigma, margins=margins
        )
        return self

    def strength(self, team: str, qb: str | None = None) -> float:
        """A team's rating including its quarterback."""
        return self.team_ratings.get(team, 0.0) + qb_value(self.qb_ratings, qb)

    def components(self, game) -> dict:
        """
        The pieces a projection is made of, for display only.

        project() collapses team rating, quarterback, home field and the
        market prior into one number. A reader deciding whether to trust a
        lean needs to see those pieces separately -- in Week 1 most of the
        "rating" is the market's own preseason opinion, and a quarterback the
        fit has never seen sits at replacement level whether or not that is
        true of him. This recomputes exactly the terms project() uses and
        returns them unblended. Nothing here feeds back into a projection;
        it is additive and changes no math.

        Market probabilities are de-vigged the same way project() does, so the
        edge shown on the workbook is the edge the model actually acted on.
        """
        g = game if isinstance(game, dict) else game.to_dict()
        home, away = g["home_team"], g["away_team"]
        neutral = bool(g.get("neutral", False))
        home_qb, away_qb = g.get("home_qb_name"), g.get("away_qb_name")

        def known(name) -> bool:
            return isinstance(name, str) and name in self.qb_ratings

        h_ml, a_ml = g.get("home_moneyline"), g.get("away_moneyline")
        h_ml = None if h_ml is None or pd.isna(h_ml) else float(h_ml)
        a_ml = None if a_ml is None or pd.isna(a_ml) else float(a_ml)
        if h_ml is not None and a_ml is not None:
            fair_h, fair_a = devig(h_ml, a_ml, self.market_cfg.devig_method)
            vig = vig_pct(h_ml, a_ml)
        else:
            fair_h = fair_a = vig = float("nan")

        return {
            "home_team_rating": float(self.team_ratings.get(home, 0.0)),
            "away_team_rating": float(self.team_ratings.get(away, 0.0)),
            "home_qb": home_qb if isinstance(home_qb, str) else "",
            "away_qb": away_qb if isinstance(away_qb, str) else "",
            "home_qb_adj": float(qb_value(self.qb_ratings, home_qb)),
            "away_qb_adj": float(qb_value(self.qb_ratings, away_qb)),
            "home_qb_known": known(home_qb),
            "away_qb_known": known(away_qb),
            "replacement_qb_value": float(self.qb_ratings.get(REPLACEMENT_QB, 0.0)),
            "home_strength": float(self.strength(home, home_qb)),
            "away_strength": float(self.strength(away, away_qb)),
            "hfa_used": 0.0 if neutral else float(self.hfa),
            # Each team's own self-tune correction, before project() caps the
            # difference at max_tune.
            "home_tune": float(self.team_adjust.get(home, 0.0)),
            "away_tune": float(self.team_adjust.get(away, 0.0)),
            "neutral": neutral,
            "market_prior_weight": float(self.market_prior_weight_used),
            "market_home_prob": float(fair_h),
            "market_away_prob": float(fair_a),
            "vig_pct": float(vig),
        }

    # -- projection --------------------------------------------------------

    def project(self, game) -> GameProjection:
        g = game if isinstance(game, dict) else game.to_dict()

        home, away = g["home_team"], g["away_team"]
        neutral = bool(g.get("neutral", False))

        base = (
            self.strength(home, g.get("home_qb_name"))
            - self.strength(away, g.get("away_qb_name"))
            + (0.0 if neutral else self.hfa)
        )
        adj = total_adjustment(g, self.adjust_cfg, projected_margin=base)
        tune = self.team_adjust.get(home, 0.0) - self.team_adjust.get(away, 0.0)
        if self.max_tune is not None:
            tune = float(np.clip(tune, -self.max_tune, self.max_tune))
        trend = float(self.game_adjust.get(g.get("game_id", ""), 0.0))
        factor = float(self.factor_adjust.get(g.get("game_id", ""), 0.0))
        projected = base + adj + tune + trend + factor

        # ── Spread ──
        line = g.get("spread_line")
        line = None if line is None or pd.isna(line) else float(line)

        if line is not None:
            p_home, p_push, p_away = self.margin_model.cover_prob(projected, line)
            spread_edge = projected - line
        else:
            p_home = p_push = p_away = float("nan")
            spread_edge = float("nan")

        # ── Moneyline ──
        home_wp = self.margin_model.win_prob(projected)
        if self.calibration:
            # The model's spreads are compressed, so raw win probabilities
            # overrate long underdogs (+401 dogs: said 25%, won 12-13%).
            # Recalibrated to what actually happened; see trends.py.
            from .trends import calibrate
            home_wp = float(calibrate(home_wp, self.calibration))
        h_ml, a_ml = g.get("home_moneyline"), g.get("away_moneyline")
        h_ml = None if h_ml is None or pd.isna(h_ml) else float(h_ml)
        a_ml = None if a_ml is None or pd.isna(a_ml) else float(a_ml)

        if h_ml is not None and a_ml is not None:
            fair_h, fair_a = devig(h_ml, a_ml, self.market_cfg.devig_method)
            ml_edge_h = home_wp - fair_h
            ml_edge_a = (1.0 - home_wp) - fair_a
        else:
            fair_h = fair_a = float("nan")
            ml_edge_h = ml_edge_a = float("nan")

        hso, aso = g.get("home_spread_odds"), g.get("away_spread_odds")

        rec = self._recommend(
            projected, line, spread_edge, p_home, p_push, p_away,
            home_wp, h_ml, a_ml, ml_edge_h, ml_edge_a, home, away,
            hso, aso, blocked=self.no_bet_teams.get(g.get("game_id", ""), ()),
        )

        # Tag the bet against the straight-up pick (report.straight_up_ranking
        # picks by win probability, so this does too).
        pick_home = home_wp >= 0.5
        pick = home if pick_home else away
        side_team = rec["bet_side"].split()[0] if rec["bet_side"] else ""
        if side_team:
            bet_home = side_team == home
            rec["bet_type"] = WITH_PICK if bet_home == pick_home else AGAINST_PICK
            rec["bet_why"] = explain_bet(
                rec["bet_market"], side_team, pick,
                projected if pick_home else -projected,
                ticket=(None if line is None else (-line if bet_home else line)),
                odds=rec["bet_odds"],
                model_p=home_wp if bet_home else 1.0 - home_wp,
                market_p=(fair_h if bet_home else fair_a),
            )

        return GameProjection(
            game_id=g.get("game_id", ""),
            home_team=home, away_team=away, week=int(g.get("week", 0)),
            projected_margin=projected,
            fair_spread=round(projected * 2) / 2,
            situational_adj=adj,
            spread_line=line,
            home_cover_prob=p_home, push_prob=p_push, away_cover_prob=p_away,
            spread_edge_pts=spread_edge,
            home_win_prob=home_wp,
            home_ml=h_ml, away_ml=a_ml,
            home_ml_fair=prob_to_american(home_wp),
            away_ml_fair=prob_to_american(1.0 - home_wp),
            ml_edge_home=ml_edge_h, ml_edge_away=ml_edge_a,
            selftune_adj=tune,
            trend_adj=trend,
            factor_adj=factor,
            **rec,
        )

    # -- how far a bet's number can move ------------------------------------

    def still_qualifies(self, game, bet_side: str, market: str, trend_at=None,
                        max_steps: int = 24) -> str:
        """
        The worst number (spread) or price (moneyline) at which this bet still
        qualifies under the live rules, everything else held fixed: his
        game-day check (expert review round 2). Steps the line half a point, or
        the price one cent, against the bet and re-runs project(). `trend_at`
        (line -> points) re-decides the trend fixes at each number, as a run at
        that number would (the far-from-the-line pull grows with the gap, full at 3 pts). ''
        if the bet does not qualify at its own number. Qualifying is not
        making the card: the top 7 by chance to win still applies. Under the
        half-point rule whole numbers are stepped over, never reported.
        """
        g = dict(game if isinstance(game, dict) else game.to_dict())
        gid = g.get("game_id", "")
        team = str(bet_side).split()[0]
        home = team == g["home_team"]
        had = gid in self.game_adjust
        saved = self.game_adjust.get(gid)

        def holds(gg) -> bool:
            p = self.project(gg)
            return bool(p.bet_side) and p.bet_market == market and p.bet_side.split()[0] == team

        try:
            if market == "SPREAD":
                line0, last = float(g["spread_line"]), None
                for k in range(max_steps + 1):
                    line = line0 + 0.5 * k if home else line0 - 0.5 * k   # worse for the bettor
                    if k and not self._bettable_line(line):
                        continue                                  # a whole number: never a bet
                    if trend_at is not None:
                        self.game_adjust[gid] = float(trend_at(line))
                    if not holds({**g, "spread_line": line}):
                        break
                    last = line
                return "" if last is None else format_spread(team, last if home else -last)
            holds_at = self._ml_holds(g, team, home, holds)
            price0 = float(g["home_moneyline"] if home else g["away_moneyline"])
            if not holds_at(_price_step(price0)):
                return ""
            low = _price_step(self.thresholds.ml_max_favorite)
            last = _american_at(_last_true(_price_step(price0), low, holds_at))
            return "" if last is None else f"{team} {last:+.0f}"
        finally:
            if had:
                self.game_adjust[gid] = saved
            else:
                self.game_adjust.pop(gid, None)

    def _ml_holds(self, g: dict, team: str, home: bool, holds):
        """holds_at(step): is this still the bet with the team's price at that step?"""
        h, a = float(g["home_moneyline"]), float(g["away_moneyline"])
        book = american_to_prob(h) + american_to_prob(a)          # the overround stays the same

        def holds_at(step: int) -> bool:
            price = _american_at(step)
            other = prob_to_american(min(0.99, max(0.01, book - american_to_prob(price))))
            hm, am = (price, other) if home else (other, price)
            return holds({**g, "home_moneyline": hm, "away_moneyline": am})
        return holds_at

    def bet_range(self, game, bet_side: str, market: str, trend_at=None,
                  better_points: int = 2) -> str:
        """
        The range of lines the model still calls this bet (Jameson, 2026-11-04:
        not a flat limit; "the range of where the model tells me to bet it based
        off of the betting line"). It comes from re-running project() at each
        line, so every live rule applies. Qualifying is not making the card.

        Spread: each half-point number from the worst that still qualifies to
        `better_points` better than the bet's own number, with the worst price
        at that number: "MIN +2.5 (-118) | +3.5 (-140) | +4.5 (-165)". He buys alt
        lines, so number and price both matter. A better number at the same
        price can never be a worse bet, so a number's limit is at least as
        generous as the number below it; the trend pull (a switch at 3 pts until 2026-11-15, a ramp since) can
        otherwise make it look tighter.

        Moneyline: "BUF -192 or better" for a favorite; "MIN +105 to +250" for an
        underdog, whose top end is the longshot cap. '' if the bet does not
        qualify at its own number (filler).
        """
        g = dict(game if isinstance(game, dict) else game.to_dict())
        gid = g.get("game_id", "")
        team = str(bet_side).split()[0]
        home = team == g["home_team"]
        had = gid in self.game_adjust
        saved = self.game_adjust.get(gid)

        def holds(gg) -> bool:
            p = self.project(gg)
            return bool(p.bet_side) and p.bet_market == market and p.bet_side.split()[0] == team

        try:
            if market == "SPREAD":
                return self._spread_range(g, team, home, holds, trend_at, better_points)
            holds_at = self._ml_holds(g, team, home, holds)
            price0 = float(g["home_moneyline"] if home else g["away_moneyline"])
            start = _price_step(price0)
            if not holds_at(start):
                return ""
            worst = _american_at(_last_true(start, _price_step(self.thresholds.ml_max_favorite),
                                            holds_at))
            if price0 < 0:
                return f"{team} {worst:+.0f} or better"
            best = _american_at(_last_true(start, _price_step(self.thresholds.ml_max_underdog),
                                           holds_at))
            return f"{team} {worst:+.0f} to {best:+.0f}"
        finally:
            if had:
                self.game_adjust[gid] = saved
            else:
                self.game_adjust.pop(gid, None)

    def _spread_range(self, g, team, home, holds, trend_at, better_points) -> str:
        """Worst price at each number, worst number first; see bet_range()."""
        gid = g.get("game_id", "")
        own = "home_spread_odds" if home else "away_spread_odds"
        line0 = float(g["spread_line"])
        ticket0 = -line0 if home else line0                       # the number on his ticket

        def limit(ticket):
            """The lowest price step that is still a bet at this number, or None."""
            line = -ticket if home else ticket
            if not self._bettable_line(line):
                return None
            if trend_at is not None:
                self.game_adjust[gid] = float(trend_at(line))
            at_number = {**g, "spread_line": line}
            holds_at = lambda step: holds({**at_number, own: _american_at(step)})
            if not holds_at(SPREAD_BEST_STEP):
                return None
            return _last_true(SPREAD_BEST_STEP, SPREAD_WORST_STEP, holds_at)

        if limit(ticket0) is None:
            return ""
        lowest = ticket0
        while limit(lowest - 0.5) is not None or limit(lowest - 1.0) is not None:
            lowest -= 0.5 if limit(lowest - 0.5) is not None else 1.0

        rungs, floor, ticket = [], None, lowest
        while ticket <= ticket0 + better_points:
            line = -ticket if home else ticket
            if self._bettable_line(line):
                own_limit = limit(ticket)
                # A failed number above a good one keeps the good one's limit.
                candidates = [x for x in (own_limit, floor) if x is not None]
                floor = min(candidates)
                rungs.append(f"{ticket:+.1f} ({_american_at(floor):+.0f})")
            ticket += 0.5
        return f"{team} " + " | ".join(rungs)

    # -- bet selection -----------------------------------------------------

    def _recommend(self, projected, line, spread_edge, p_home, p_push, p_away,
                   home_wp, h_ml, a_ml, ml_edge_h, ml_edge_a, home, away,
                   home_spread_odds=None, away_spread_odds=None, blocked=()) -> dict:
        """
        Pick the best bet on the game, if any, and size it.

        Spread is preferred when both markets qualify: it is the more liquid
        market and the model's native output is a margin, so the spread edge is
        the more direct expression of what the model actually believes.
        """
        t = self.thresholds
        candidates = []

        # Spread candidate.
        if line is not None and not np.isnan(spread_edge) and self._bettable_line(line):
            if abs(spread_edge) >= t.spread_min_edge_pts:
                side_home = spread_edge > 0
                win_p = p_home if side_home else p_away

                # Use the book's actual juice when we have it. Real spread
                # prices run from about +100 to -133, and assuming a flat -110
                # misstates break-even on every bet: -120 needs 54.5%, +100
                # needs 50.0%.
                odds = home_spread_odds if side_home else away_spread_odds
                if odds is None or (isinstance(odds, float) and np.isnan(odds)):
                    odds = -110.0
                odds = float(odds)

                stake, _ = kelly_stake(
                    win_p, odds, self.staking.bankroll, self.staking, push_prob=p_push
                )
                # `line` is home-favored-by; the side we are betting lays or
                # takes the negation of it. format_spread owns that flip.
                team = home if side_home else away
                favored_by = line if side_home else -line
                candidates.append({
                    "market": "SPREAD",
                    "team": team,
                    "side": format_spread(team, favored_by),
                    "odds": odds,
                    "edge_display": abs(spread_edge),
                    "stake": stake,
                    "priority": 2,
                })

        # Moneyline candidate.
        if h_ml is not None and a_ml is not None:
            for is_home, edge, ml, team, wp in (
                (True, ml_edge_h, h_ml, home, home_wp),
                (False, ml_edge_a, a_ml, away, 1.0 - home_wp),
            ):
                if np.isnan(edge) or edge < t.ml_min_edge:
                    continue
                if ml < t.ml_max_favorite or ml > t.ml_max_underdog:
                    continue
                stake, _ = kelly_stake(wp, ml, self.staking.bankroll, self.staking)
                candidates.append({
                    "market": "MONEYLINE",
                    "team": team,
                    "side": f"{team} {ml:+.0f}",
                    "odds": ml,
                    "edge_display": edge * 100,
                    "stake": stake,
                    "priority": 1,
                })

        candidates = [c for c in candidates if c["stake"] > 0 and c["team"] not in blocked]

        if not candidates:
            return {
                "recommendation": "NO BET", "bet_market": "", "bet_side": "",
                "bet_odds": 0.0, "stake": 0.0,
                "confidence": self._confidence(spread_edge),
            }

        best = sorted(candidates, key=lambda c: (-c["priority"], -c["edge_display"]))[0]

        # A moneyline pick necessarily failed the spread threshold, so grading
        # it on spread edge stamps every one of them 'Low'. Grade each market
        # on its own scale.
        if best["market"] == "MONEYLINE":
            edge = max(x for x in (ml_edge_h, ml_edge_a) if not np.isnan(x))
            conf = ("High" if edge >= t.ml_strong_edge
                    else "Medium" if edge >= t.ml_min_edge else "Low")
        else:
            conf = self._confidence(spread_edge)

        # Kelly decided that this bet qualifies; with a flat stake it does not
        # decide the amount (config.Staking.flat_stake).
        flat = self.staking.flat_stake
        return {
            "recommendation": f"BET {best['side']}",
            "bet_market": best["market"],
            "bet_side": best["side"],
            "bet_odds": best["odds"],
            "stake": float(flat) if flat else best["stake"],
            "confidence": conf,
        }

    def _bettable_line(self, line) -> bool:
        """False for a whole-number spread under Jameson's half-point rule."""
        return not (self.thresholds.spread_half_points_only and float(line).is_integer())

    def _confidence(self, spread_edge: float) -> str:
        if spread_edge is None or np.isnan(spread_edge):
            return "—"
        e = abs(spread_edge)
        if e >= self.thresholds.spread_strong_edge_pts:
            return "High"
        if e >= self.thresholds.spread_min_edge_pts:
            return "Medium"
        return "Low"

    # -- slate -------------------------------------------------------------

    def _weekly_card(self, df: pd.DataFrame, games: pd.DataFrame, used: int = 0) -> pd.DataFrame:
        """
        Keep the card_max bets most likely to win (config.Staking.card_max);
        top up to card_min from the closest misses. `used` is how many bets
        were already published this week on games that have kicked off.

        Adds `bet_chance` (the ranking score) and `card` ('cut' for a bet that
        qualified but missed the card, 'filler' for a top-up).
        """
        df = df.copy()
        df["card"] = ""
        kmax, kmin = self.staking.card_max, self.staking.card_min
        if kmax is None:
            return df
        df["bet_chance"] = [bet_chance(r) for _, r in df.iterrows()]

        live = df[df["bet_side"] != ""]
        slots = max(0, kmax - used)
        if len(live) > slots:
            keep = live.sort_values("bet_chance", ascending=False).index[:slots]
            cut = live.index.difference(keep)
            df.loc[cut, "card"] = "cut: " + df.loc[cut, "bet_side"]
            df.loc[cut, "recommendation"] = "NO BET"
            df.loc[cut, ["bet_market", "bet_side", "bet_type", "bet_why"]] = ""
            df.loc[cut, ["bet_odds", "stake"]] = 0.0
            df.loc[cut, "bet_chance"] = float("nan")

        need = kmin - used - int((df["bet_side"] != "").sum())
        if need <= 0:
            return df
        odds_by_game = {}
        if games is not None and "game_id" in games.columns:
            for _, g in games.iterrows():
                odds_by_game[g["game_id"]] = (g.get("home_spread_odds"), g.get("away_spread_odds"))
        misses = []
        for i, r in df[(df["bet_side"] == "") & (df["card"] == "")].iterrows():
            m = self._near_miss(r, odds_by_game.get(r["game_id"], (None, None)))
            if m:
                misses.append((m["chance"], i, m))
        for _, i, m in sorted(misses, key=lambda x: -x[0])[:need]:
            flat = self.staking.flat_stake
            df.loc[i, ["recommendation", "bet_market", "bet_side", "bet_type", "bet_why",
                       "confidence", "card"]] = [
                f"BET {m['side']}", m["market"], m["side"], m["bet_type"],
                m["why"] + " FILLER: below the model's normal bar, added to reach "
                           f"your {kmin}-bet minimum.",
                "Filler", "filler"]
            df.loc[i, ["bet_odds", "stake", "bet_chance"]] = [
                m["odds"], float(flat) if flat else self.staking.min_bet, m["chance"]]
        return df

    def _near_miss(self, r, spread_odds) -> dict | None:
        """
        The best bet on a game the model passed on: the side it leans to,
        spread or moneyline (within the moneyline price limits), with positive
        expected value at the actual price. Highest chance to win wins.
        """
        t = self.thresholds
        home, away = r["home_team"], r["away_team"]
        wp, line = float(r["home_win_prob"]), r["spread_line"]
        pick_home = wp >= 0.5
        pick = home if pick_home else away
        margin = float(r["projected_margin"])
        found = []
        edge = r["spread_edge_pts"]
        if (line is not None and not pd.isna(line) and not pd.isna(edge) and edge != 0
                and self._bettable_line(line)):
            side_home = edge > 0
            p_win = r["home_cover_prob"] if side_home else r["away_cover_prob"]
            p_lose = 1.0 - p_win - r["push_prob"]
            odds = spread_odds[0] if side_home else spread_odds[1]
            odds = -110.0 if odds is None or pd.isna(odds) else float(odds)
            if p_win * _payout(odds) - p_lose > 0:
                team = home if side_home else away
                found.append(dict(market="SPREAD", team=team, odds=odds,
                                  side=format_spread(team, line if side_home else -line),
                                  chance=p_win / max(1e-9, p_win + p_lose),
                                  ticket=-line if side_home else line))
        for is_home, ml, e in ((True, r["home_ml"], r["ml_edge_home"]),
                               (False, r["away_ml"], r["ml_edge_away"])):
            if ml is None or pd.isna(ml) or pd.isna(e) or e <= 0:
                continue
            if ml < t.ml_max_favorite or ml > t.ml_max_underdog:
                continue
            p = wp if is_home else 1.0 - wp
            if p * _payout(ml) - (1.0 - p) > 0:
                team = home if is_home else away
                found.append(dict(market="MONEYLINE", team=team, odds=float(ml),
                                  side=f"{team} {ml:+.0f}", chance=p, ticket=None))
        blocked = self.no_bet_teams.get(r.get("game_id", ""), ())
        found = [f for f in found if f["team"] not in blocked]
        if not found:
            return None
        best = max(found, key=lambda c: c["chance"])
        bet_home = best["team"] == home
        model_p = wp if bet_home else 1.0 - wp
        edge_ml = r["ml_edge_home"] if bet_home else r["ml_edge_away"]
        best["bet_type"] = WITH_PICK if bet_home == pick_home else AGAINST_PICK
        best["why"] = explain_bet(
            best["market"], best["team"], pick, margin if pick_home else -margin,
            ticket=best["ticket"], odds=best["odds"], model_p=model_p,
            market_p=None if pd.isna(edge_ml) else model_p - edge_ml)
        return best

    def project_slate(self, games: pd.DataFrame, advisory: bool | None = None,
                      card_used: int = 0) -> pd.DataFrame:
        """
        Project every game in a week, sorted by edge, then apply portfolio
        limits across the slate: the weekly card (config.Staking.card_max /
        card_min), and the Kelly exposure cap when stakes are not flat.
        `card_used` = bets already published this week on games that kicked off.
        """
        rows = [self.project(g).as_row() for _, g in games.iterrows()]
        df = pd.DataFrame(rows)
        if df.empty:
            return df

        df = df.sort_values(
            "spread_edge_pts", key=lambda s: s.abs(), ascending=False
        ).reset_index(drop=True)

        advisory = ADVISORY_MODE if advisory is None else advisory

        if advisory:
            # Show the analysis, stake nothing, and say LEAN rather than BET.
            df["recommendation"] = df["recommendation"].str.replace(
                "^BET ", "LEAN ", regex=True
            )
            df["stake"] = 0.0
            return df

        df = self._weekly_card(df, games, card_used)

        # Flat stake: every bet on the card stands at the same amount. The
        # weekly cap below exists to limit Kelly-sized exposure; at a flat $5
        # it would only hide bets that qualified (Week 2: NYG +240 was cut).
        if self.staking.flat_stake:
            return df

        # Weekly exposure cap, strongest edge first.
        cap = self.staking.bankroll * self.staking.max_weekly_exposure_pct
        running = 0.0
        stakes = []
        for s in df["stake"]:
            if s <= 0:
                stakes.append(0.0)
                continue
            allowed = min(s, max(0.0, cap - running))
            if allowed < self.staking.min_bet:
                allowed = 0.0
            stakes.append(allowed)
            running += allowed
        df["stake"] = stakes

        # Clear the bet fields too. Leaving a fully specified side and price
        # next to a NO BET verdict is how a reader (or a script) ends up
        # placing a bet the model declined.
        killed = df["stake"] <= 0
        df.loc[killed, "recommendation"] = "NO BET"
        df.loc[killed, ["bet_market", "bet_side", "bet_type", "bet_why"]] = ""
        df.loc[killed, "bet_odds"] = 0.0

        return df

    def power_ratings(self) -> pd.DataFrame:
        """Current team ratings, QB included, best to worst."""
        return ratings_table(self.team_ratings)
