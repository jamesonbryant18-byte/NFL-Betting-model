# NFL Betting Model

Points-based power ratings for NFL spreads and moneylines, with walk-forward
validation and bet tracking. Built for the 2026 season.

> **Working on this with Claude?** `CLAUDE.md` is loaded automatically at the
> start of every session and carries the full context: the verdict, every dead
> end already measured, the bugs that have bitten this codebase, and the
> decisions already made. You should not have to re-explain any of it.

## Read this first

**The hold-out backtest found no edge against closing lines.** The model was
built to ship in advisory mode (LEANs, no stakes), and that default is a
finding, not a placeholder. Since 2026-09-14 it runs in decision mode by
Jameson's choice (`ADVISORY_MODE = False`, flat $5 bets, 4-7 a week); the
finding has not changed, and every report still says so.

Here is the number that matters, from 1,424 games in seasons the model's
parameters were never tuned on:

| | tuning seasons (2013-20) | hold-out (2021-25) |
|---|---|---|
| Model MAE | 10.19 pts | 10.15 pts |
| **Deployed model MAE** (what `run_week.py` runs) | — | **10.08 pts** |
| Closing line MAE | 10.02 pts | **9.76 pts** |
| ATS @ 1.5pt edge | 53.2%, +1.6% ROI | **48.6%, −7.3% ROI** |
| ATS @ 1.5pt, deployed | — | **50.1%, −4.3% ROI** |
| ATS @ 3pt edge | 53.8%, +2.7% ROI | **48.5%, −7.3% ROI** |
| Moneyline @ 3% edge | — | **38.8%, −9.5% ROI** |

The "deployed" rows matter because they describe `NFLModel` with market-prior
blending — the object `run_week.py` actually constructs. An earlier version of
this backtest validated a bare ridge fit while the weekly script shipped
something else, so the headline number described an estimator nobody ran.

On the seasons used for tuning, this looks like a winning model. On unseen
seasons it loses money at every threshold. That gap is what overfitting looks
like, and it is the single most useful thing this repository produced.

The decisive test — regressing actual results on both the closing line and the
model's projection — gives the model an incremental coefficient of **−0.018
(t = −0.1)** out of sample. Zero. Every piece of information in the model is
already in the line.

**Update 2026-10-31: the model as it runs today** (market prior, the one trend
fix, injuries + rest factors, win-% correction), replayed by
`scripts/replay_deployed.py` with everything fit on 2013-20 and the win %
walk-forward (each season from earlier seasons only): MAE **9.88** vs the
line's 9.76, straight up 66.1% vs 66.5% for taking the favorite, the weekly card
at closing prices −1.8% ROI (SE 4.0%) on 594 bets (half-point and QB rules in), incremental coefficient
**+0.34 (t 1.86)**: a hint of information beyond the line, not proven. Some
design choices were made after looking at 2021-25, so it flatters the model a
little; 2026 live is the only untouched test. The table above is the original
validation and is kept as history.

Turning this into a bet-placing system takes one line (`ADVISORY_MODE = False`
in `src/nflmodel/config.py`). Nothing in the code stops you. But you would be
betting on a model that has been measured and does not beat the market, and
you should know that before you do it rather than after.

## A leak worth documenting

While validating the deployed path, the market-prior blend briefly reported
**56.5% ATS on the hold-out with z > 2** — a result that would have looked like
a genuine, bettable edge.

It was a bug. `fit_market_ratings` was being called without its as-of cutoff, so
replaying a completed season let the preseason prior see every closing line in
that year, including games that had not happened at the simulated moment. The
leak moved ratings by 0.8 points and manufactured the entire result. With the
cutoff applied the same configuration gives 50.1% and −4.3% ROI.

Two things are worth taking from that. First, a leak does not announce itself —
it announces success, which is exactly when scrutiny is weakest. Second, the
fix that introduced it was a `str.replace` that silently matched nothing;
`tests/test_model.py::test_deployed_model_is_leak_free` now asserts the full
deployed path is invariant to whether future games exist in the input, because
a comment claiming leak-freedom is worth nothing.

## What it does

```
team + QB power ratings  →  projected margin  →  cover / win probabilities
                                              →  compare vs de-vigged market
                                              →  edge  →  Kelly stake
```

- **Ratings** are ridge-regularized least squares over every game, so they are
  opponent-adjusted. Fit in points: a rating of +4.0 means four points better
  than an average team on a neutral field.
- **Quarterbacks** are fit jointly with teams rather than bolted on. About 15%
  of team-games are started by a non-primary QB and that swing is worth ~6
  points — bigger than home field. Decomposing them improved out-of-sample MAE
  by 0.096 pts.
- **Home field** is fitted at ~2.1 points across 1999-2025, not the folklore 3.
  The fanless 2020 season came in at 0.17, which is good evidence the effect is
  really crowd. The live fit weights recent games most, so it runs lower in
  2026 (about 1.3).
- **Early season** defers to ratings backed out of posted spreads. In Week 1
  the model has seen no 2026 football while the market has priced every
  offseason move; without this the model invents 5-point edges out of its own
  ignorance. The deference decays as real games accumulate.
- **De-vigging** happens before any edge is computed, using multiplicative,
  power, or Shin's method. Two sides at −110 sum to 104.8%; comparing a model
  against raw implied odds measures edge against a price shaded against you.
- **Key numbers are modeled explicitly**, by exponential tilting of the
  empirical margin distribution: start from the observed frequency of every
  integer margin, then tilt it to the mean this game projects. Tilting shifts
  the mean without smearing the shape, so the spikes survive. Football scores
  in 3s and 7s — a game lands on exactly 3 about **4.7x** as often as on 4, and
  the model reproduces 3.5x of that. Adding noise to a continuous projection
  and rounding, which is what this did first, reports a flat push probability
  at every line and is wrong by roughly 9x on a three-point spread.
- **Live odds across six books** via `src/nflmodel/odds.py` (Action Network,
  keyless), with ESPN as a DraftKings cross-check. Line shopping runs behind a
  median-deviation guard: on a live Week 1 slate one book's feed was
  sign-inverted and unguarded shopping reported a **phantom 3.0-point better
  line**, which at a 1.5pt threshold manufactures a bet out of a data error.

## Using it week to week

The loop starts with grading last week, not with picking this week:

```bash
.venv/bin/python -W ignore scripts/review_week.py   # grade last week FIRST
.venv/bin/python -W ignore scripts/run_week.py      # then build the new slate
```

Every week's picks are archived to `picks/<season>/` and tracked in git, scored
later exactly as published rather than rebuilt. `review_week.py` prints each
result next to the range an unchanged model would produce, because a 16-game
week cannot distinguish a good model from a bad one and tuning on it destroys
the model. It reports process errors — a wrong starting quarterback, a missing
game — separately, because those are worth fixing whether or not the pick won.

Full procedure in [OPERATING.md](OPERATING.md).


See **[OPERATING.md](OPERATING.md)** for the weekly procedure, what to log, and
the decision gate that determines whether this is ever worth betting.

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python scripts/run_backtest.py          # validate + freeze params
.venv/bin/python scripts/run_week.py              # this week's slate
.venv/bin/python scripts/run_week.py --week 5     # a specific week
.venv/bin/python -m pytest tests/ -q              # 18 invariant tests
```

Output lands in `output/` as a terminal report, a CSV, and an Excel workbook.

## What was tested and rejected

Situational adjustments were measured against 5,431 games of closing lines
from 2006-2025. The test is not "does this factor affect the game" — of course
rest and weather do, and the market knows. The test is whether the market
*misprices* it, because that residual is the only place edge can live.

| factor | ATS residual | t |
|---|---|---|
| home off bye | −0.27 | −0.44 |
| away off bye | −0.94 | −1.33 |
| short week (either side) | −0.21 / −0.20 | −0.27 / −0.26 |
| wind ≥ 15 mph | +0.16 | +0.24 |
| cold < 32°F | +1.13 | +1.33 |
| away travelled east / west 2+ zones | −0.73 / +0.56 | −1.46 / +1.15 |
| Week 17 | +1.03 | +1.35 |
| divisional game | −0.36 | −1.23 |
| favorite of 10+ | +0.71 | +1.48 |

Not one reaches |t| = 2. Across ~15 hypotheses you would expect a couple of
false positives at that bar by chance, and there were none — so this is not
"underpowered, probably real". The market's overall mean residual is −0.04
points, unbiased to four hundredths of a point over two decades.

All of these therefore ship at **zero**. They are not missing; they were tested
and rejected. Rerun `scripts/measure_situational.py` each offseason.

**EPA was also rejected.** The regression target was designed to blend scoring
margin with EPA-implied margin. Grid search says use none of it — MAE degrades
monotonically as EPA weight rises (10.19 → 10.23 → 10.29 → 10.35). The ridge's
opponent adjustment already captures what EPA was meant to add. The code stays
parameterized so this is one config value away if it ever changes.

**Separate offense/defense ratings were rejected.** Fitting a team's offense
and defense as distinct parameters moved hold-out MAE by 0.0014 (paired
t = -0.08) — a no-op. Worth understanding why: in a *margin* regression the
offense and defense columns are algebraically identical, so the split is only
even identified when fitting points-scored, and there it adds nothing.

**Blowout dampening was rejected.** Capping margin-of-victory helped 0.023 pts
(t = -1.83, not significant), and its premise is backwards anyway — the
baseline's OLS slope on the tuning seasons is 1.087, meaning the model is
*under*-confident, not inflated by blowouts.

**480 subset hypotheses were tested. Zero survived.** Spread magnitude,
home/away dog, week ranges, divisional, primetime, dome/outdoor, rest, season,
and which side the model picked — none clears Bonferroni, BH-FDR, or a
permutation max-z test. Only 1 of 48 subsets beats break-even in both eras
where 12 would be expected if the model were genuinely bettable, and
tuning-selected subsets have **zero** predictive value out of sample (r = -0.03).
The model is below break-even across essentially the whole market, not merely
on average. Subset filtering cannot rescue it.

**The most decisive single result:** fitting a model directly to
`result - spread_line` — the beat-the-line target — drives the optimal ridge
penalty to infinity *even on the tuning seasons*. Where overfitting is not just
allowed but rewarded, the best available action is still to not deviate from
the closing line at all. And the blend curve says the same thing in one line:
the tuning-optimal amount of this model to mix into the closing line makes the
hold-out **worse** than the raw line. The optimal weight is zero.

## The benchmark, and why openers do not rescue it

Every number here is measured against **closing** lines. That provenance is
verified, not assumed: against Sportsbook Reviews Online's open/close archives
(3,766 games, 2007-2021), nflverse's `spread_line` sits **0.27 points from the
close and 1.33 points from the open**, matching the close exactly 61% of the
time versus 20% for the open.

It is tempting to think betting Tuesday openers instead of Sunday closers
would rescue the model. It would not, and the number is small enough to say so
flatly: **the entire open-to-close accuracy gap is 0.14 points of MAE** (10.50
vs 10.35). The model is 0.39 points worse than the close. Openers close about
a third of that deficit — the model still loses to an opening line on raw
accuracy, in both the tuning and hold-out samples.

An ATS simulation against openers superficially looks profitable (55.3%, +5.4%
ROI at a 3pt edge over 2013-2021). **That is a false positive** and it is worth
naming why, because it is the exact trap this project is built to avoid: those
seasons are mostly the tuning window, no threshold reaches p < 0.05, the clean
2021 hold-out gives 49.70% and -5.09% ROI, and the "edge" is substantially just
predicting the market's own open-to-close move (slope +0.349, t = +21.7).

So: no demonstrated edge at any line, opening or closing.

The cheap way to keep testing is CLV — log the model's leans and the number
available when you see them, and compare against the close. Positive CLV over a
few dozen games is real evidence. That costs nothing to run, and it is what the
tracker's CLV columns are for.

## Line shopping is worth more than the model

Real spread juice ranges from about **+100 to -133**, not a flat -110, and half
a point of spread is worth more than anything these ratings can find. The model
has been measured at zero incremental signal; the number you get filled at has
not. If you want an edge in this project, that is where it is — which is the
argument for an Odds API key and multi-book coverage, not for more feature
engineering.

## Layout

```
src/nflmodel/
  config.py       every tunable, nothing hardcoded elsewhere
  data.py         nflverse fetch + cache (schedules, closing lines, QBs, EPA)
  ratings.py      ridge power ratings, QB decomposition, market-implied fit
  market.py       odds conversion, de-vigging, margin→probability, Kelly
  adjustments.py  situational factors (all measured to zero — read the header)
  model.py        the prediction pipeline
  backtest.py     walk-forward validation
  odds.py         live multi-book odds + guarded line shopping
  depth.py        who is starting at quarterback, four sources deep
  espn.py         live rosters and injury designations
  roster.py       availability, and the injury-burden term (ships at zero)
  teamstats.py    records, point differential, rosters and injured lists
  archive.py      the tracked record of what was published, when
  betlog.py       reading and merging the hand-entered bet tracker
  history.py      grading every archived pick and lean
  report.py       the straight-up ranking
  excel.py        workbook builder
scripts/
  tune.py                 grid search on tuning seasons only
  run_backtest.py         hold-out validation, freezes parameters
  run_week.py             weekly slate + workbook
  review_week.py          grade last week before making new picks
  measure_situational.py  re-test situational factors
  measure_injuries.py     re-test the injury-burden term
```

## The workbook

`run_week.py` writes `output/NFL_Model_<season>_Week<NN>.xlsx`:

| sheet | what it answers |
|---|---|
| **Picks** | who wins every game, ranked by confidence, with the assumed starting QBs |
| **Weekly Slate** | date, kickoff, moneylines, spread, total, model line, edge, verdict |
| **Model Picks %** | model win probability per side against the de-vigged market price |
| **Game Detail** | pick a game from a dropdown; see the ratings, QB terms, home field, market prior, cover/push and moneyline edges behind it |
| **Team Stats** | record, points for/against, differential, ATS, rating, starting QB, roster by position group, injured list with expected returns |
| **Power Ratings** | the fitted ratings entering the week |
| **Bet Tracker** | what you would take and the number you saw; CLV and P&L calculate |
| **Bet Log** | every pick and lean ever published, graded, with running accuracy overall and by tier |
| **Rosters / Injuries** | the player-level detail, one row each, filterable |
| **Reference & Glossary** | what every term means, and what the validation actually found |

Every sheet has a frozen header and a filter. The Bet Tracker is the only
irreplaceable thing in the workbook: it is merged across every weekly file and
mirrored to `data/bet_log.csv`, so re-running never loses a hand-entered bet.

Rosters and injuries come from ESPN with nflverse as a fallback, and reach
nothing but the display — the model has exactly one player-level term, the
quarterback.

## Data

All free, no API keys required:
- `nflverse/nfldata` — schedules, closing spreads and moneylines, rest days,
  weather, starting QBs, 1999-present
- `nflverse-data` — play-by-play with EPA, 1999-present

## Parameter reference

**Fitted** by grid search on the tuning seasons only (`scripts/tune.py`), then
frozen to `data/fitted_params.json`. Only these four plus `qb_lambda` are
frozen — everything else belongs to `config.py` and must not be overridden:

| parameter | value | meaning |
|---|---|---|
| `ridge_lambda` | 6 | shrinkage on team ratings; interior optimum |
| `recency_decay` | 0.98 | per-week weight decay |
| `epa_margin_weight` | 0.0 | EPA share of the target — fitted to zero |
| `offseason_weeks_equiv` | 70 | offseason gap; last season keeps ~24% weight |
| `qb_lambda` | 20 | shrinkage on QB ratings (heavier — less data each) |

**Judgment calls**, set on reasoning rather than fit:

| parameter | value | why |
|---|---|---|
| `market_prior_weight` | 0.80 | Week 1 the model has seen no current-season football; the market has priced every offseason move |
| `prior_decay_games` | 10 | market prior halves after ~10 games |
| `market_ridge_lambda` | 1.0 | a posted spread is the market's point estimate, not a noisy observation of it |
| `kelly_fraction` | 0.50 | ~¾ the growth of full Kelly at half the volatility |
| `max_bet_pct` | 0.025 | hard per-bet cap |
| `max_weekly_exposure_pct` | 0.10 | without it a model that likes 13 of 16 games risks a third of bankroll in an afternoon |
| `spread_min_edge_pts` | 1.5 | points is the natural unit for a margin model |

**Measured constants:** `epa_to_points` 30.6 and `epa_home_intercept` 1.73
(from `result = 30.6·net_epa + 1.73`); `margin_sigma` 13.2 (residual SD vs the
closing line, 1999-2025); `HFA_BASE` 1.70, refit every week (about 2.1 over
1999-2025; about 1.3 live in 2026, recency-weighted).

## Bugs found and fixed

A 54-agent adversarial audit ran on 2026-08-30. Every finding below was
independently verified before being acted on. Recorded because several were
silent, and silent bugs recur.

| severity | bug | consequence |
|---|---|---|
| critical | Every displayed spread had the sign inverted | Printed `DET +7.0` for a 7-point favorite — the opposite side of every game |
| critical | Market prior called without its as-of cutoff | Leaked a full season of closing lines; **fabricated a 56.5% ATS hold-out at z > 2** |
| critical | QB decomposition inert in live output | QB names only exist for played games, so both sides fell to replacement and cancelled |
| critical | Weekly re-run rebuilt the workbook from scratch | Destroyed every hand-logged bet on the Sunday run |
| critical | CLV computed on price only | Read exactly 0.00% for a spread bet that moved two points across the key number 3 |
| high | Backtest validated a different estimator than `run_week.py` ships | Headline number described a model nobody ran |
| high | Push/cover probabilities blind to key numbers | Flat ~3.3% push at every line; reality is ~9× more at 3 than 4 |
| medium | Whole dataclass frozen to `fitted_params.json` | `market_prior_weight` silently ran at a stale 0.5, not 0.80 |
| medium | Spread bets assumed a flat −110 | Real juice is +100 to −133; reported ROI was slightly pessimistic |
| medium | `weather_adjustment` returned a fixed negative | Pushed away-favored games *away* from zero — opposite of its docstring |
| medium | `NO BET` rows kept a populated side and price | A reader or script could place a bet the model declined |
| low | Moneyline leans graded on spread edge | Every one stamped "Low" confidence |
| low | Timezone labels swapped in `measure_situational.py` | Would attribute future signal to the wrong direction |

Two lessons worth keeping. **A leak announces itself as success, not as a
bug** — which is exactly when scrutiny is weakest. And a `str.replace` that
matched the wrong indentation once silently no-opped, so a fix was claimed in a
commit message that had never landed; assert edits apply.

## Honest limits

- A 53% ATS model needs several hundred bets before its win rate is
  distinguishable from noise. Judge by CLV first and P&L much later.
- Ratings are relative and fitted; they are not truth, and Week 1 ratings in
  particular are mostly the market's opinion wearing the model's clothes.
- Staking rules control the *rate* of ruin. They do not remove it.
