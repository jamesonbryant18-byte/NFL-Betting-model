"""
NFL Betting Model — config.py

TO UPDATE: every tunable in the model lives here. Nothing else is hardcoded.

Values marked [FITTED] are set by the backtest (scripts/run_backtest.py) and
should not be hand-edited — rerun the backtest instead. Values marked [YOURS]
are personal preferences and are safe to change at any time.
"""

from dataclasses import dataclass
from typing import Optional
from pathlib import Path

# ─────────────────────────────────────────────
# PATHS — resolved relative to the repo, never absolute
# ─────────────────────────────────────────────

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = REPO_ROOT / "data" / "cache"
OUTPUT_DIR = REPO_ROOT / "output"
PARAMS_FILE = REPO_ROOT / "data" / "fitted_params.json"

# ─────────────────────────────────────────────
# SEASON
# ─────────────────────────────────────────────

CURRENT_SEASON = 2026

# Seasons used to fit and validate the model. 2010+ keeps us in the modern
# scoring era while still giving ~4,300 games.
TRAIN_SEASON_START = 2010
TRAIN_SEASON_END = 2025

# ─────────────────────────────────────────────
# BANKROLL & STAKING  [YOURS]
# ─────────────────────────────────────────────

# ADVISORY MODE — turned OFF by Jameson on 2026-09-14 (decision mode).
#
# The hold-out backtest found no edge against closing lines (see README).
# In advisory mode the model computes everything but reports LEANs and stakes
# nothing. With it False the model reports BETs with half-Kelly stakes under
# the caps below. Set back to True to return to paper trading.
ADVISORY_MODE = False


@dataclass
class Staking:
    bankroll: float = 1000.00        # starting bankroll
    kelly_fraction: float = 0.50     # half-Kelly
    max_bet_pct: float = 0.025       # hard cap: 2.5% of bankroll, whatever Kelly says
    min_bet: float = 5.00            # don't bother below this
    round_to: float = 1.00           # round stakes to nearest dollar

    # Cap on total exposure across a single week's slate. Without this, a
    # model that likes 13 of 16 games happily risks a third of the bankroll
    # in an afternoon. Bets are taken strongest-edge-first until the cap binds.
    # Not applied while flat_stake is set.
    max_weekly_exposure_pct: float = 0.10

    # FLAT STAKE -- Jameson, 2026-09-30: "my stake is going to be the same
    # every single game ... Its always going to be 5 dollars." Every bet the
    # model recommends is this amount and the weekly cap above is off (it
    # used to cut qualifying bets once $100 was reached).
    #
    # WHICH bets qualify is unchanged: the edge thresholds below, plus the
    # Kelly test above -- a bet must still be worth at least min_bet at
    # half-Kelly on the $1,000 reference bankroll (full Kelly >= 1%), which
    # is what drops a 1.5-pt spread edge whose price leaves too little.
    # Kelly now only decides yes/no; it never sets the amount.
    # None restores Kelly-sized stakes and the weekly cap.
    flat_stake: Optional[float] = 5.00

    # WEEKLY CARD -- Jameson, 2026-10-07: "10 bets seems absurd ... I really
    # only want the most confident ones ... at least 4 total a week and at
    # the most like 7 or 8 ... dont force a primetime bet."
    # Qualifying bets are ranked by the model's chance the BET wins (spread
    # cover with pushes left out; moneyline win %) and the top card_max make
    # the card. Bets already published on games that kicked off count toward
    # it. 2021-25 hold-out, all qualifying -> top 7: won 52.2% -> 55.4%, ROI
    # -3.9% -> -0.7% (se ~3.5%, so not an edge). Ranking by chance did sort
    # bets the right way; ranking by biggest edge did not (top 7 by EV: 50.8%,
    # -4.4%). Under card_min qualifying (mostly playoff weeks), the closest
    # misses with positive expected value fill it, labeled as such. No
    # primetime rule. card_max None turns the card off.
    card_max: Optional[int] = 7
    card_min: int = 4


STAKING = Staking()

# ─────────────────────────────────────────────
# BET TRIGGERS  [YOURS]
# ─────────────────────────────────────────────

@dataclass
class Thresholds:
    # Spread bets are thresholded in POINTS of disagreement with the line,
    # which is the natural unit for a margin model.
    spread_min_edge_pts: float = 1.5
    spread_strong_edge_pts: float = 3.0

    # Moneyline bets are thresholded in probability, after de-vigging.
    ml_min_edge: float = 0.030
    ml_strong_edge: float = 0.060

    # Jameson's rule (2026-11-15): no moneyline favorite priced past -200
    # (was -350). Replayed as a rule it is neutral (2013-20 ROI +2.4 pts,
    # 2021-25 -1.0, both inside the noise; scripts/moneyline_favorites.py);
    # favorites past -200 ran below the model's number in both periods.
    ml_max_favorite: int = -200
    # Jameson's longshot rule (2026-09-25): no moneyline underdogs longer than
    # +250. Was +600. Even after the win-probability recalibration the model
    # still overstates +401 dogs by 3-4 points (said 16%, won 12-13%), more
    # than the 3% edge a bet needs, and its replayed +401 bets went 0-11.
    # trends.py re-tests every price bucket weekly (data/trends.json).
    ml_max_underdog: int = 250

    # Jameson's rule (2026-10-31): no spread bets at a whole number (3, 7,
    # ...); Jameson can't place them. A game on a whole number can still be a
    # moneyline bet, and "still a bet at" reports half-point numbers only.
    spread_half_points_only: bool = True

    # Jameson's rule (2026-11-04): no bets ON a team whose QB has fewer than 8
    # career starts AND fewer than 5 starts this season (either clears him, so
    # a rookie who has started 5 games is bettable). See qb_rule.py.
    qb_min_career_starts: int = 8
    qb_min_season_starts: int = 5


THRESHOLDS = Thresholds()

# ─────────────────────────────────────────────
# RATINGS ENGINE  [FITTED]
# ─────────────────────────────────────────────

@dataclass
class RatingsParams:
    # ── The four values below are FITTED. They are set to the grid-search
    # winners so this file describes the model that actually runs; the frozen
    # data/fitted_params.json should agree with them, not silently override.

    # Ridge penalty on team ratings. Higher = more shrinkage toward league
    # average, which matters enormously in the small-sample early season.
    ridge_lambda: float = 6.0

    # Exponential recency decay. Weight of a game N weeks old is decay ** N.
    recency_decay: float = 0.98

    # The regression target blends actual scoring margin with an EPA-implied
    # margin. FITTED TO ZERO: the grid search preferred pure scoring margin,
    # and accuracy degrades monotonically as this rises (10.19 -> 10.35). The
    # ridge's opponent adjustment already captures what EPA was meant to add.
    # At zero, build_dataset skips the ~14MB/season play-by-play pull entirely.
    epa_margin_weight: float = 0.0

    # Points of margin per unit of team EPA-per-play differential.
    # Fitted on 2010-2025: result = 30.6 * net_epa + 1.73
    epa_to_points: float = 30.6

    # Home-field content of the EPA-implied margin. EPA/play captures only
    # ~0.6 pts of home advantage while actual margin carries ~2.3, so the
    # EPA component must be re-centered by this intercept before blending or
    # the fitted HFA comes out about a point too low.
    epa_home_intercept: float = 1.73

    # Ridge penalty for the market-implied fit. Much smaller than the
    # performance fit: a posted spread is the market's point estimate, not a
    # noisy observation of it, so there is little to shrink away.
    market_ridge_lambda: float = 1.0

    # An offseason is worth this many weeks of recency decay. Controls how
    # much of last season carries into this one -- at decay 0.98 and 70 weeks,
    # a game from the same week last year keeps ~24% weight.
    offseason_weeks_equiv: float = 70.0

    # How much of the preseason prior comes from market-implied ratings
    # (backed out of posted spreads) vs. regressed prior-season performance.
    #
    # Set high on principle rather than fitted: in Week 1 the model has
    # literally zero information about the current season, while the market
    # has priced every trade, draft pick, retirement and depth chart. Deferring
    # to it is not timidity, it is the only defensible prior. This decays to
    # nothing as real games accumulate.
    market_prior_weight: float = 0.80

    # Games of current-season data at which the prior is fully washed out.
    prior_decay_games: float = 10.0


RATINGS = RatingsParams()

# ─────────────────────────────────────────────
# HOME FIELD  [FITTED]
# ─────────────────────────────────────────────

# League-wide home field advantage in points. Modern NFL HFA is much smaller
# than the folk-wisdom 3 points; this gets refit from the training seasons.
HFA_BASE = 1.70

# Per-team HFA deltas, added to HFA_BASE. Fitted, heavily shrunk toward zero
# because per-team home edges are mostly noise over any sample we have.
# Populated by the backtest; empty means every team gets HFA_BASE.
HFA_TEAM_DELTAS: dict = {}

# Neutral-site games (international, Super Bowl) get no home field.
NEUTRAL_HFA = 0.0

# ─────────────────────────────────────────────
# SITUATIONAL ADJUSTMENTS  [FITTED]
# ─────────────────────────────────────────────

@dataclass
class Adjustments:
    """
    Situational adjustments, all defaulting to ZERO.

    These are not zero because they were never built -- they are zero because
    they were measured against 5,431 games of closing lines and none of them
    showed mispricing at even |t| = 2. See adjustments.py for the full table
    and scripts/measure_situational.py to reproduce it.

    Set any of these nonzero only if a fresh measurement justifies it.
    """
    # ── Rest ──  measured: off-bye t=-0.44/-1.33, short week t=-0.27/-0.26
    rest_pts_per_day: float = 0.0
    rest_max_adjustment: float = 1.5
    off_bye_bonus: float = 0.0
    short_week_penalty: float = 0.0

    # ── Travel & body clock ──  measured: 2+ zone crossings t=+1.15/-1.46
    timezone_pts_per_zone: float = 0.0
    early_kickoff_west_penalty: float = 0.0
    international_travel_penalty: float = 0.0

    # ── Weather ──  measured: wind>=15 t=+0.24, wind>=20 t=-0.44, cold t=+1.33
    wind_threshold_mph: float = 15.0
    wind_margin_compression: float = 0.0
    dome_no_weather: bool = True

    # ── Late-season motivation ──  measured: wk17 t=+1.35, wk17-18 t=+1.45
    motivation_weeks: tuple = (17, 18)
    motivation_max_adjustment: float = 0.0

    # ── QB ── handled in the RATINGS fit, not here. Left for reference only.
    qb_backup_penalty: float = 0.0
    qb_max_adjustment: float = 8.0


ADJUSTMENTS = Adjustments()

# ─────────────────────────────────────────────
# MARKET / PROBABILITY  [FITTED]
# ─────────────────────────────────────────────

@dataclass
class Market:
    # Standard deviation of (actual margin - projected margin). The NFL's
    # long-run figure is ~13.2. Refit from backtest residuals.
    margin_sigma: float = 13.2

    # Use the empirical residual distribution rather than a normal curve.
    # This is what captures the spikes at 3 and 7 that a normal misses.
    use_empirical_residuals: bool = True

    # De-vig method for converting two-way odds into fair probabilities.
    # "multiplicative" (normalize to sum 1), "shin" (accounts for insider
    # money, better on lopsided markets), or "power".
    devig_method: str = "multiplicative"


MARKET = Market()

# ─────────────────────────────────────────────
# ODDS SOURCE  [YOURS]
# ─────────────────────────────────────────────

# The Odds API key, read from the environment (never commit a key).
#   export ODDS_API_KEY="..."
# Falls back to ESPN's free endpoint when unset.
ODDS_API_ENV_VAR = "ODDS_API_KEY"
ODDS_API_REGION = "us"
ODDS_API_MARKETS = "spreads,h2h"

# Books to pull. Empty list = all available; we always flag the best number.
BOOKS: list = []

# The one book Jameson bets at, all season (chosen 2026-09-25). When set, every
# line and price the model is measured against comes from this book alone --
# no consensus, no best-of-six shopping table. The ML de-vig pair is therefore
# always a matched pair from one book. None restores consensus + shopping.
MY_BOOK = "fanduel"  # or None

# Weekly self-tune: OFF since 2026-10-29 (expert review, Jameson approved).
# It learned from each team's EPA margin vs what the model projected, max 0.5
# pt a game. On top of the factors as they were (with EPA/play) it cost 0.85
# pt of straight-up accuracy on 2021-25 (about 12 picks, t -2.1): EPA counted
# twice. With EPA/play dropped it is neutral (scripts/ablation.py: SU +0.07
# pt, t 0.2; error -0.001; card ROI 0.7% -> -0.9%, noise), so it adds nothing
# and stays off. alpha 0 = off; the other settings are the version that ran
# 2026-09-25 to 10-28.
#   signal       "epa"  -- "score" is the old version
#   alpha        0.0    -- 1.0 was the live strength
#   max_game_adj 0.5    -- no game moves more than half a point
#   resid_clip   14.0   -- one game can teach at most a 14-point EPA miss
SELFTUNE = dict(signal="epa", alpha=0.0, half_life=3.0, cap=99.0,
                max_game_adj=0.5, resid_clip=14.0)

# ─────────────────────────────────────────────
# GAME FACTORS (2026-09-28, Jameson: "consider more than 3 things")
# ─────────────────────────────────────────────
# Points added to a side, per unit of each factor (home minus away):
#   inj_total     non-QB starter-equivalents out (prior-season snap share),
#                 away minus home -- per full-time starter missing
#   rt_rest_diff  rest days, home minus away, clipped to +/-7
# Weights: scripts/refit_factors.py (2026-10-29), ridge on the miss of the
# model as it runs (frozen projection + trend fix, self-tune off), fit on
# 2013-2025. Same set fit on 2013-20 only, on 2021-25 (never seen): straight
# up 65.4% -> 66.0%, margin error 9.944 -> 9.876 (t -2.6). Injuries carry it;
# rest is about neutral (its 2013-20 weight is 0.004 a day).
# Opponent-adjusted EPA/play (eff_epa, 1.191) ran Weeks 4-7 of 2026 and was
# dropped 2026-10-29: on 2021-25 it lowered card ROI +0.7% -> -2.4% and
# helped neither straight-up picks nor error. Weekly health check:
# scripts/factor_check.py.
FACTORS = dict(inj_total=0.637, rt_rest_diff=0.048)

# ─────────────────────────────────────────────
# VALIDATION BAR
# ─────────────────────────────────────────────

# The model has to clear these on held-out seasons before it's worth betting.
# -110 spread juice breaks even at 52.38%.
MIN_ATS_WIN_RATE = 0.5238
MIN_CLV_POSITIVE = True
