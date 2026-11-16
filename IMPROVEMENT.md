# How this model improves

> The short version: the model grades every prediction it has ever made, every
> week, and hunts for patterns in its mistakes. Patterns that survive a
> multiple-comparison correction become *candidates*. A candidate only becomes
> a change if it improves accuracy on seasons it was not discovered in. Most
> candidates die there, and that is the system working.

This document exists because "the model should be constantly improving" is
correct, and because the obvious way to do it — see what missed on Sunday,
adjust on Monday — makes the model measurably worse. Both of those statements
are demonstrated below with numbers from this repo.

---

## What already updates on its own

Every weekly run refits the ratings on **every game ever played**, through last
week, with an exponential recency weight (`recency_decay = 0.98`). Nothing is
stale, nothing is manual. A team that has been better than expected for a
month already carries a higher rating by the time it is projected again.

That is the legitimate form of learning from results: more data, refit from
scratch, no human in the loop. It happens automatically in
`scripts/run_week.py` and needs no permission.

What does **not** move on its own is the tuning — ridge penalty, recency
decay, home field, the QB term, bet thresholds. Those change only through the
protocol below.

---

## The weekly grade

```bash
.venv/bin/python -W ignore scripts/grade.py --save
```

Every prediction published this season, graded, whether or not a bet was ever
placed. Wagering is a downstream decision; accuracy is the product.

| section | question it answers |
|---|---|
| Straight up | how many picked winners actually won |
| Average error | how many points off the projected margin was |
| **Closing line error** | **the same number for the market — the benchmark** |
| Directional bias | does it lean home or away overall |
| Calibration | when it says 65%, does 65% happen |
| Value picks | the record of picks that disagreed with a price |
| Biggest misses | the games to actually look at |

The benchmark line is the one that matters. Being 11.8 points off is not good
or bad in isolation — NFL scores are violent. It is good or bad relative to
the closing line's error on the same games, because that is the number you
would have to beat to have an edge.

`--save` appends to `data/scorecard.json` so the season accumulates.

---

## The systematic error hunt

```bash
.venv/bin/python -W ignore scripts/grade.py --diagnose --scope all
```

A single week is noise. The hunt therefore runs over **walk-forward
predictions across 2010-2025** — every game, each one predicted using only
data that existed before it kicked off — and splits the errors into segments:
home favorites, dogs, spread buckets, divisional games, rest, dome/outdoors,
weather, early/late season, and which side the model disagreed with the line
on.

For each segment it reports the mean signed error, a t-statistic, and a
p-value, then applies **Benjamini-Hochberg at FDR 5%**. That correction is not
bureaucracy. Testing 22 segments at p<0.05 produces about one "significant"
result by chance every single time. Without the correction this script would
manufacture a discovery every week, forever.

### Reading a flag correctly

Two of the segments that flag are **artifacts by construction**, and knowing
this prevents a wasted month:

- `model likes home` (+1.71) and `model likes away` (-1.85) condition on the
  *sign of the model's own deviation*. Conditioning on your own error's
  direction guarantees apparent bias in that direction. It is the winner's
  curse, not a finding.
- `home favorite` / `home underdog` condition on the line, which correlates
  with the same thing.

What all of them actually encode is one claim: *the model's deviations from
the market are too large.* That claim is testable, so it was tested.

---

## The bar a change must clear

A candidate is a hypothesis, not a fix. Promoting one requires all four:

1. **State it as a correction before testing it.** Written down, with a sign
   and a magnitude. No fishing for the version that works.
2. **Fit it only on the discovery block.** Never on the seasons that will
   judge it.
3. **Improve out-of-sample accuracy** on seasons it was not discovered in —
   `scripts/run_backtest.py` (2021-2025 hold-out) or
   `scripts/selftune_sweep.py`.
4. **Log the result either way**, below. Rejected ideas are the most valuable
   content in this repo, because they stop the same idea being re-proposed
   every season.

Weekly results never clear this bar. At a true 53% ATS rate it takes roughly
1,100 bets for a win rate to separate from a coin flip. At ~9 value picks a
week that is over six seasons. A 16-game week moves a percentage by six points
on one result, and the adjustment it tempts you into will always be in the
direction that felt worst on Sunday.

---

## Log of tested candidates

Newest first. Each heading carries the verdict on its date; where a later entry
reversed it, the heading says so. What is live today is in `CLAUDE.md` section 0,
and every test has one row in `expert-review/test_database.csv`.

### SHIPPED — ramped trend pull, and Jameson's -200 favorite cap (2026-11-15)

After round 3 Jameson asked for the -200 cap ("that's kinda what we have been
doing recently") and for any change that could help the items the review left
open. Two changes, both through the canonical replay:

**The trend pull is a ramp, not a switch.** It used to pull 1.5 toward the line
only when the model was 3+ points off, so a 2.9-pt gap was untouched and a
3.0-pt gap was halved. Now the pull is half a point per point of disagreement,
full 1.5 at 3+ (`trends.FAR_FULL_AT`). Same cap, chosen on 2013-20.

| | 2013-20 | 2021-25 |
|---|---|---|
| margin error, switch -> ramp | 10.044 -> 10.012 (t -2.1) | 9.876 -> 9.833 (t -2.4) |
| straight up | 66.01% -> 66.01% | 66.06% -> 66.27% (t +0.4) |
| Brier | 0.2116 -> 0.2107 | 0.2158 -> 0.2146 |
| picks against the favorite | 81 of 175 -> 46 of 105 | 52 of 110 -> 30 of 63 |

It was tested and left out on 2026-10-31 because the replayed card looked worse
(inside the noise) and because the trend gate then turned on "favorites in week
15+". Both are still true and both are stated here: with the ramp the gate
keeps that second fix (+1.0 for the favorite, Week 15 on; 2013-20 chose it and
2021+ no longer prunes it). As the gate ships it: 2021-25 straight up 66.13%
(favorite 66.48%), error 9.834, calibration slope 0.957, and the 80-85% band
that failed (82% called, 74% won) now reads 82% called, 82% won on 91 games;
the widest band is 77% called, 72% won (152 games, 1.5 SE). The late-season
fix is neutral on error and does nothing until Week 15: re-check it in the
Week 14 report.

**No moneyline favorite past -200** (`THRESHOLDS.ml_max_favorite`, was -350).
Replayed as a rule with the card refilling (`scripts/moneyline_favorites.py`):
2013-20 ROI +7.15% -> +9.50%; 2021-25 -1.81% -> -2.84%. Neutral; his rule, like
the +250 underdog cap.

**The card with both**: 2021-25, 457 bets, ROI -3.82% (SE 4.59%); 2013-20, 707
bets, +8.24% (SE 3.84%). Fewer bets (about 4-5 a week before filler) and no
evidence of profit either way: the hold-out point estimate is lower than
before (-1.81% on 594) and well inside the noise. The gain is accuracy, not
betting value.

### EXPERT REVIEW, round 3 — nine live weeks, a depth-chart bug (2026-11-15)

A third fresh grader, same locked rubric, Weeks 1-9 locked. Shipped:

- **Depth chart reader.** A chart QB1 with no NFL games was dropped without a
  word (the game file's older name stayed), and snapshots were cut off at the
  week's first kickoff, so a Sunday run read Wednesday's chart. 2026 Week 10
  priced ARI with Minshew (Beck started) and MIA with Willis (McCord started);
  ARI +9.5 was bet and the QB rule would have blocked it. Both fixed
  (`depth.resolve_starters`, `depth.kickoff_cutoffs`). Live runs only: the
  hold-out replay uses actual starters.
- **The hold-out without the 2021+ pruning** (`replay.unpruned_state`, printed
  by `replay_deployed.py`): the trend gate drops `late_season_favorite` because
  it hurts 2021+. Keeping what 2013-20 alone chose: SU 65.77% (vs 66.06%),
  error 9.893 (vs 9.876), card 579 bets -2.37% (vs 594, -1.81%). Quote both.
- **Moneyline favorites, both periods** (`scripts/moneyline_favorites.py`):
  2013-20 400 bets +2.86% (SE 3.81); 2021-25 232 bets -13.32% (SE 5.22).
  Past -200: -3.40% and -10.01%, neither significant. REJECTED as a rule: it
  holds only on the hold-out, so shipping it would be fitting to the test.
- The run names broken formulas on his tracker; ledger gains
  `p_market_at_bet` and `odds_source`; the Monday night re-price is a real run.

Live value at the price taken through Week 9: -2.71% a bet (SE 0.68, t -4.0,
58 bets). Line movement is slightly for the model (+0.33 spread points), about
a fifth of the vig. Still no edge.

### The QB rule and Bet Range (2026-11-04) — SHIPPED, Jameson's calls

**QB rule** (`qb_rule.py`): no bets ON a team whose QB has under 8 career starts
AND under 5 this season. He set the 5-start clause so a rookie who has played
is bettable. Replayed (`backup_qb_rule.py` part 3, card refills):

| period | rule off | rule on | difference |
|---|---|---|---|
| 2013-20 | 979 bets, +5.57% | 942 bets, +7.15% (SE 3.20) | +12.8 units (t +0.94) |
| 2021-25 | 628 bets, -2.76% | 594 bets, -1.81% (SE 3.97) | +6.6 units (t +0.61) |

A guardrail, not an edge. Its live 2026 bets would have been 2-4-1, -$10.82.
It applies in the canonical replay too, so `replay.card()` with no `model` is
the rule on; pass `NFLModel()` for off.

**Bet Range** (`NFLModel.bet_range`): he declined the flat -120 limit (test 72)
and asked for each bet's own range. `project()` is re-run at each number and
price, so all live rules apply. A number's limit is at least as generous as the
number below it, because the trend pull's 3-pt switch can otherwise show a better
number with a tighter price. Limits come from the model's chance, and the model
runs high (2013-25 spreads said 57.6%, won 54.6%; 2021-25 moneylines said 60.0%,
won 50.3%), so they are where it says bet, not proven profit. Alt lines have no
closing-price history here, so the rungs above the bet's own number are untested.

### Why the model kept betting PHI; "no bets on a backup QB" (2026-11-02) — superseded by the rule above

Jameson asked why the model keeps betting the Eagles. The card bet PHI three
straight weeks after Hurts went out, all with Tanner McKee: Week 6 +3.5,
Week 7 +4.5, Week 8 +5.5. PHI lost by 11, 17 and 17.
`scripts/backup_qb_rule.py`; output in `expert-review/backup-qb-rule/`.

**The cause.** Team and QB are fit jointly. Hurts has started almost every PHI
game since 2021, so the fit cannot separate Hurts from the team: most of Hurts's
value sits in PHI's team rating, and Hurts alone is worth +0.3 to +0.9.
McKee has too few starts for an individual rating and gets the pooled
replacement level (-2.4 to -3.3). So the model priced Hurts -> McKee at 2.6
pts in Week 6 and 4.2 by Week 8, while the market moved Week 6 five points
when Hurts was ruled out. Every McKee week the model sat 2.5 to 3 pts above
FanDuel on PHI, and the gap read as value.

**The history.** Replayed card, closing prices, today's rules (the card
refills when a bet is cut):

| backup QB = | bets ON that team, 2013-20 | 2021-25 | rule on, 2013-20 | 2021-25 |
|---|---|---|---|---|
| under 8 career starts (the trend checker's definition, 2026-09-26) | 132, won 51.9% (model said 59.4%) | 80, won 50.0% (58.3%) | +16.8 units (t +1.2) | +1.7 (t +0.2) |
| stand-in for the team's regular starter | 103, won 51.0% (60.0%) | 70, won 51.4% (58.8%) | +10.3 (t +0.8) | +2.7 (t +0.3) |
| new to the job + under 8 starts | 46, won 43.5% (60.9%) | 39, won 41.0% (59.1%) | +16.0 (t +1.7) | +12.2 (t +1.4) |

The overconfidence is real and repeats: 8 to 18 points of win % in both
periods. Cutting the bets helps less, because the bets that replace them are
ordinary card bets. "New + under 8" looks best but flags only a backup's
first start (Week 6 PHI, not Weeks 7-8). The stand-in version was written
after seeing which weeks that one missed. "Under 8 career starts" was defined
before any of this, and it stops all three. 2026 bets it flags: CHI -3.5 W,
TB +3 P, TB +8.5 W, CHI -120 L, PHI +3.5 L, PHI +4.5 L, PHI +5.5 L.

Verdict: a guardrail that costs nothing measurable, not a source of profit.
Offered to Jameson; not shipped.

### JAMESON'S RULE — no spread bets at a whole number (2026-10-31)

Jameson: "dont do bets that are a whole number I can't do that." Shipped as
`THRESHOLDS.spread_half_points_only` (Jameson's constraint, so it ships whatever the
replay says; `scripts/half_point_rule.py` records the effect). A spread at 3,
7, ... never qualifies, is never filler, and "still a bet at" steps over
whole numbers. The game's moneyline is still considered. 55% of 2013-20 games
and 44% of 2021-25 games closed on a whole number.

| card, closing prices | 2013-20 | 2021-25 |
|---|---|---|
| no rule | 1,022 bets, ROI +2.65% (SE 2.9%) | 653 bets, ROI -0.30% (SE 3.6%) |
| rule (shipped) | 979 bets, +5.57%; +27 units, t +1.4 | 628 bets, -2.76%; -15 units, t -1.2 |
| rule, skip the whole game | 669 bets, +3.47%; t -0.1 | 464 bets, -2.54%; t -0.5 |

Better in one period, worse in the other, neither significant: no measurable
cost. Skipping the whole game is no better and makes a third fewer bets, so
the moneyline stays. The card shifts toward moneylines (2021-25: 203 -> 360),
and replayed moneylines run below spreads (-10.4% on 360 vs +7.5% on 268, both
inside two SEs of zero). 2026 so far: 4 of 52 model bets were whole-number
spreads (NYG +3, TB +3, SEA -3, MIA +7).

### EXPERT REVIEW, round 2 — honest hold-out, every piece measured (2026-10-29 to 10-31)

A second fresh grader, same locked rubric (v2). Jameson approved all ten
fixes ("ship only what holds" for the design tests). What changed:

- **Last hold-out leak closed.** The win-% margin table (`trends.
  margin_model_for_history`) was built from every season 2010-2025, so the
  2021-25 replay saw its own scores. The replay is now walk-forward on the win
  % side too: each season's slope and key-number table from earlier seasons
  only (`replay.win_plan`), as live does it. Numbers above are the new ones.
  Not changed: the trend checker's own 2013-2020 fits still read the
  all-season table (its gate is about margins; noted, not fixed).
- **Where 2021-25 was used to make choices**, so it is not a clean test: the
  trend gate prunes on 2021+, EPA/play was dropped and the self-tune switched
  off after looking at it, the card's ranking and the factor set were chosen
  with it in view. 2026 live is the only test nothing was tuned on. Said on
  the workbook's Reference sheet.
- **Every piece measured** (table above): market prior, joint QB fit and home
  field added to `scripts/ablation.py`.
- **TESTED, NOT SHIPPED (fix 8, `scripts/design_checks.py`), fit 2013-20,
  checked 2021-25:**
  - *QB counted twice.* The market prior is backed out of spreads with no QB
    term, so it holds each team's usual QB, and the model adds the QB on top.
    Taking each game's QB values out of the lines first: error 9.855 vs 9.876
    (t −1.4; 2013-20 t −0.2), but straight up 65.49% vs 66.06% (t −2.0) and
    worse in 2013-20 too. Rejected: straight-up accuracy is his first goal.
  - *The trend pull's 3-pt cliff vs a smooth pull.* Same 1.5-pt cap, pull
    rising from 0 at no gap to 1.5 at 3 (the start chosen on 2013-20): error
    9.833 vs 9.876 (t −2.4), Brier t −2.1, lower in all five hold-out seasons,
    but straight up 66.27% vs 66.06% (t 0.4; 5 seasons better, 6 worse of 13),
    563 bets vs 653 and card −1.8% vs −0.3% (noise either way). Run through the
    trend checker it also switched on "favorites in week 15+", rejected the
    week before; the whole model then replayed at 66.13%, 9.834, card −3.9%.
    Rejected: it helps neither winners nor bets, and it is fragile. Uncapped,
    every smooth pull fit on 2013-20 runs to "move all the way to the line"
    (the line beats the model: known). The cliff stays; its oddity (a 2.9-pt
    disagreement keeps its whole edge, 3.1 keeps 1.6) is now visible per bet.
- **Process:** a graded ledger of every model bet
  (`data/model_bet_ledger_2026.csv`, rebuilt by the weekly review); each bet's
  "still a bet at" number (the worst line or price it survives, trend pull
  re-decided at each number); a run never writes over a workbook Excel has
  open (saved beside it), prints the card's changes since the last build, and
  flags a `--qb` override the depth chart contradicts for a healthy QB.
- **Fixed:** `grade.py`'s season scorecard (rematches graded with the earlier
  meeting, ties as losses); stale text (stakes, charts, home field, backtest).

### EXPERT REVIEW, round 1 — the deployed model, measured one way (2026-10-29)

Jameson asked for a grade on seven live weeks: "whats working and what hasnt
and why, lets do more of whats working and fix what isnt." His goals, in
order: pick more winners straight up, then edge bets that are "great and not
lucky". A fresh grader scored round 1 against a locked rubric
(`expert-review/`; scores are kept there, not here). The main finding: nothing measured the
model *as it runs*. Each lab rebuilt its own version; the hold-out replay used
a different market prior than the live run (projections 0.34 pt apart;
`fit_market_ratings` now uses the week being predicted on both); and the win-%
slope was fit without the game factors it is applied on top of.

`src/nflmodel/replay.py` is now the one canonical replay: everything fit on
2013-2020, scored on 2021-2025. Quote its numbers, never a lab's own rebuild.

**The deployed model on 2021-2025** (`scripts/replay_deployed.py`; win %
walk-forward since round 2, 2026-10-29: each season's slope and margin table
from earlier seasons only):

| | model | the market |
|---|---|---|
| straight up | 66.06% (938 of 1,420) | taking the favorite 66.48% (paired t −0.6) |
| picks against the favorite | 52 of 110 right | |
| margin error | 9.876 | closing line 9.762 |
| Brier (win %) | 0.2158 | de-vigged close 0.2115 |
| calibration slope | 0.962 (1 = honest); picks called 80-85% won 73.8% on 107 (2.3 SE short) | |
| weekly card, live rules, closing prices | 653 bets, won 54.2% vs break-even 55.1%, ROI −0.3% (SE 3.6%); the model said 60.4% | |

It does not pick more winners than taking the favorite, its margins are a
little worse than the line, and its card is break-even within noise. Its own
odds overstate its bets by about 6 points of win rate. (Round 1 quoted 65.99%,
Brier 0.2156, card +0.7% on 649: the margin table then included the scored
seasons' own results.)

**Live 2026 Weeks 1-7, graded from the archive** (`review_week.py`, new VS THE
FAVORITE and GOOD OR LUCKY? sections): model 64-42 straight up, taking every
favorite 67-39; 2-5 when the model picked against the favorite. Card 25-19-1,
close to what the model (24.3 wins) and FanDuel's close (21.8) expected, but
its value at the price taken was −2.8% a bet (± 1.5%). Week 7's 6-1 was mostly
luck.

**What each piece is worth** (`scripts/ablation.py`, paired on the same
2021-25 games; win-% slope held fixed):

| piece | effect | now |
|---|---|---|
| trend pull (3+ pts from the line, 1.5 toward it) | error down, t −4.4 | kept |
| non-QB injuries factor | error down, t −2.6; card ROI −3.5% without it | kept |
| rest factor | zero | kept (0.048 pt a day) |
| EPA/play factor | Brier worse, t +2.0 | **dropped** |
| weekly self-tune (EPA) | neutral once the EPA factor is out | **off** |
| market prior blend (round 2) | error down, t −3.1; Brier t −2.4 | kept |
| joint QB fit (round 2) | error down 0.03, t −1.0 | kept |
| home field (round 2) | error down 0.03, t −0.8; Brier neutral | kept |

The last three re-run the ratings walk-forward without the piece
(`scripts/build_structural_bases.py`, seconds) and send it through the same
stack. No piece hurts at |t| ≥ 2.

Factor weights, fit on 2013-2020 and scored on 2021-2025
(`scripts/refit_factors.py`):

| factors | SU | error | card ROI |
|---|---|---|---|
| none | 65.0% | 9.944 | −3.2% |
| injuries + rest (live from Week 8) | 66.1% | 9.876 | −0.3% |
| + EPA/play (live Weeks 4-7) | 66.0% | 9.881 | −2.4% |

(Round-2 replay, win % walk-forward. Injuries alone: 66.0%, 9.873, +0.1%.)

Shipped (re-fit on 2013-2025): injuries 0.637 pt per starter-equivalent out,
rest 0.048 pt per day.

The self-tune: with the EPA/play factor in, it cost 0.85 pt of straight-up
accuracy (t −2.1), because both read EPA and it was counted twice. Without that
factor it changes nothing either way. It is off because it adds nothing, not
because it hurts.

Also shipped: the win-% slope is fit on the model as it runs (the trend
checker adds the game factors first; live slope 1.483 → 1.402); lab caches
rebuilt with the live loader (2021-25 base MAE 10.079 → 10.026) and the trend
gate re-checked (the one live fix still confirmed); moneyline CLV de-vigged at
both ends; the model graded from its own card, never his tracker (his call).
Declined by Jameson: picking the favorite in close games ("basic and boring")
and game-day QB guardrails (his own check before betting).

### TESTED, NOT SWITCHED — rank the card on a model/market blend (2026-10-29)

Jameson thought the card was "a mix of model favorites and the games with the
highest edge against the market." It is not: a bet qualifies on edge (spread
1.5+ pts, moneyline 3%+) and the top 7 are ranked by the model's chance the bet
wins. Professionals measure edge from a blend of model and market
(w × model + (1 − w) × market), so the blend was tested: w chosen on 2013-2020,
checked on 2021-2025, live card rules otherwise.

| w (model weight) | 2021-25 card ROI (round-1 replay) |
|---|---|
| 1.00 (live) | +0.72% |
| 0.75 | −2.88% |
| 0.50 | −0.47% |
| 0.35 (best on 2013-20: +9.0% vs +4.2% at w = 1) | −2.06% |
| 0.25 | +0.96% |

SE about 4% at every weight, and lower weights qualify fewer bets, so more of
the card is filler. The tuning-block gain does not replicate. Recommended not
to switch; his call.

### REJECTED — weekly self-correction from recent error (2026-09-22)

The direct implementation of "see what you got wrong, adjust." After each week
every team's residual (actual margin − projected margin) is folded into an
exponentially-weighted memory, and the next week's projection is nudged by
`alpha * (correction[home] − correction[away])`. `alpha = 0` is the frozen
model, so the comparison is exact. Code: `src/nflmodel/selftune.py`, swept by
`scripts/selftune_sweep.py`.

Hold-out seasons 2021-2025, memory half-life 3 weeks:

| alpha | MAE | vs frozen | SU% | ATS ≥1.5 |
|---|---|---|---|---|
| 0.00 (frozen) | **10.079** | — | 64.4% | 50.13% |
| 0.10 | 10.078 | −0.001 | 64.3% | 49.11% |
| 0.25 | 10.130 | +0.051 | 64.4% | 48.30% |
| 0.50 | 10.345 | +0.265 | 63.7% | 49.34% |
| 0.75 | 10.660 | +0.581 | 62.2% | 49.11% |
| 1.00 | 11.065 | +0.986 | 61.9% | 49.03% |

Accuracy degrades monotonically with how hard the model chases recent error.
The `alpha = 0.10` row is a no-op, not a win: paired t-test on absolute error
gives **t = −0.08, p = 0.93** on the hold-out (95% CI −0.033 to +0.031) and
**t = −1.41, p = 0.16** on the tuning seasons. Value picks get *worse* at every
setting — ATS at the 1.5-point threshold never again reaches the frozen
model's 50.13%.

Robustness: the same shape holds at memory half-lives of 3, 6 and 10 weeks,
with league-wide home-field adaptation switched on, and with residuals carried
across the offseason. It also holds **on the tuning seasons**, where
overfitting is rewarded — the best alpha there is 0.10 for a 0.019-point
gain that does not clear significance.

The mechanism of the failure is visible in the `|adj|` column of the sweep: at
alpha = 0.5 the correction moves projections an average of 2.27 points, which
is larger than home-field advantage, on the evidence of a handful of games.

### SHIPPED (by choice, not by evidence) — gentle weekly self-tune (2026-09-25; switched OFF 2026-10-29)

Jameson wants the model to learn from its misses each week without chasing
them. Shipped the same mechanism as above with a per-game ceiling added
(`max_adj`): `config.SELFTUNE = alpha 0.15, half-life 3, ceiling 1.0 pt/game`.
Corrections come from this season's ARCHIVED projections vs results
(`selftune.live_corrections`), so they learn from what was actually published.

Hold-out 2021-2025 with the 1-point ceiling:

| alpha | MAE | vs frozen | SU% | ATS ≥1.5 | mean move |
|---|---|---|---|---|---|
| 0.00 | 10.079 | — | 64.4% | 50.13% | 0.00 |
| 0.10 | 10.077 | −0.002 | 64.2% | 49.32% | 0.46 |
| 0.15 | 10.075 | −0.004 | 64.4% | 49.17% | 0.58 |
| 0.20 | 10.075 | −0.005 | 64.6% | 48.84% | 0.66 |

Honest reading: the ceiling removes the damage the uncapped version did, and
what is left is noise — 0.004 points is not an improvement, and ATS on value
picks drifts down ~1 point. It is safe, not helpful. Side effect seen live in
Week 3: a 1-point nudge flips marginal games across the bet threshold (added
ARI ML, NE +2.5, IND ML; dropped PIT +3.5; MIA spread became MIA ML).
Set `alpha = 0` to turn it off.

**Blowout guard, same day (`resid_clip = 7`).** Each game's miss is clipped
to ±7 points before the memory learns from it, so one upset (Week 3 TNF,
ATL 35-14 over a 6-point GB favourite) cannot rewrite a team. Swept clip
{4, 7, 10, 14} × alpha {0.1–0.4} with the 1-pt ceiling:

- MAE: clipping helps a little in BOTH blocks (alpha 0.15, clip 7: hold-out
  10.073 vs 10.079; tuning 10.138 vs 10.148). Kept.
- Value picks (ATS on edges ≥ 1.5 vs the close): no setting beat the frozen
  model on the hold-out (48.5–50.1% vs 50.13%); on the tuning seasons all
  settings were slightly above (52.7–53.4% vs 52.5%). Opposite signs across
  blocks, ±1.8% standard error: **the self-tune does not improve value bets.**
- Offered "tune the winners only, value bets on the frozen model"; Jameson
  chose to run the tune on everything. Recorded here so the choice is clear
  when CLV is reviewed.

### SHIPPED — miss-trend checker: fix REASONS, not games (2026-09-26)

Jameson's design, in his words: don't "make the Falcons the #1 team because
they looked good", but "if you are missing games because of some particular
reason, that should be adjusted in the model" — e.g. "always picking the
biggest underdog and it's consistently wrong".

`src/nflmodel/trends.py`, run weekly by `scripts/miss_report.py`, writes
`data/trends.json` (tracked); `run_week.py` applies whatever it marks
confirmed. ~28 candidate reasons: line size, home/road dog, divisional,
early/late season, rest, bye (13+ days), Thursday road, body clock, time
zones, new QB (no start for the team in its last 4 games), inexperienced QB,
after blowout win/loss, turnover luck, score-vs-EPA luck, wind, rain/snow,
cold, pass-heavy offense in bad weather, low/high total, night games,
neutral site, model far from the line, home field.

**The gate, per reason** (rebuilt after the adversarial audit below):

1. single-reason screen: Benjamini-Hochberg (FDR 10%) on 2013-2020, same
   sign on 2021+, and the SHRUNK 2013-2020 effect lowers 2021+ error;
2. joint SELECTION on 2013-2020 only: forward selection by
   leave-one-season-out error (a reason must cut it by 0.002+ pts);
3. joint PRUNE on 2021+: each selected reason must help 2021+ alongside the
   others (drop-one); 2021+ can only remove reasons, never add them;
4. the final set must beat the unfixed model on 2021+ with paired t >= 2;
5. live values: ridge on every graded game, shrunk n/(n+170), a reason past
   1.5 pt is FIXED at 1.5 and the rest refit around it; <= 2.0 pt per game.
6. watch-list reasons can be promoted PROSPECTIVELY (2013-2020 is frozen):
   40+ live games since 2026, same sign as history, one-sided p < 0.05 —
   then they still face step 3.

**Result (2026-09-26, 3,595 graded games incl. 33 from 2026):** ONE margin
fix survives — *when the model disagrees with the line by 3+ points, pull it
1.5 pts toward the line* (2013-20 −3.0, 2021+ −5.5; 2021+ average miss
10.13 → 10.02, paired t = 6.0). Big favorites (+2.3/+2.6), mid favorites,
home dogs, divisional dogs, night favorites and new QB (−3.1/−2.0) are all
real and consistent on their own but COVERED: once the line-disagreement fix
is in, none of them improves 2021+. They are one cause — the model's
compressed spreads (0.77 pt per point of market line) — seen through
different windows. Late-season favorites was selected on 2013-2020 but made
2021+ worse and was pruned. Honest reading: this is the model trusting the
line more where it disagrees most, i.e. the known no-edge finding (README)
surfacing as a trend. Capped at 1.5 so the model keeps an opinion.

**Longshots:** dogs at +151 or longer are overrated in BOTH periods even
after the margin fix (z = +6.9 and +5.1): +401 dogs said 23.7% / 24.7%, won
11.5% / 13.2%. Symmetric recalibration of win probability,
logit(p') = b·logit(p) (no intercept, so the pick always matches the margin
sign and nothing is added at neutral sites), fit on 2013-2020 on top of the
margin fix: +401 → 14.7% / 15.7%; 2021+ log loss 0.6297 → 0.6248. Confirmed
by a TAIL test (the problem lives in the tail; an all-games t-test, t = 1.5,
buries it). Plus Jameson's cap: no moneyline dogs longer than +250
(`THRESHOLDS.ml_max_underdog`, was 600) — a hand-set rule, labeled as such.

Replayed bets 2021+: underdog share 88% → 68%, moneylines longer than +250
162 → 0, return −1.8% → −3.6% (noise; SE ~3%). **The fixes make predictions
better and stop the longshot habit; they do not create an edge.**

Watching, not applied: rest edge, inexperienced QB (−1.0/−0.9), after a
21+ win (the ATL case: +1.6 then +0.3), score-beat-EPA luck, favorites in
wind (+0.1/+2.7), favorites in rain/snow (+3.2/+2.0), pass-heavy offense in
bad weather, low totals.

### Adversarial audit of the trend checker (2026-09-26)

Before the checker drove real bets, 11 agents audited it (leakage, signs,
statistics, weather/workbook), each finding re-checked by a skeptic. Fixed:

- **Fixes would have been applied twice from Week 4.** Archived picks hold
  the post-fix margin; the next check treated it as raw. Now every archived
  pick carries `raw_margin` (before trend fix and self-tune), `trend_adj`,
  `selftune_adj` and the pick-time `spread_line`; the history uses
  `raw_margin`; the EPA self-tune learns against its own shipped number minus
  `trend_adj`. Verified: history == pre-fix margin, max diff 0.0.
- **Set-level confirmation.** 4 of 7 "confirmed" reasons made 2021+ worse
  individually → the per-reason gate above.
- **Calibration intercept** put the 50% crossover at a +0.35 home margin
  (pick disagreed with margin; home term at neutral sites) → symmetric fit.
- **Clipped coefficients** ran a combination never fit → capped ridge.
- **Live "far from the line" test** saw the self-tuned projection while
  history was frozen → first pass subtracts `selftune_adj`.
- **Weather**: live flags used the 4-hour max wind / mean temp vs history's
  single kickoff reading → flags now use the kickoff hour (display keeps
  the max). Gamebook "chance of rain"-style wording no longer counts as rain;
  missing schedule wind/temp filled from the gamebook text. Paris, Munich and
  Melbourne were coded as domes (all open-air) → fixed; Madrid retractable.
- New-QB rule flagged a starter back from one missed game → "no start for
  this team in its last 4 games". Off-bye was rest >= 10 (includes post-TNF
  mini-rest) → >= 13.
- Bet-type z-test exploded on zero-variance groups (12 straight losses =
  p 0) → such groups are not evidence.
- Workbook: Rio game labeled a DAL home game (duplicate `neutral` merge);
  Game Detail drivers did not sum to the projection (now shows self-tune and
  trend rows); the Miss Report called the hand-set +250 cap a learned fix.
- Mid-week rerun stamped Thursday's carried pick with its own time and fix
  state → `meta["carried"]` keeps the original publish time per game.

Known and accepted: history uses observed kickoff weather while live uses a
forecast (weather reasons are watch-only, so no live effect today); published
2026 rows use the actual starter and closing line rather than pick-time values.

### SHIPPED — self-tune learns from EPA, not the score (2026-09-25; switched OFF 2026-10-29)

Why the score-based tune could not work: the ratings are re-fit on every game
every week, so last Sunday's score is already in them. Nudging by the same
score counts it twice. An adjustment can only help if it learns from
information the ratings do not use.

`scripts/adjust_lab.py` (on frozen walk-forward projections from
`scripts/build_base_projections.py`) tested six signals × shrinkage × ceiling
× strength = 180 configs, choosing on 2013-2020 and confirming on 2021-2025:
score, score minus turnover luck, score minus fumble luck, EPA margin,
EPA/score blend, and result vs the closing line.

- Only **EPA margin** (how well each team played, play by play) improved
  accuracy on both blocks broadly. Fine grid (half-life 3/6/10, clip 7/14/none,
  alpha 0.5/1/2) by per-game ceiling, share of 27 configs improving hold-out MAE:
  **0.5 pt: 27/27** (mean −0.012) · 1.0: 15/27 · 1.5: 6/27 · 2.0: 1/27.
- The "diminishing returns" is about the SIZE of the move, not the strength of
  learning. At a 0.5-pt ceiling alpha 0.5, 1 and 2 are indistinguishable.
- Value picks (ATS ≥ 1.5 vs close) are **not** improved: 10/27 configs better
  on hold-out, mean −0.23 pts. An early hl3/clip7 slice showed +0.5-0.8 ATS; the
  grid showed it was a lucky slice.
- Per-season: 7 of 13 seasons improve. Shuffling which team gets each EPA
  residual makes it clearly worse (40/40 shuffles), so the signal is real
  information — just small.

Shipped: `SELFTUNE = signal epa, alpha 1.0, half-life 3, clip 14, ceiling 0.5`.

**Turned OFF 2026-10-29** (alpha 0): neutral on the canonical replay once the
EPA/play factor was dropped. See the expert review entry at the top of this log.

### REJECTED — weather × team style (2026-09-25)

Jameson's hypothesis: a pass-reliant offense with a weak run game
underperforms in rain/snow/wind. `scripts/fetch_weather_history.py` pulls the
gamebook weather line (precipitation) for 2016-2025; `scripts/weather_style_test.py`
builds each offense's pre-game pass-minus-rush EPA/play and tests
bad-weather × style-difference against the model's and the market's misses.

| | 2016-20 (fit) | 2021-25 (hold-out) |
|---|---|---|
| bad weather (precip or wind ≥ 15), n | 177 | 164 |
| slope vs model miss | **+13.1 (t +2.1)** — pass teams did BETTER | −1.9 (t −0.3) |
| precip only, n | 81 | 78 |
| slope vs model miss | +6.5 (t +0.8) | −8.3 (t −0.9) |

Opposite of the hypothesis in the fit block, gone in the hold-out; applying
the fit slope made hold-out bad-weather MAE worse (9.99 → 10.29). Also checked
"skip value bets in bad weather": 53.6% in 2016-20, 42.3% in 2021-25 — does
not replicate. Nothing shipped. (Cold ≤ 32°F showed 39.6% on 53 value picks;
post-hoc and small — watch, don't act.)

### REJECTED — shrink or extend the model's deviations (2026-09-22)

The claim the flagged segments actually encode. Discovery block 2010-2020,
n = 2,939: regressing actual result on the projection gives

```
result = 1.1379 * projection − 0.486      (slope SE 0.0474)
```

The slope is **2.91 standard errors above 1.0** — the model looks reliably
*under*-confident, p ≈ 0.004. A textbook finding.

Applied to the 2021-2025 hold-out it was not fitted on:

| multiplier | hold-out MAE | vs frozen |
|---|---|---|
| 1.000 (frozen) | **10.0793** | — |
| 1.138 (fitted on 2010-2020) | 10.0982 | +0.019 |
| 0.95 | 10.0909 | +0.012 |
| 0.90 | 10.1031 | +0.024 |
| 0.80 | 10.1433 | +0.064 |

Every direction is worse. The significant in-sample bias did not replicate.
Leaving the projections alone is optimal, and this is the clearest example in
the repo of why step 3 exists: with only step 1 and a p-value, this ships.

### Previously rejected

See `docs/ORIGINAL_VALIDATION.md` for 480 subset hypotheses, EPA blending, separate offense/defense
ratings, blowout dampening, and nine situational factors — none of which
survived. Of particular relevance here: fitting directly to `result −
spread_line` drives the optimal ridge penalty to infinity *on the tuning
seasons*, where overfitting is rewarded. Where the math is allowed to cheat,
the best available action is still to not deviate from the closing line.

---

## Where improvement is actually available

The grading has been unambiguous about this: the recoverable accuracy is in
the inputs, not the ratings. Wrong quarterbacks in published picks so far in
2026: Week 1 ATL (starter changed after the Wednesday build), Week 7 TB and NYG
(the Sunday re-run never reached the record), Week 10 ARI and MIA (the depth
chart reader dropped two rookie starters; fixed 2026-11-15). The Week 2 Atlanta
miss (projected +0.2, actual -31) looked like one and was not: the model's
quarterback did start.

Those are **process defects**, the one category that gets fixed immediately,
without waiting for a hold-out test, because they are wrong whether or not the
pick won:

- wrong starting quarterback
- stale depth chart or injury data
- a missing game, a stale line
- a data pipeline that silently no-ops

`scripts/run_week.py --starters` lists all 32 with their source, and the run
prints a note whenever two sources name different quarterbacks. Checking the
four or five whose status is genuinely in doubt, on game day, is worth more
accuracy per week than any tuning change in this document.

The second place improvement could live is **price**, not prediction. Jameson
bets at one book by choice, so what is left of that is each bet's printed Bet
Range: skip a bet when FanDuel's number has moved outside it.
