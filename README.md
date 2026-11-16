# NFL Betting Model

Points-based power ratings for NFL spreads and moneylines, with a walk-forward
replay, a weekly card of bets, and a record of everything it has published.
Built for the 2026 season.

> **Working on this with Claude?** `CLAUDE.md` is loaded at the start of every
> session: where things stand, the verdict, the bugs that have bitten this
> code, and the decisions already made.

## Read this first

**The model has no demonstrated edge against NFL closing lines.** It was built
to ship in advisory mode (LEANs, no stakes), and that default is a finding, not
a placeholder. Since 2026-09-14 it runs in decision mode by Jameson's choice
(`ADVISORY_MODE = False`, flat $5 bets, 4-7 a week). The finding has not
changed, and every report the model prints still says so.

The model as it runs today, replayed on 2021-25 with everything fit on 2013-20
(`scripts/replay_deployed.py`, 1,424 games):

| | model | benchmark |
|---|---|---|
| Straight-up winners | 66.1% | 66.5% taking every favorite |
| Margin error (MAE) | 9.83 pts | 9.76 closing line |
| Win-probability error (Brier) | 0.2148 | 0.2115 closing moneyline |
| Weekly card at closing prices | −3.8% ROI (SE 4.6%), 457 bets | break-even |
| Information beyond the line | +0.30 (t 1.3) | 0 = none; a hint, not proven |

Some design choices were made after looking at 2021-25, so those numbers
flatter the model a little (the script also prints the replay without the
trend check's 2021+ pruning whenever that pruning removes something; today it
removes nothing). The 2026 season, live, is the only untouched
test: through Week 9 the model's bets were worth 2.7% less than FanDuel's
closing price on average, which is about the bookmaker's cut.

The first validation in August 2026 looked like a winner on the tuning seasons
(53.2% against the spread) and lost on the hold-out (48.6%). That gap is what
overfitting looks like. The original numbers, a leak that briefly faked a 56.5%
result, and the audit's bug list are in
[docs/ORIGINAL_VALIDATION.md](docs/ORIGINAL_VALIDATION.md).

## What it does

```
team + QB power ratings  →  projected margin  →  cover / win probabilities
                                              →  compare vs de-vigged FanDuel price
                                              →  edge  →  the weekly card
```

- **Ratings** are ridge-regularized least squares over every game, so they are
  opponent-adjusted and in points: +4.0 means four points better than an average
  team on a neutral field. Refit every week with recent games weighted most.
- **Quarterbacks** are fit jointly with teams. About 15% of team-games are
  started by a non-primary QB and that swing is worth about 6 points, more than
  home field.
- **Home field** is fitted, about 2.1 points over 1999-2025 and lower in the
  recency-weighted live fit.
- **Early season** leans on ratings backed out of posted spreads, because in
  Week 1 the market has priced every offseason move and the model has seen no
  football. The lean decays as games accumulate.
- **Trend fixes**: the model is pulled toward the line in proportion to how far
  it disagrees, up to 1.5 points at a 3-point gap; and favorites get about a
  point in Week 15 and later. These are the only "reasons the model keeps
  missing" that held in both 2013-20 and 2021+ (`data/trends.json`, re-checked
  weekly).
- **Game factors**: non-QB injuries (the one piece with real hold-out evidence)
  and rest days.
- **Probabilities** come from tilting the real distribution of NFL margins to
  each game's projected mean, which keeps the spikes at 3 and 7. Win % is then
  recalibrated, with a correction for long underdogs.
- **Edges** are measured against the de-vigged two-sided price from one book.
- **The weekly card**: qualifying bets ranked by their own chance to win, top 7
  kept, at least 4. Jameson's rules on top: FanDuel only, spreads and moneylines
  only, $5 a bet, no whole-number spreads, no moneyline underdog past +250 or favorite past
  −200, no
  bet on a team whose quarterback has under 8 career starts and under 5 this
  season. Every bet prints the range of lines and prices at which it is still
  a bet.

Every setting is in `src/nflmodel/config.py`.

## Using it week to week

Grading comes before picking:

```bash
.venv/bin/python -W ignore scripts/review_week.py   # grade and lock last week
.venv/bin/python -W ignore scripts/miss_report.py   # re-check the trend fixes
.venv/bin/python -W ignore scripts/run_week.py      # build the new week
```

Every week's picks are archived to `picks/<season>/` and scored later exactly
as published, never rebuilt. The review grades the model on its own card and
asks whether it was good or lucky: its record against what the closing price
expected, and the value of each bet at the price taken. The full procedure,
including the game-day roster run, is in [OPERATING.md](OPERATING.md).

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python -W ignore scripts/run_week.py            # this week's picks and workbook
.venv/bin/python -W ignore scripts/run_week.py --week 5   # a specific week
.venv/bin/python -W ignore scripts/replay_deployed.py     # the hold-out scorecard
.venv/bin/python -W ignore -m pytest tests/ -q            # the test suite
```

Output lands in `output/` (not tracked): a terminal report, CSVs and the Excel
workbook. All data is free and needs no API key: nflverse schedules, closing
lines, play-by-play, rosters and depth charts; ESPN rosters and injuries;
FanDuel prices through Action Network; Open-Meteo forecasts.

## Where everything is

| Document | What it is for |
|---|---|
| `README.md` | This overview |
| `CLAUDE.md` | Context for a working session: current state, gotchas, decisions |
| `OPERATING.md` | The weekly procedure, step by step |
| `IMPROVEMENT.md` | How a change earns its place, and the log of every change tested |
| `expert-review/REFERENCE.md` | Everything researched, graded and tested, in one document; `test_database.csv` has one row per test |
| `docs/HISTORY.md` | The dated session log |
| `docs/ORIGINAL_VALIDATION.md` | The August 2026 validation, rejected ideas and audit |

```
src/nflmodel/
  config.py          every setting
  data.py            nflverse fetch and cache
  ratings.py         ridge power ratings, QB fit, market-implied prior
  model.py           the prediction pipeline, bet rules, the weekly card
  market.py          odds conversion, de-vigging, margin → probability
  trends.py          the miss-trend checker and the fixes it confirms
  factors.py         game factors (injuries, rest) and the candidates tested
  qb_rule.py         no bets on a team with an inexperienced quarterback
  depth.py           who is starting at quarterback, four sources deep
  roster.py espn.py teamstats.py   availability, rosters, injuries, team records
  shop.py odds.py    live prices (FanDuel live; six-book code kept, unused)
  weather.py         kickoff forecasts and weather history
  archive.py         the tracked record of what was published, and when
  closing.py         closing lines, recorded once a week is final
  history.py         grading every archived pick and bet
  scorecard.py       good or lucky: the model's card against the close
  replay.py          the one canonical replay of the model as it runs
  backtest.py        the original walk-forward validation
  report.py          the straight-up ranking
  excel.py           the workbook
  betlog.py workbook_guard.py      his Bet Tracker, carried and protected
  adjustments.py selftune.py       tested and switched off (kept for the record)

scripts/
  weekly      run_week.py  review_week.py  miss_report.py  factor_check.py
              grade.py  bet_ledger.py
  the replay  replay_deployed.py  ablation.py  refit_factors.py
              build_base_projections.py  build_structural_bases.py
  one-off tests (each answers one question; results in IMPROVEMENT.md)
              design_checks.py  half_point_rule.py  backup_qb_rule.py
              moneyline_favorites.py  factor_lab.py  adjust_lab.py
              selftune_sweep.py  weather_style_test.py  measure_injuries.py
              measure_situational.py  fetch_weather_history.py
  original    tune.py  run_backtest.py

data/         fitted parameters, trend fixes, the season scorecard, the model's
              graded bet ledger, and a backup of the hand-entered bet log
picks/        every week's published picks, bets and closing lines (tracked)
expert-review/  the outside-expert reviews: research, rubric, grades, fixes
tests/        the test suite
```

## The workbook

`run_week.py` writes `output/NFL_Model_<season>_Week<NN>.xlsx`:

| sheet | what it answers |
|---|---|
| **This Week's Bets** | the card: bet, price, the bet's own chance, and the range of lines at which it is still a bet |
| **Picks** | who wins every game, ranked by confidence, with the assumed starting QBs |
| **Weekly Slate** | kickoff, moneylines, spread, model line, edge, weather, verdict |
| **Model Picks %** | model win probability per side against the de-vigged market price |
| **Game Detail** | pick a game from a dropdown; see what drives the number, team by team |
| **Team Stats / Power Ratings** | records, ratings, starting QB, roster, injured list |
| **Bet Tracker** | Jameson's own sheet: his bets, results, CLV, and his charts |
| **Bet Log** | every pick and bet the model has published, graded, against the favorite and the close |
| **Miss Report** | the reasons the model keeps missing, and which are fixed |
| **Rosters / Injuries** | player-level detail |
| **Reference & Glossary** | what every term means, and what the validation found |

The Bet Tracker is carried into each new week's workbook exactly as it was
saved, and mirrored to `data/bet_log.csv`.

## Honest limits

- A 53% bettor needs several hundred bets before the win rate separates from
  luck. Judge the bets by their value at the closing price first and the
  record much later.
- The closing line is more accurate than the model, and taking every favorite
  picks about as many winners.
- Early-season ratings are mostly the market's opinion.
- The model underprices the loss of a long-time starting quarterback; the QB
  rule stops the bets that came from it, not the underlying miss.
