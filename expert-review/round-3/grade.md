# Grade: NFL Betting Model, round 3 (rubric v2)

Graded Sunday 2026-11-15, about 8 PM ET, on the scratch copy as it stands (HEAD `85cd872` plus the uncommitted Week 10 Sunday re-run).

**Total: 62 / 100. Confidence: medium-high.**

- Hold-out numbers were reproduced exactly from the repo and then recomputed with my own code.
- The scores most open to argument are 2c, 5c, 5a and 10a; each is flagged where it is scored.
- "Live" below means Weeks 1-9 (played and locked). The rubric text says Weeks 1-7; I graded the project as it stands today. Week 10 is in progress and is cited only where it shows a current defect.
- The owner's live workbooks were not touched: checksums of `~/Desktop/NFL-Betting-model/output/*.xlsx` match `checksums_before.txt` after the work.

## Score table

| # | Sub-criterion | Max | Score |
|---|---|---|---|
| 1a | Hold-out straight-up vs the closing favorite | 7 | 5 |
| 1b | The straight-up pick rule | 4 | 2 |
| 1c | Live straight-up tracking and explanation | 4 | 4 |
| 2a | Margin error vs the closing line | 4 | 3 |
| 2b | Win probability vs the de-vigged market | 4 | 2 |
| 2c | Calibration | 4 | 0 |
| 3a | Component ablation on the hold-out | 5 | 5 |
| 3b | Information beyond the line | 3 | 2 |
| 3c | Structural soundness | 2 | 1 |
| 4a | Leak-free hold-out, honest reporting | 4 | 2 |
| 4b | Reproducibility | 4 | 4 |
| | **A. Model picks** | **45** | **30** |
| 5a | Logging completeness | 3 | 1 |
| 5b | Luck vs skill accounting | 5 | 5 |
| 5c | Closing line value and value at the price taken | 6 | 0 |
| 6a | Hold-out profitability of the selection rules | 6 | 2 |
| 6b | Bigger edges, better bets? Edge math right? | 4 | 2 |
| 7 | Locked choices work as designed | 3 | 3 |
| | **B. Bets** | **27** | **13** |
| 8a | Quarterback starters | 5 | 1 |
| 8b | Injuries and late news by game day | 3 | 1 |
| 8c | Prices match what he can bet | 2 | 2 |
| 9a | Weekly procedure produces the right files | 4 | 2 |
| 9b | Tests and guards | 4 | 4 |
| | **C. Weekly inputs and process** | **18** | **10** |
| 10a | Workbook numbers and formulas correct | 4 | 3 |
| 10b | Bet Tracker carried, charts updated | 3 | 3 |
| 10c | Usable and honest | 3 | 3 |
| | **D. Excel workbook** | **10** | **9** |
| | **Total** | **100** | **62** |

## What I ran

All from the scratch copy root with the original interpreter. My scripts and outputs are in `round3/work/`.

| Command | Output |
|---|---|
| `scripts/replay_deployed.py --save work/holdout.parquet` (and `--live`) | `replay_deployed.out` |
| `scripts/ablation.py`, `scripts/design_checks.py`, `scripts/refit_factors.py` | `ablation.out`, `design_checks.out`, `refit_factors.out` |
| `scripts/grade.py` (no `--save`), `scripts/factor_check.py`, `scripts/miss_report.py --no-save` | `grade_py.out`, `factor_check.out`, `miss_report.out` |
| `scripts/review_week.py --week 9` (also 6 and 7), in a throwaway second copy that was deleted afterwards | `review_wk9.out` |
| `pytest tests/ -q` | `pytest.out` (272 passed) |
| My own: `crit12.py`, `crit12b.py` (hold-out SU, MAE, Brier, calibration, OLS, edge buckets) | `crit12.out` |
| My own: `leakcheck.py`, `injleak.py`, `trendsel.py` (cache vs fresh fit, future-data test, injury timing, trend pruning) | printed in the session |
| My own: `card.py` (replayed card audit) | `card.out`, `holdout_card.csv` |
| My own: `live.py`, `bets_live.py` (2026 archive) | `live.out`, `bets_live.out`, `model_card_live.csv` |
| openpyxl reads of copies of the Week 8, 9 and 10 workbooks | `work/wb/` |

---

## A. Model picks (30 / 45)

### 1a. Hold-out straight-up vs the closing favorite: 5 / 7

- Canonical replay, 2021-25, 1,424 games, 4 ties left out, no pick'em closes: model 66.06% (938 of 1,420), closing favorite 66.48% (944). Difference −0.42 pt, paired SE 0.74, t −0.57. My recomputation from the saved frame matches exactly.
- Per season (model − favorite, pts): 2021 −0.70, 2022 −1.06, 2023 −1.40, 2024 +0.70, 2025 +0.35.
- Faithfulness to the live path:
  - `replay.load` reads `base_projections_2013_2025.parquet`. I refit 8 season-weeks through `NFLModel.fit(..., market_games=df)` and got the cached projections back to 0.0 difference.
  - Removing all later games and scrambling the predicted week's own results changed nothing, so the base has no future leak.
  - The prior uses the predicted week's lines in both paths (`ratings.py`, `lines["week"] <= asof_week`).
  - The trend subject is decided on the base projection in both paths.
- What costs points: 0.42 pt below the favorite is the "0 to 0.5 below" anchor.
- The number is flattered, which I score under 4a and not here. The trend gate prunes on 2021+ (`trends.fit_joint`). With selection on 2013-20 only ("favorites in week 15+" kept), the same replay gives 65.77%, which is −0.70 pt and would be the 3-point anchor.
- The replay also knows every actual starter; live had 3 wrong in 9 weeks.
- Confidence: high on the number, medium on the anchor.

### 1b. The straight-up pick rule: 2 / 4

- Hold-out: the model picked against the closing favorite 110 times and won 52 (47.3%).
- By size of disagreement with the line: under 1.5 pts 1 of 6; 1.5 to 3 pts 35 of 61; 3+ pts 16 of 43.
- Alternative rules on the same frame (my computation):

| Rule | Hold-out SU |
|---|---|
| Model only (shipped) | 66.06% |
| Favorite only | 66.48% |
| Go against the favorite only when the model says 52%+ | 66.69% |
| 25% model / 75% market blend | 66.69% |
| 50 / 50 blend | 66.48% |

- Live Weeks 1-9: against the favorite at publication 3 of 8; at the close 4 of 10.
- What costs points: disagreement picks are in the 45-50% band, and the shipped rule is not the best one available. The docs record that "pick the favorite in close games" was offered and the owner declined it (`IMPROVEMENT.md:333`). I found no committed script that scores the alternative rules.
- Confidence: high.

### 1c. Live straight-up tracking and explanation: 4 / 4

- `review_week.py` prints VS THE FAVORITE at publication and at the close with a noise band. Week 9 output: season model 89-46, favorite 91-44 both ways, "anything inside +/-6 is noise", expected wins 87.0 by the model and 86.2 by FanDuel's close.
- My recomputation from `picks/2026/` and results: 89 of 135 vs 91 of 135 (one tie), difference −1.48 pt, SE 2.1 (publication) and 2.35 (close). Matches.
- Each miss against the favorite is listed with a cause in its own week. Week 6 example: "NO @ NYG picked NYG (57%) over favorite NO: wrong -- turnovers" and "CHI @ ATL ... model miss: ATL was out-played (EPA -16)". Input errors are separated in PROCESS CHECK (Week 7: TB and NYG starters).
- `grade.py` prints the favorite benchmark and band.
- Confidence: high.

### 2a. Margin error vs the closing line: 3 / 4

- Hold-out MAE: model 9.876, closing line 9.762, difference +0.114, paired t +2.36. The model is worse in all five seasons (+0.07 to +0.16).
- Live Weeks 1-9, 136 games: model 9.61, FanDuel close 9.53, difference +0.08, t 0.55.
- Best fixed blend on the hold-out is about 20% model / 80% line (MAE 9.756), a gain of 0.006.
- What costs points: within 0.15 worse, but significantly worse than the line.
- Confidence: high.

### 2b. Win probability vs the de-vigged market: 2 / 4

- Hold-out, 1,420 decided games, all with both moneylines: Brier 0.21580 vs 0.21149, difference +0.0043, paired t +2.95. Log loss 0.6201 vs 0.6103.
- Live, 133 games with FanDuel closes: 0.2184 vs 0.2159, difference +0.0024, t 0.5.
- What costs points: 0.0043 worse is the 0.002 to 0.005 band.
- Confidence: high.

### 2c. Calibration: 0 / 4

- Hold-out slope 0.962 fit without an intercept (the repo's method). With an intercept: 0.998 on home win %, 0.887 (SE 0.12) on the picked side.
- Reliability, picked side:

| Band | n | Said | Won | Off (pts) |
|---|---|---|---|---|
| 50-55 | 252 | 52.7% | 53.6% | +0.9 |
| 55-60 | 244 | 57.4% | 59.8% | +2.4 |
| 60-65 | 228 | 62.5% | 63.6% | +1.1 |
| 65-70 | 200 | 67.4% | 65.5% | −1.9 |
| 70-75 | 177 | 72.3% | 72.3% | 0.0 |
| 75-80 | 147 | 77.3% | 76.9% | −0.4 |
| 80-85 | 107 | 82.3% | 73.8% | −8.5 |
| 85-90 | 45 | 86.8% | 93.3% | +6.6 |

- Live tiers are reported with counts and bands (`grade.py`, `review_week.py`).
- What costs points: the zero anchor says "any bucket off by more than 6 pts". The 80-85% band is 8.5 pts short on 107 games (2.3 SE). The repo reports this honestly on the Reference sheet.
- This is the letter of the anchor. The slope and every other n ≥ 100 band would earn full marks, and pooling 80-90% gives −4.0 pts on 152 games.
- Confidence: high on the numbers, medium on how harsh the anchor is.

### 3a. Component ablation on the hold-out: 5 / 5

- `scripts/ablation.py` runs in 20 seconds and covers every listed piece, including a full walk-forward re-run for the market prior, joint QB fit and home field (`structural_bases` asserted equal to the live base).

| Piece | SU effect (pts) | MAE effect | t (MAE) | t (Brier) |
|---|---|---|---|---|
| Trend pull | +0.85 | −0.071 | −4.4 | −4.6 |
| Injuries factor | +1.06 | −0.068 | −2.6 | −2.3 |
| Rest factor | +0.07 | 0.000 | −0.4 | 0.0 |
| Market prior blend | −0.07 | −0.078 | −3.1 | −2.4 |
| Joint QB fit | +0.07 | −0.029 | −1.0 | −0.5 |
| Home field | +0.14 | −0.032 | −0.8 | +0.8 |
| Win-% recalibration | 0.00 | n/a | n/a | −1.5 |
| EPA/play factor (off) | −0.07 | +0.005 | +1.2 | +1.6 |
| Weekly self-tune (off) | −0.21 | −0.001 | −0.1 | −0.1 |

- No live piece hurts at the rubric's thresholds. The documented table (`IMPROVEMENT.md:291-309`) reproduces. `refit_factors.py`, `factor_check.py` and `miss_report.py --no-save` all ran.
- Caveats, not scored here: the rest factor's clean weight is 0.004 a day while live runs 0.048 (fit through 2025), so the live rest term has no hold-out support. The trend pull's gain is partly selected on 2021+ (see 4a).
- Confidence: high.

### 3b. Information beyond the line: 2 / 3

- OLS of result on closing line and model projection, 2021-25: model coefficient +0.340, SE 0.182, t 1.86 (robust t 1.91). Same with (projection − line) as the regressor.
- By season: +0.23, −0.16, +0.57, +0.58, +0.27.
- Where it comes from: the base ratings alone give −0.009 (t −0.06) and base plus trend +0.012 (t 0.06). The injuries factor entered alone has coefficient 1.20, t 3.45.
- Live Weeks 1-9: −0.30 (t −0.5).
- Confidence: high.

### 3c. Structural soundness: 1 / 2

- (i) QB double count: measured in `design_checks.py`. Taking QB values out of the prior lowers error (t −1.4) but costs straight-up accuracy (65.49% vs 66.06%, t −2.0). Kept as is; defensible.
- (ii) The 3-pt cliff: measured. A smooth pull at the same cap is better on error in both periods (2021-25 9.833 vs 9.876, t −2.4; Brier t −2.1; 2013-20 t −2.1) with straight up +0.2 pt. It was not shipped on card grounds that are inside the noise. So the cliff is measured and shown to cost accuracy, not shown harmless.
- (iii) Replacement-level QBs: measured (`backup_qb_rule.py`; bets on such teams won 41-52% when the model said 58-61%). The QB rule now blocks those bets. The straight-up pick and margin still use the pooled value.
- (iv) Live/replay mismatch on the prior: fixed and tested. Remaining differences are documented, not measured: the replay uses closing lines and actual starters; mid-week live builds have neither, nor the final injury report.
- What costs points: (ii) fails "shown harmless".
- The design-check docstring's card numbers (563 vs 653 bets, −1.8% vs −0.3%) no longer reproduce after the later rules: the script now prints 491 vs 594 and −2.15% vs −1.81%.
- Confidence: medium.

### 4a. Leak-free hold-out, honest reporting: 2 / 4

- Clean:
  - Base projections have no future leak (see 1a) and the as-of guard is tested.
  - Factor weights are fit on 2013-20 (injuries 0.480, rest 0.004).
  - The win-% slope and margin table are walk-forward (slope 1.41 to 1.47 by season).
  - Injury features are pregame. Across 2021-25, of about 26,500 unavailable-status rows, one player logged a snap that week; of about 6,200 Out/Doubtful rows, six did.
  - Player importance uses prior-season snaps.
- Not clean: the trend gate prunes on 2021+. Selection on 2013-20 alone also picks "favorites in week 15+" (β +0.96); the hold-out removed it. Replaying without that pruning: MAE 9.893 vs 9.876 (+0.017), SU 65.77% vs 66.06%, card −2.4% vs −1.8%.
- That is a minor leak by the rubric's definition (under 0.05 MAE), which is the Partial anchor.
- Also chosen with 2021-25 in view: the factor set, dropping EPA/play, the self-tune switch, the top-7-by-chance ranking, the +250 cap. The repo discloses all of this (README update paragraph, Reference sheet B46, `IMPROVEMENT.md:216-220`), which is why this is not a zero.
- Stale headline text that still contradicts the current numbers:
  - `README.md` "Read this first" and `CLAUDE.md` section 1 say the model "ships in advisory mode" while `ADVISORY_MODE = False`.
  - `CLAUDE.md:730-735` still quotes "653 bets ... ROI −0.3%", although `CLAUDE.md:631` says to quote −1.81% on 594.
- Confidence: high.

### 4b. Reproducibility: 4 / 4

- Reproduced exactly from repo scripts: SU 66.06% vs 66.48%; MAE 9.876 vs 9.762; Brier 0.2158 vs 0.2115; card 594 bets, −1.81% (SE 3.97%); incremental coefficient +0.34 (t 1.86); every ablation row.
- Caches match the live loader: `dataset_2010_2025.parquet` against `load_games()` shows 0 mismatches on result, spread, moneylines, spread prices, QB names and rest across all cached games.
- Minor: the stale secondary numbers noted under 3c and 4a.
- Confidence: high.

---

## B. Bets (13 / 27)

### 5a. Logging completeness: 1 / 3

- `data/model_bet_ledger_2026.csv` has one row per model bet (58 graded through Week 9) and matches my independent rebuild to 5e-5 on every value.
- What is missing or backfilled:
  - Stake is archived only from Week 8 (45 of 58 bets blank). Weeks 2-3 were half-Kelly stakes of $9 to $25, so `pnl_at_5` is not what was published for those weeks.
  - The model's cover probability (`bet_chance`) is archived only from Week 8. Earlier values are recomputed with today's margin table.
  - First-published numbers exist only from Week 5 (24 of 58 backfilled from the final card).
  - Both spread prices are archived only from Week 8.
  - The de-vigged market probability at bet time is not a ledger column; it can be derived for moneylines from the archived pair.
  - `odds_source` is absent in Weeks 1-2.
  - Two card bets are graded against a DraftKings close (Week 2 JAX +2.5, Week 4 NYG +118), flagged.
- What costs points: three or more fields are missing or backfilled for most of the sample, which is more than the "one or two" of the 2-point anchor. Weeks 8-9 are complete.
- Confidence: medium.

### 5b. Luck vs skill accounting: 5 / 5

- The weekly review prints, for the model's own card: record and units; win rate vs break-even of the prices taken; expected wins by the model and by the closing market with SD; value at the price taken with a band; slices by market, favorite/underdog, price bucket and edge bucket; and a verdict.
- Season line in the Week 9 review: 33-24-1, +8.42 units, won 58% vs break-even 52%, expected 32.1 by the model, 28.8 ± 3.7 by the close, value −2.7% a bet (± 1.3%, which is 1.96 SE). Verdict printed: "the prices it took were WORSE than the close: the record is running ahead of the bets".
- My independent recomputation matches every figure.
- Nit: the SD is printed for the market's expectation only (the model's is computed in `summarize_bets` but not shown; it is ± 3.7).
- Confidence: high.

### 5c. Closing line value and value at the price taken: 0 / 6

- Value at the price taken, final card, 58 bets, Weeks 1-9:

| Measure | Mean per bet | SE | t |
|---|---|---|---|
| Repo method (key-number margin table), my recomputation | −2.71% | 0.68% | −3.98 |
| Independent pricing from empirical line residuals | −2.45% | 0.91% | −2.69 |
| Without CIN +2.5 (Week 7; the line moved 5.5 pts on QB news) | −3.16% | 0.52% | −6.13 |
| Spreads only (30) | −2.50% | 1.06% | −2.36 |
| Moneylines only (28) | −2.93% | 0.85% | −3.43 |
| FanDuel closes only (56) | −2.71% | 0.71% | −3.84 |
| Weeks 8-9 only (13, after the model fixes) | −2.50% | 1.47% | −1.71 |

- 6 of 58 bets had positive value at the close.
- First-published numbers, Weeks 5-9 (42 bets): −2.75%, t −2.37.
- CLV as line movement is slightly positive:
  - Fair-probability terms: +0.83% a bet (t 2.5); +0.49% without the two biggest news moves (t 2.2).
  - Spread points: +0.33 (8 better, 20 same, 2 worse).
- So the market moves a little toward the model's bets, by about a fifth of the vig. A moneyline bet made exactly at the close would sit at −3.9%; the card's moneylines sit at −2.9%.
- Measurement quality is good: same-book close, moneylines de-vigged at both ends, spreads priced on a key-number table, reported every week.
- Gaps in the measurement: value is reported from the final card only and CLV from the first-published number only; Weeks 1-4 first numbers are backfilled; two closes are not FanDuel's.
- What costs points: the anchor is explicit. Average value at the price taken is significantly negative (t ≤ −2), which is zero.
- Confidence: high on the numbers.

### 6a. Hold-out profitability of the selection rules: 2 / 6

- Canonical replay card, live rules through `NFLModel._recommend` and `_weekly_card`, QB rule and half-point rule on, real closing prices and juice: 594 bets, 313-281, won 52.7% vs break-even 54.3%, model said 59.2%, ROI −1.81%, SE 3.97%, 95% interval −9.6% to +6.0%.
- My audit of the card: settlement recomputed with 0 mismatches; prices equal the real closing price for the side on all 594; no whole-number spreads; moneylines within −347 to +245; at most 7 bets a week.

| Slice | Bets | Won | Model said | ROI | SE |
|---|---|---|---|---|---|
| Spreads | 246 | 56.1% | 58.1% | +7.8% | 6.1% |
| Moneylines | 348 | 50.3% | 60.0% | −8.6% | 5.2% |
| Moneyline favorites | 232 | 55.2% | 67.2% | −13.3% | 5.2% |
| Moneyline underdogs | 116 | 40.5% | 45.5% | +0.9% | 11.6% |
| 2021 / 2022 / 2023 | 114 / 117 / 120 | | | −6.7% / −8.9% / −3.9% | |
| 2024 / 2025 | 128 / 115 | | | +6.4% / +3.3% | |

- Moneyline favorites lose with an interval that excludes zero (−23.6% to −3.1%). Ranking the card by chance to win pulls it toward exactly those bets: bets with a stated chance of 65%+ returned −11.7% (141 bets, said 72.3%, won 59.6%).
- 2013-20, in-sample: +7.2% (SE 3.2%), the familiar gap.
- What costs points: ROI between −3% and 0. The ranking rule and the +250 cap were also chosen with 2021-25 in view.
- Confidence: high.

### 6b. Do bigger edges mean better bets? Is the edge computed correctly?: 2 / 4

- Edge math is right:
  - Moneyline edge is against a matched one-book de-vigged pair (`model.project`, `market.devig`; a mixed-book test exists).
  - Spread cover uses a key-number margin table with push mass.
  - Real spread juice feeds the qualifying test.
  - Pushes settle at zero.
- Outcomes do not rise with edge. Hold-out card:

| Spread edge (pts) | Bets | Won | ROI |
|---|---|---|---|
| 1.5 to 2 | 65 | 63.1% | +21% |
| 2 to 2.5 | 57 | 49.1% | −6% |
| 2.5 to 3 | 38 | 68.4% | +31% |
| 3+ | 74 | 47.3% | −9% |

| Moneyline edge | Bets | ROI |
|---|---|---|
| 3 to 5% | 147 | −4% |
| 5 to 8% | 132 | −14% |
| 8%+ | 61 | −6% |

- All 1,424 games against the spread at real juice, by size of disagreement: 0 to 0.5 pts 50.7%, 0.5 to 1 51.3%, 1 to 1.5 48.1%, 1.5 to 2 53.6%, 2 to 3 53.7%, 3 to 4 48.9%, 4+ 55.1%. Not monotone.
- Confidence: high.

### 7. Locked choices work as designed: 3 / 3

- `picks/2026/*_leans.csv`:
  - `odds_source` is fanduel with `n_books` 1 on every row from Week 3.
  - A matched moneyline pair on every row (overround 3.8% to 4.6%).
  - Markets are SPREAD and MONEYLINE only.
  - Stakes are $5 in the slate files from Week 4 and in the archive from Week 8.
  - Card sizes Weeks 5-10: 7, 7, 7, 6, 7, 5.
  - No whole-number spread bet after 10-31; no moneyline outside −350/+250 after 9-25; no qualifying bet under its edge threshold.
- No bug found. The three non-FanDuel closes (of 136 games) are in the closing files, are flagged, and are counted under 5a and 5c.
- Confidence: high.

---

## C. Weekly inputs and process (10 / 18)

### 8a. Quarterback starters: 1 / 5

- I compared `weekNN_meta.json` starters with the nflverse attempts leaders for Weeks 1-10. Wrong in the final archived picks:
  1. Week 1 ATL: assumed Tua Tagovailoa (depth chart, Wednesday build, no re-run); Cooper Rush started. Pick PIT (59.5%) won.
  2. Week 7 TB: assumed Jalon Daniels (override); Baker Mayfield started. Pick CAR (62.4%) lost by 30.
  3. Week 7 NYG: assumed Jameis Winston; J.J. McCarthy started. Pick HOU (80.2%) lost by 6.
- Neither Week 7 game carried a model bet. The Week 7 Sunday re-run that would have caught both happened only in a scratch copy.
- Weeks 2-6, 8 and 9: no wrong starter (Week 9's five overrides were all right).
- Week 10 (in progress, not counted in the score): today's 12:38 ET Sunday run still assumed Malik Willis for MIA, source "game file"; Kyle McCord threw 32 passes. No bet on that game. The Reference sheet shows the depth-chart snapshot behind that run was dated 2026-11-11.
- What costs points: three wrong starters in final picks is the "3-4" anchor.
- Confidence: high for games already in nflverse; I cannot verify news timing.

### 8b. Injuries and late news by game day: 1 / 3

- The procedure exists (`OPERATING.md:183`, "Sunday morning — the roster run", from Week 5; the owner asks for it).
- Final archive build time per week since then:

| Week | Final build | Result |
|---|---|---|
| 5 | Sun 10-11 | Ran; the game-day card did not reach his workbook (Excel had it open) |
| 6 | Sat 10-17 | Ran |
| 7 | Wed 10-21 | Sunday run only in a scratch copy |
| 8 | Sat 10-31 | Ran |
| 9 | Fri 11-06 | No Saturday or Sunday run. Monday's scratch re-price found MIN +150 was no longer a bet after the final injury report; the card of record kept it and it lost |
| 10 | Sun 11-15 12:38 | Ran |

- Three failures or skips in six weeks. Since the round-2 guard (10-31) one skip in three.
- Confidence: medium-high (from timestamps and `CLAUDE.md` section 0).

### 8c. Prices match what he can bet: 2 / 2

- From Week 8 each bet carries `still_bet_at` and from Week 9 `bet_range`, in the archive and on the first sheet. Example: "ARI +8.5 (-147) | +9.5 (-152) | +10.5 (-152) | +11.5 (-154)".
- Tests `test_still_bet_at.py` and `test_bet_range.py` pass. All prices are FanDuel's.
- I did not re-derive individual limits.
- Confidence: medium-high.

### 9a. The weekly procedure produces the right files: 2 / 4

- Weeks 1-9 each have picks, leans, meta and closing files and are locked.
- The Week 9 and 10 workbooks match the archive on every cell I checked (see 10a).
- Failures:
  - Week 7's game-day run existed only in a scratch copy.
  - Week 5's game-day card did not reach the workbook.
  - First-published numbers are not preserved for Weeks 1-4.
  - The Week 8 and Week 9 Monday-night re-prices were done in scratch by design, so the card of record can differ from what a game-day bettor should act on.
- The Week 10 Sunday re-run is uncommitted, which is expected mid-week.
- Confidence: medium-high.

### 9b. Tests and guards: 4 / 4

- `pytest tests/ -q`: 272 passed in 7 seconds.
- Regression tests for each named bug:

| Past bug | Test |
|---|---|
| Sign convention | `test_ticket_sign_matches_the_real_bet`, `test_team_records_ats_home_favored_sign_convention` |
| Mixed-book de-vig | `test_devig_pair_is_never_mixed_across_books` |
| Market-prior leak | `test_market_ratings_respect_asof_cutoff`, `test_deployed_model_is_leak_free` |
| QB override | `test_qb_override_actually_reaches_the_projection` |
| Tracker carry | `test_tracker_is_carried_cell_for_cell` |

- Also covered: the replay's walk-forward win %, the workbook guard, the half-point and QB rules.
- Confidence: high.

---

## D. Excel workbook (9 / 10)

Evidence: copies of `NFL_Model_2026_Week10.xlsx` (most recent) and `Week09.xlsx`, read with openpyxl (formulas, and cached values from his Excel save).

### 10a. Numbers and formulas correct: 3 / 4

- Picks sheet against the archive: 78 cells (pick, win %, margin) in Weeks 9 and 10, 0 mismatches.
- Weekly Slate against the leans file: 44 cells (recommendation, edge, home moneyline, odds), 0 mismatches.
- Bet Log:
  - Eleven "Model Bet Value @ Close" cells for Weeks 8-9 match my values.
  - "89 of 136" and "Taking every favorite 91 of 136" are right.
  - The average value cell reads −2.71% on 58.
- Bet Tracker, recomputed from his rows: 46 bets, 29-17-0, P&L +$36.49, ROI 15.9%, bankroll $136.49, average spread CLV +0.98 pts on 21. All match the cached values.
- Chart Data: weekly profit by week and all four bet-type sums match.
- Errors found, both starting in his own cells and neither flagged by the run:
  1. `Bet Tracker!O46` contains `#REF!` (Week 9 CIN @ ATL), and `N46` points at `$G46` where every other row uses `$F`. It was already broken in his Week 9 save and was carried exactly. As a result `E4` (Avg CLV) shows blank.
  2. Row 50 (LV @ SF, spread) has no Line Taken, so the profit-by-bet-type chart leaves out that −$5: the four bars sum to $41.49 against a total of $36.49.
- Neither changes a bet or a result. The Bet Log label "58 bets, FanDuel close" is not exact (2 of the 58 are DraftKings closes).
- Confidence: high.

### 10b. His Bet Tracker carried and charts updated: 3 / 3

- Week 9 to Week 10, all cells rows 1-500, columns A-Z: 55 differences, and every one is his own or his request:
  - His `J6` input (0.37 to 0.567).
  - His five new Week 10 rows (53-57).
  - Eleven closing cells filled (`L48:L51`, `M46:M52`), each matching `week09_closing.csv`.
- `K6` and `M5` are identical. Three charts are present in both, on the same Chart Data ranges.
- The intermediate "(new Sun 1232)" file differs from Week 9 only by the eleven fills.
- I could not see the run's terminal line reporting the fills, and I did not test chart deletion beyond the passing unit test.
- Confidence: high.

### 10c. Usable and honest: 3 / 3

- Picks: every unplayed game ranked by win %, with "vs Market" and the assumed QBs with their source.
- This Week's Bets: bet, market, odds, stake, the bet's own chance, Still a Bet At, Bet Range, and the QB-rule note.
- Honest read:
  - The banner says "No proven edge on the 2021-25 hold-out ... ROI −1.8% (SE 4.0%) on 594 bets; the model said 59.2%".
  - The Reference sheet gives 66.1% vs 66.5% for the favorite, the 82%-called-74% calibration miss, and "How clean is 2021-25? Not fully."
  - The Bet Log carries a favorite baseline row and the value at the close.
- No overstated claim found.
- Nits: Reference B10 still says "Through 2026 Week 7 it was about −2.8%" (the Bet Log shows the current figure); the Bet Log value has no error band.
- Confidence: high.

---

## Five biggest point losses

1. **5c, −6.** The model's bets are worth −2.7% a bet at FanDuel's de-vigged close (t −4.0 on 58 bets; −3.2% without the Week 7 CIN news move). The 33-24-1 record is ahead of the bets.
2. **6a, −4.** The deployed card replayed on 2021-25 at closing prices returns −1.8% (SE 4.0%). Moneyline favorites return −13.3% (SE 5.2%), and the rank-by-chance rule favors them.
3. **2c, −4.** Picks called 80-85% won 73.8% on 107 hold-out games, which trips the "more than 6 pts" anchor.
4. **8a, −4.** Three wrong starters in final archived picks through Week 9 (ATL Week 1; TB and NYG Week 7), and a fourth in today's Week 10 Sunday run (MIA, taken from the game file).
5. **1a, −2, with seven others at −2 each (1b, 2b, 4a, 5a, 6b, 8b, 9a).** On the owner's first goal the model is 0.42 pt behind "take the favorite" on the hold-out (0.70 pt without the 2021+ trend pruning) and 2 picks behind live. Its picks against the favorite win 47% on the hold-out and 3 of 8 live.

## What is genuinely strong

- One canonical replay that matches the live code path and reproduces to the digit in 5 seconds; caches verified equal to a fresh fit and to the live loader.
- A full ablation of the deployed stack, including structural pieces re-run walk-forward, with nothing hurting.
- Honest reporting throughout: the workbook, review and docs say there is no proven edge, show the favorite baseline, and state that the record is running ahead of the bets.
- The weekly review's good-or-lucky section is correct to the last digit against an independent rebuild.
- 272 passing tests with a regression test for every named past bug.
- The tracker carry is exact, cell for cell.
- The injuries factor is the one piece with real hold-out evidence (error t −2.6; t 3.45 as a regressor beside the closing line).

## Rubric gaps (not scored)

- The rubric names Weeks 1-7; nine weeks are now locked. Anchors with counts (8a, 9a) get harder as weeks accumulate.
- 5c's anchors score any bettor who pays normal vig near the close as "significantly negative". The card's line-movement CLV is slightly positive (+0.8% a bet, t 2.5) and earns nothing. The rubric does not say whether the bar is "beat the close" or "beat the close by the vig".
- 2c's "any bucket off by more than 6 pts" turns on one 107-game band at 2.3 SE.
- Nothing scores sub-market results. The hold-out says spreads +7.8% and moneyline favorites −13.3%; the live card has made 16 moneyline-favorite bets.
- Nothing scores selection effects separately from mechanical leaks (the card ranking, the cap, the factor set and the trend prune were all chosen with 2021-25 in view).
- The replay's hindsight on starting QBs and final injury reports is not measured anywhere.
- The live rest weight (0.048 a day) has a clean-fit value of 0.004; no criterion asks whether live weights are supported by the clean fit.
- No criterion covers errors in the owner's own tracker cells that break model-built summaries (the `#REF!` in O46).
- Stale documentation is not scored directly (advisory-mode text; 653-bet numbers beside the 594-bet ones).

## Could not verify

- `run_week.py` was not run, so the live terminal output (card changes, tracker-fill report, stale-override flag) was not seen.
- Whether each wrong starter was knowable before kickoff; I relied on nflverse attempts and the repo's notes.
- The FanDuel closes themselves (taken from the archive; 3 of 136 are DraftKings and flagged).
- Individual "still a bet at" and Bet Range limits (trusted to passing tests), and anything about alt-line rungs.
- How the charts render in real Excel, and that a chart he deleted stays deleted (unit test only).
- Where the trend pull's 3-pt threshold and 1.5-pt cap came from, and whether they were set before looking at 2021-25.
- `factor_lab.py`, `adjust_lab.py` and `selftune_sweep.py` were not re-run; I relied on `ablation.py` and `refit_factors.py`, which cover the same pieces through the canonical replay.
