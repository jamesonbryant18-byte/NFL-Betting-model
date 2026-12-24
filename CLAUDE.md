# CLAUDE.md — context for a fresh session

Read this before touching anything. It is the accumulated result of a long
build-and-audit cycle (2026-08-28 to 08-31, including a 54-agent adversarial
audit) and it exists so you do not re-derive, re-measure, or re-break what is
already settled.

Owner: Jameson. Repo: `jamesonbryant18-byte/NFL-Betting-model` (public on GitHub).
Working copy: `~/Desktop/NFL-Betting-model`. Python: `.venv/bin/python`
(always pass `-W ignore`).

---

## 0. Where things stand (keep this section current)

**Last updated 2026-12-24 (Thu).** This section is the CURRENT state only.
After every session: update it in place, and add a dated entry to the end of
`docs/HISTORY.md` (the full session log, moved out of this file 2026-11-15).

**Season right now**
- 2026-12-24 (Thu): Week 15 LOCKED (model 5-7 SU, favorite 6-6, below the 95% band; card 2-5; season 140-74 SU vs
  favorite 142-72 at publication, card 46-43-1, value -3.1% a bet). Week 16 built with `--qb NO="Spencer Rattler"`
  (Shough ruled out). Card: NO -6.5, NE +2.5, KC +154, CHI -180 (Fri 1pm), CAR -156. No TNF bet. Sunday: re-run with
  `--refresh` and the override; check DeVito (NE +2.5 depends on him; Morton = 6.1 pt swing), Lawrence, Willis, Burrow.
- 2026-12-20 (Sun 12:40 ET): the Wed 12/16 steps were missed. Done Sunday: Week 14 LOCKED (model 11-4 SU,
  favorite 10-5; card 4-3; season 135-67 SU vs favorite 136-66 at publication, card 44-38-1, value -2.9% a bet),
  trend/factor checks run (nothing changed; favorites week 15+ +1.0 now live). Week 15 built Sunday 12:35 from the
  depth chart, then ARCHIVED at his OK (`--archive-anyway`, 12:52 ET, 13 unstarted games only; SF@LAC, SEA@PHI,
  CHI@BUF were played and stay out). Card of record: MIN -200 ML, PIT -2.5, CIN -3.5, IND +1.5, NYJ -4.5, NE +10.5 (MNF),
  MIA +13.5. No `--qb` overrides: web check 12/20 confirmed MIA Willis starts (activated Sat), JAX Ewers (Lawrence out,
  concussion), NO Rattler (Shough out). Open: NE DeVito Q (rib), NE@KC is MONDAY 12/21: re-run `--refresh` for real before
  it (NE +10.5 depends on DeVito; Morton = 6.2 pt swing, 21 mph wind). Lock Week 15 Wed with `review_week.py --week 15`.
  Code fix: `--archive-anyway` no longer re-prices games already played (the first attempt put BUF -3.5 on a game BUF had
  won; those files were deleted and rebuilt).
- Older state below (through Week 13) for reference.
- Weeks 1-13 locked. Straight up 124-63 (1 tie left out); taking every favorite
  126-61 at publication. Expected 122.3 by the model's odds.
- Model's own card 40-35-1, but value at the price taken is -2.8% a bet (+/-1.2):
  the record is running ahead of the bets. No edge shown. CLV: spreads +0.36 pts
  on 46, moneylines +0.3% on 43.
- Week 13: 9-5 SU (favorite 9-5), card 2-2 (NE +9.5, TEN +200 won; JAX +3.5, ATL +5.5
  lost). Process flag: ARI started Slovis, model assumed Beck (Q, back; Slovis priced
  0.0 pt, so no effect on the card).
- Week 14 Sunday roster run 12/13 (`--refresh`, no `--qb`): card now LA +6.5, NO +5.5, DEN -2.5, IND +2.5,
  LAC +2.5, BUF -144 ML (NE +4.5 from Thursday carried, already played); HOU ML dropped, LAC added,
  BUF moved from spread to ML. News 12/13: Stafford, Williams, Daniels all practiced fully, expected to
  play; only QB RISK left is NO (Rattler vs Shough, 0.8 pt, sources disagree). PIT +250 qualified, left off.
  Wednesday build below, for reference. Week 14 built Wed 12/9 (no `--qb`, depth chart). Card: LA +6.5, NE +4.5, NO +5.5,
  DEN -2.5, IND +2.5, BUF -2.5, HOU -154 ML. Left off (top 7 by chance): LAC +138,
  PIT +245. QB RISK: Williams CHI (finger Q), Stafford LA (shoulder Q, 6.0 pt swing,
  LA +6.5 depends on him), Daniels WAS (ankle Q), Shough NO out (Rattler modeled),
  Penix ATL out (Dalton). QB rule keeps bets off MIA, PHI, LV (Mendoza). Week 15+
  favorite fix (+1.0) re-checked in the 12/9 trend report: still FIXED, starts next week.
- His tracker: no Week 12-13 rows (no bets placed). Row 50 (LV @ SF) has no Line Taken.

**The model as it runs** (`config.py` is the source of truth)
- Ridge team + QB ratings, market prior early in the season, home field refit weekly.
- Trend fixes (`data/trends.json`): the model is pulled toward the line on a RAMP,
  half a point per point of disagreement, full 1.5 at 3+ (a switch at 3 until
  2026-11-15); favorites in Week 15+ get +1.0 (the gate turned it on with the ramp;
  it does nothing until Week 15: look at it again before then).
- Game factors: non-QB injuries 0.637 pt per starter out, rest 0.048 pt per day
  (`config.FACTORS`). EPA/play dropped and weekly self-tune OFF since 2026-10-29.
- Win % recalibrated; longshot fix on moneyline underdogs.
- Bets: FanDuel only, spreads + moneylines, flat $5, weekly card of 4-7 ranked by the
  bet's own chance to win. Spread edge 1.5 pts, moneyline edge 3%. No moneyline
  underdog past +250 or favorite past -200 (his cap, 2026-11-15; was -350), no whole-number spreads, no bets on a team
  whose QB has under 8 career starts and under 5 this season. Each bet prints its
  Bet Range and "still a bet at".

**The weekly rhythm** (procedure in `OPERATING.md`)
- Wed: `review_week.py --week N` (locks, records closes, rebuilds the ledger) ->
  `miss_report.py` -> `factor_check.py` -> `run_week.py` for the new week.
- Thu before TNF, and Sat/Sun morning (the roster run): re-run with `--refresh` and
  EVERY current `--qb` override re-passed. Mon before MNF: the same, for real.
- Every run: read the `bet tracker cells:` and `bet tracker charts:` lines (section 7),
  the starter notes, and the QB RISK table. Then commit and push.

**Open, his call**
- His tracker: O46 has `#REF!` and N46 points at column G (copy N45:O45 down); row 50
  (LV @ SF spread) has no Line Taken. Earlier typos he was told about: MIN @ NO line
  1.5 (is -1.5), HOU @ JAX 2.5 (is -2.5), SEA ML -107 in Week 8.

**Where things are**
| For | Read |
|---|---|
| The weekly procedure | `OPERATING.md` |
| What was tested, and the bar a change must clear | `IMPROVEMENT.md` |
| Everything researched, graded and tested, one place | `expert-review/REFERENCE.md`, `expert-review/test_database.csv` |
| The dated session log | `docs/HISTORY.md` |
| The original Aug 2026 validation and audit | `docs/ORIGINAL_VALIDATION.md` |

Review scores live only in `expert-review/` and are kept out of every other
document, so a fresh grader starts unanchored.

**Past weeks' workbooks are his.** 2026-10-07 he asked that the Week 4
workbook be left exactly as he left it. Never delete, regenerate, re-save or
"redo" a past week's `output/NFL_Model_*_WeekNN.xlsx`. Reading it read-only
(review, tracker carry) is fine. That day Excel had it open with AutoRecover
copies from 10/5 and the disk copy was still the 10/4 12:18 build, so his
edits were unsaved. The Week 5 tracker carries whatever is ON DISK, so after he
saves, re-run Week 5 to carry his edits forward.

**Jameson's working preferences:** he wants picks presented as every game's
straight-up winner ranked by confidence, plus the bets. "Redo the week N
picks" = delete that week's three files in `output/` and regenerate (the
CURRENT week only, before kickoff; never a past week he has edited). He wants
everything committed AND pushed to GitHub so the next session has it. He does
NOT want the model to overreact to single games.

---

## 1. The one thing that matters

**This model has no demonstrated edge against NFL closing lines.** It was built
to ship in advisory mode (full analysis, "LEAN" not "BET", zero stakes), a
measured finding, not an unfinished feature. It has run in decision mode since
2026-09-14 by Jameson's choice (`ADVISORY_MODE = False`, flat $5, 4-7 bets a
week; see the end of this section). The finding has not changed.

The original validation, August 2026 (hold-out 2021-25, n = 1,424; kept as
history, the bare ratings before the trend fix and factors):

| metric | model | closing line |
|---|---|---|
| MAE (bare ratings) | 10.154 | **9.762** |
| MAE (deployed `NFLModel`) | 10.079 | **9.762** |
| ATS @ 1.5pt edge | 50.1%, −4.3% ROI | break-even is 52.38% |
| Moneyline @ 3% edge | 38.8%, −9.5% ROI | |

**The model as it runs today: quote these** (`scripts/replay_deployed.py`, one
canonical replay, fit 2013-20, win % walk-forward): straight up 66.13% vs
taking the favorite 66.48% (t −0.7), MAE 9.834 vs 9.762 (t +1.9), Brier 0.2148
vs 0.2115, calibration slope 0.957. Weekly card with today's rules (half-point,
QB rule, ramped trend pull, −200 favorite cap): 457 bets at closing prices, ROI
−3.82% (SE 4.59%). Still no edge; quote these. Earlier figures are superseded:
66.06% / 9.876 / 594 bets −1.81% (before 2026-11-15), 653 bets −0.3% (before
the half-point and QB rules). The script also prints the replay without the
trend gate's 2021+ pruning whenever the gate has pruned something; with the
ramp it prunes nothing.

The decisive test: regress actual result on **both** the closing line and the
model's projection. The model's incremental coefficient on hold-out is
**−0.018 (t = −0.1)**. Zero information beyond the line. The line's coefficient
is 1.07. (That is the bare ratings. The model as it runs now, with the injuries
factor, reads +0.30, t 1.3 on 2021-25 and −0.30, t −0.5 on 2026 Weeks 1-9: the
injuries factor is the only piece carrying anything, and it is not yet proven.)

The tuning seasons (2013-20) showed 53.2% ATS and +1.6% ROI. That gap *is* the
overfitting, made visible. Never quote tuning-season numbers as results.

**Jameson turned `ADVISORY_MODE` off on 2026-09-14** (decision mode: BETs with
half-Kelly stakes then, a flat $5 since 2026-09-30). That was his call, made after seeing the numbers above; do
not flip it back on your own initiative either. Week 1 review: 11-5 straight
up once Monday night was graded (inside the noise band), leans 3-6, one input error (ATL starter changed
after the Wednesday run). No ratings parameters were changed on one week.

---

## 1b. Self-improvement — read IMPROVEMENT.md

The miss-trend checker (`trends.py`) is LIVE since 2026-09-26. The EPA
per-team nudge ran 2026-09-25 to 10-27 and is OFF since 2026-10-29 (neutral on
the canonical replay). Weekly loop:
`review_week.py --week N` → `miss_report.py` → `factor_check.py` → commit
`data/trends.json` → `run_week.py`. What follows is why the ORIGINAL design failed and must not be
brought back.

Jameson asked for continuous week-to-week self-improvement (2026-09-22). The
first version — nudge each team by its raw SCORE residual — was built,
measured, and **rejected**: hold-out MAE goes 10.079 frozen -> 11.065 at full
strength, degrading monotonically, and value picks get worse at every setting.
`alpha=0.1` is a no-op (paired t=-0.08, p=0.93). It fails on the tuning
seasons too. Six signals x 180 configs were then tested
(`scripts/adjust_lab.py`): only EPA margin helps, and only with a per-game
ceiling (0.5 pt: 27/27 variants improve; 2 pt: 1/27). The size of the move,
not the learning rate, is what hurts.

The mechanism, which is the useful part: the weekly refit ALREADY moves a team
in the direction the self-tuner wants, 69% of the time (r=+0.45, n=2,688
team-weeks). But the ridge moves the rating ~0.05 pts per 1 pt of residual,
because most of one game's surprise is noise. The self-tuner adds the raw
residual on top, unshrunk. It is not adaptation vs no adaptation — it is the
same adaptation applied twice, the second time without the shrinkage.

`recency_decay` is the legitimate knob for "react more to recent form" and it
is already at its measured optimum (0.98; 0.90/0.95/0.99/1.00 are all worse).

**The gate is evidence, not the calendar.** A change ships any day of the
season if it improves out-of-sample accuracy. What never clears the bar is a
16-game weekly scoreboard. Process defects (wrong QB, stale line, missing game)
are fixed immediately and need no gate.

## 2. Dead ends — do NOT redo these

Every row was measured on this repo's data. Re-running them wastes tokens and
reaches the same answer.

| idea | result | verdict |
|---|---|---|
| EPA-blended regression target | MAE degrades monotonically 10.19 → 10.23 → 10.29 → 10.35 as EPA weight rises | rejected; `epa_margin_weight = 0` |
| Separate offense/defense ratings | hold-out 10.1530 vs 10.1544, paired t = −0.08 | no-op. In a *margin* regression the two columns are algebraically identical |
| Blowout / MOV dampening | +0.023 pts, t = −1.83 | not significant, and premise is backwards — baseline OLS slope is 1.087, i.e. under-confident |
| Rest (bye, short week) | t = −0.44 / −1.33 / −0.27 / −0.26 | market prices it |
| Weather (wind ≥15, ≥20, cold <32°F) | t = +0.24 / −0.44 / +1.33 | market prices it |
| Travel / timezone crossing | t = −1.46 / +1.15 | market prices it |
| Divisional games | t = −1.23 | market prices it |
| Week 17 / 18 motivation | t = +1.35 / +1.45 | market prices it |
| 480 subset hypotheses | 0 survive Bonferroni, BH-FDR, or permutation max-z | no bettable subset exists |
| Subset replication | tuning-selected subsets have r = −0.03 out of sample | zero predictive value |
| Opening lines instead of closing | entire open-to-close MAE gap is **0.14 pts** vs a 0.39 pt deficit | cannot rescue the model |
| ATS vs openers (looks like 55.3%!) | tuning-window artifact; clean 2021 hold-out gives 49.70%, −5.09% | **false positive** |
| Beat-the-line regression | optimal ridge → ∞ *even on tuning seasons* | strongest evidence against any persistent-mispricing edge |
| Blending model into the line | tuning-optimal weight makes hold-out **worse** than the raw line | optimal weight is zero |
| Score-residual weekly self-tune | MAE 10.079 → 11.065 at full strength | rejected; the EPA version (0.5 pt cap) that replaced it has been OFF since 2026-10-29 |
| Weather × team style (pass-heavy offense in rain/wind) | 2016-20 slope +13 (opposite sign), 2021-25 −1.9 (t −0.3) | rejected 2026-09-25 |
| "Skip value bets in bad weather" | 53.6% (2016-20) vs 42.3% (2021-25) | does not replicate |
| Inexperienced QB (<8 career starts) as a fix | −1.0 / −0.9 once starts are counted correctly | watch list only |
| QB values taken out of the market prior's lines | 2021-25 SU 65.49% vs 66.06% (t −2.0), error t −1.4; 2013-20 SU worse too | rejected 2026-10-31 |
| Smooth trend pull (same 1.5 cap) instead of the 3-pt cliff | rejected 2026-10-31 on card grounds inside the noise; **SHIPPED 2026-11-15** (error t −2.4 / −2.1 in both periods) | live, not a dead end |

Situational factors ship at **zero** in `config.Adjustments`. They are not
missing — they were tested and rejected. Across ~15 hypotheses none reached
|t| = 2, and the market's overall mean ATS residual is −0.04 points.

The only thing that reliably improved accuracy was **leaning harder on the
market**, monotonically — which is the signature of a model whose own signal is
noise being averaged away. Take the accuracy, never call it model improvement.

---

## 3. Gotchas that have already caused real bugs

1. **Sign convention.** `spread_line` is *points the HOME team is favored by*
   (positive = home favored). A bet ticket shows the **negation**: a 7-point
   home favorite reads `DET -7.0`. This shipped inverted once and printed the
   opposite side of every game. All display must route through
   `market.format_spread()`. Internal math (`spread_edge_pts`,
   `projected_margin`, cover probabilities) uses the raw convention — do not
   negate those.

2. **The market-prior leak.** `fit_market_ratings` MUST be called with
   `asof_week=`. Without it, replaying a completed season sees every closing
   line in that year. This moved ratings 0.8 pts and fabricated a **56.5% ATS
   hold-out at z > 2** — a result that looked like a genuine edge. Guarded by
   `test_deployed_model_is_leak_free`. If a result suddenly looks good, suspect
   a leak before believing it.

3. **Verify your edits actually applied.** A `str.replace` that matched the
   wrong indentation silently no-opped, and a fix was claimed in a commit
   message that had never landed. Assert the target exists before writing.

4. **QB starters, and the fillna trap.** This used to read "nflverse only
   populates QB names for PLAYED games." **That is no longer true** — as of
   2026 nflverse pre-fills the starters for the upcoming week, and it fills
   all 32 correctly.

   That change silently broke the override. The slate took its starters via
   `fillna`, so once the columns arrived populated there was nothing to fill:
   every resolved starter *and every explicit `--qb` override* was discarded.
   Verified against the committed code — `--qb KC="Chris Oladokun"` moved the
   KC line by exactly 0.0 points. It now **assigns** rather than fills, and
   `test_qb_override_actually_reaches_the_projection` fails if the path ever
   goes dead again.

   Starters now resolve through `depth.resolve_starters()`, four layers deep:
   `--qb` override → published depth chart (nflverse's daily ESPN pull,
   timestamped) → the game file's own value → `ratings.projected_starters()`
   carry-forward. Where the depth chart and the game file disagree, the run
   prints a WARNING naming both rather than picking silently.

   Names resolve **by player id, never by string**. The depth chart says
   "Michael Penix Jr." where the game file says "Michael Penix"; a string
   match returns replacement level without complaining. `--starters` prints
   all 32 with their source.

   The carry-forward remains the last resort and is the only layer blind to
   the offseason: checked against the live 2026 Week 1 depth charts it was
   wrong for 7 of 32 teams (ATL, CLE, LV, MIA, MIN, NO, NYJ). It was never
   consulted for that slate, because the game file was already right.

5. **Only grid-searched keys may be frozen** to `data/fitted_params.json`.
   Freezing the whole dataclass once pinned hand-set judgment values —
   `market_prior_weight` ran at a stale 0.5 instead of the documented 0.80.
   `config.py` defaults now equal the fitted values; keep them in sync.

6. **macOS Accelerate BLAS emits spurious FP warnings** on large matmuls.
   Inputs were audited and are clean. Suppressed with `np.errstate`; ignore.

7. **ESPN's hosts want OPPOSITE User-Agent behaviour.** This was recorded
   backwards. Measured 2026-09-09, repeatedly:

   | host | with a browser UA | with no UA |
   |---|---|---|
   | `site.api.espn.com` | **403** | 200 |
   | `site.web.api.espn.com` | **200** | 200 |
   | `sports.core.api.espn.com` | 200 | 200 |

   So "always send a User-Agent" is wrong for `site.api` specifically.
   `espn._get_json` tries `site.web.api` with a UA and falls back to
   `site.api` without one. `cdn.espn.com/core/...?xhr=1` returns HTTP 202
   with an empty body and is useless.

8. **The de-vig pair must come from ONE book.** Mixing the best price from each
   side shrinks the overround (4.30% -> 2.34% on a real pair) and inflates every
   edge. Guarded by `test_devig_pair_is_never_mixed_across_books`. Live runs are
   FanDuel-only, so this bites only if `MY_BOOK = None` is ever used again.

---

## 4. How it works (one paragraph)

Ridge-regularized least squares over every game gives each team a rating in
points, opponent-adjusted automatically because teams appear on both sides of
many games. Quarterbacks are fit **jointly** with teams
(`margin = (team_h + qb_h) − (team_a + qb_a) + HFA`), because ~15% of
team-games have a non-primary starter and that swing is worth ~6 points —
larger than home field. Home field is fitted at **~2.1 pts**, not 3 (the
fanless 2020 season came in at 0.17). Games are recency-weighted (decay 0.98/wk,
offseason = 70 wk-equivalents). Early season blends toward ratings backed out
of posted spreads (Week 1 ≈ 80% market, decaying as games accumulate), because
the model has seen no current-season football while the line has priced every
offseason move. Projected margin converts to probabilities by **exponential
tilting of the empirical margin distribution** — which preserves the real spikes
at 3 and 7. Market odds are **de-vigged** before any edge is computed. Staking
is a flat $5 a bet on a weekly card of 4-7 (the half-Kelly code remains behind
`STAKING.flat_stake = None`).

Full detail in `README.md`. Weekly procedure in `OPERATING.md`.

The **workbook** (`excel.py`) is the human interface: Picks, Weekly Slate,
Model Picks %, Game Detail (a dropdown matchup picker driven by INDEX/MATCH
into a hidden `Model Data` sheet), Team Stats, Power Ratings, Bet Tracker,
Bet Log, Rosters, Injuries, Reference. `model.components()` exposes the terms
behind a projection for display and feeds nothing back. Rosters and injuries
come from `espn.py`/`teamstats.py`; graded history from `history.py`; the
tracker's merge-across-runs from `betlog.py`.

---

## 5. Commands

```bash
.venv/bin/python -W ignore scripts/run_week.py                 # next unplayed week
.venv/bin/python -W ignore scripts/run_week.py --week 5
.venv/bin/python -W ignore scripts/run_week.py --qb LV="Name"  # override a starter
.venv/bin/python -W ignore scripts/run_week.py --starters       # print all 32 starters + source
.venv/bin/python -W ignore scripts/run_week.py --no-depth-chart # ignore depth charts
.venv/bin/python -W ignore scripts/run_week.py --archive-anyway # archive a week that already kicked off
.venv/bin/python -W ignore -m pytest tests/ -q                 # 276 tests
.venv/bin/python -W ignore scripts/bet_ledger.py               # the model's bets, graded, one row each
.venv/bin/python -W ignore scripts/build_structural_bases.py   # ratings without prior/QB/HFA (for ablation.py)
.venv/bin/python -W ignore scripts/design_checks.py            # QB counted twice? smooth trend pull? (no, no)
.venv/bin/python -W ignore scripts/half_point_rule.py          # Jameson's no-whole-number rule, replayed
.venv/bin/python -W ignore scripts/backup_qb_rule.py           # why PHI kept getting bet; the QB rule, replayed
.venv/bin/python -W ignore scripts/moneyline_favorites.py      # the card's moneyline favorites, both periods (not shipped)
.venv/bin/python -W ignore scripts/replay_deployed.py          # the model as it runs, on 2021-25
.venv/bin/python -W ignore scripts/ablation.py                 # what each piece is worth
.venv/bin/python -W ignore scripts/refit_factors.py            # re-weight the game factors
.venv/bin/python -W ignore scripts/miss_report.py              # WEEKLY: trend check -> data/trends.json (commit it)
.venv/bin/python -W ignore scripts/miss_report.py --no-save    # look without changing the model
.venv/bin/python -W ignore scripts/build_base_projections.py   # rebuild cache the trend check reads (~1 min)
.venv/bin/python -W ignore scripts/adjust_lab.py               # which self-tune signals help (EPA only)
.venv/bin/python -W ignore scripts/weather_style_test.py       # weather x team style (rejected)
.venv/bin/python -W ignore scripts/run_week.py --no-weather    # skip the Open-Meteo forecast
.venv/bin/python -W ignore scripts/run_backtest.py             # revalidate + refreeze
.venv/bin/python -W ignore scripts/measure_situational.py      # re-test situational factors
.venv/bin/python -W ignore scripts/grade.py --save             # grade every prediction this season
.venv/bin/python -W ignore scripts/grade.py --diagnose --scope all   # systematic error hunt (FDR-corrected)
.venv/bin/python -W ignore scripts/selftune_sweep.py           # does weekly self-tuning help? (no)
.venv/bin/python -W ignore scripts/run_week.py --no-live-odds  # skip the multi-book pull
.venv/bin/python -W ignore scripts/tune.py                     # grid search (~7 min)
```

Fresh machine: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

---

## 6. Data facts (verified, do not re-investigate)

- **`spread_line` is the CLOSING line**, and it is DraftKings. Verified three
  ways: nflverse's pbp dictionary says so; against Sportsbook Reviews Online
  open/close archives (3,766 games, 2007-2021) it sits 0.27 pts from the close
  vs 1.33 from the open; and it matches ESPN/DraftKings 16/16 exactly on a live
  slate. For *unplayed* games it is a live snapshot that freezes at kickoff.
- **Sign conventions** (verified empirically): `result = home − away`;
  `spread_line` positive = home favored; home covers when
  `result > spread_line`. Home cover rate 49.05%, push rate 2.68%, residual SD
  vs closing line **13.20**.
- **Real spread juice runs +100 to −133**, not a flat −110 (median −107). Using
  actual odds moved hold-out ROI from −7.26% to −6.54% — the earlier numbers
  were slightly *pessimistic*.
- **Key numbers**: a point at a line of 2 is worth 2.0% win probability; the
  point crossing **3 is worth 8.1%**. Never use a single average conversion rate.
- **Odds sources**: ESPN exposes only DraftKings (no line shopping). Action
  Network is keyless and gives 6 real books + consensus + opening line. The
  Odds API needs a key (500 credits/mo free; spreads+h2h on `us` = 2 credits
  per call). ESPN deletes odds once a game is final — the feed is live-only and
  cannot be backtested.
- **Line shopping needs the outlier guard.** On a live Week 1 slate one book's
  feed was sign-inverted and unguarded max/min shopping reported a **phantom
  3.0-point better line**, which manufactures bets at a 1.5pt threshold. Use
  `consensus_line()` as the market number; `best_lines(max_dev=1.0)` by default.

---

## 7. Decisions Jameson has already made

- Markets: **spread + moneyline only**. Totals deliberately excluded (a margin
  model gives spread and ML natively; totals would need a separate scoring
  model). Do not add them unbidden.
- Engine: points-based power ratings, not the 0-100 scorecard style of his MLB
  model.
- Data: fully automated pull, no paid subscriptions.
- Validation: backtest first, hold-out required.
- Staking: **flat $5 a bet** (2026-09-30). The original $1,000 bankroll,
  half-Kelly, 2.5% per-bet and 10% weekly caps are still in `config.py` and apply
  only if `flat_stake` is set to None.
- **Decision mode since 2026-09-14** (`ADVISORY_MODE = False`), small bets. The
  original plan was to paper-trade 40-50 picks and decide on CLV; that mark was
  reached after Week 7 and showed no edge. He keeps betting $5 a bet knowing that.
- **One book: FanDuel** (2026-09-25). Do not show other books.
- **Self-tune OFF** (2026-10-29, expert review; he approved). It ran on
  everything 09-25 to 10-27; neutral once the EPA factor was dropped.
- **Trend fixes ON**: change the model for consistent miss-reasons only —
  "don't make the Falcons #1 because they looked good once." Every new
  statistical rule gets tried to be broken before it ships (he approved an
  adversarial audit; it caught a fix-applied-twice bug and set-level
  confirmation).
- **Longshot cap +250** on moneyline underdogs and win-% recalibration.
- **Favorite cap -200** on moneylines (2026-11-15; "that's kinda what we have been
  doing recently": every moneyline favorite bet since Week 7 was -184 or shorter).
  Replayed as a rule it is neutral; it is his preference, not a proven gain.
- **Ramped trend pull** (2026-11-15, "any changes you think can help ... go ahead"):
  lower error in both 2013-20 and 2021-25 (t -2.1, -2.4). See IMPROVEMENT.md.
- **Weekly card: at most 7 bets, at least 4** (2026-10-07), ranked by chance
  the bet wins. Grade his bets from HIS tracker lines (line taken), never the
  model's line. **Grade the MODEL from its own card** (archive / Bet Log),
  never his tracker (2026-10-29). The ranking stays "chance the bet wins": a
  model/market blend was tested and did not replicate (IMPROVEMENT.md).
- **Declined 2026-10-29:** picking the favorite in close games ("basic and
  boring") and game-day injury/QB guardrails (his own check before betting).
- **Bet Tracker closes** (2026-10-29): the build fills FanDuel's recorded close
  into Closing Line / Closing Odds cells he left BLANK, never one he typed,
  and lists them on their own line. Not a carry error.
- **Weather**: shown and fed to the trend checker; no hand-set adjustment.
- **No spread bets at a whole number** (2026-10-31: "I can't do that").
  `THRESHOLDS.spread_half_points_only`: a spread at 3, 7, ... never
  qualifies and is never filler; the game's moneyline is still considered;
  "still a bet at" steps over whole numbers. Replayed it has no measurable
  cost (2013-20 +2.9 pts ROI, 2021-25 -2.5, neither significant;
  `scripts/half_point_rule.py`) but shifts the card toward moneylines.
- **QB rule** (2026-11-04): no bets ON a team whose QB has under 8 career starts
  and under 5 this season. "Lets not have us not bet on rookies": a rookie with 5
  starts is bettable. `qb_rule.py`; replayed it is a guardrail, not profit.
- **Each bet shows its own range of lines, never one flat price limit** (2026-11-04,
  declined flat -120). `NFLModel.bet_range`, column J of This Week's Bets.
- **Bet Tracker cells and formulas: carried exactly, every week**
  (2026-10-13). K6 (his Kalshi price -> sportsbook odds converter), M5 (total
  staked) and any formula or cell he adds to the sheet reach each new week's
  workbook as he left them: never retyped, "tidied", moved or re-ranged (his M5
  stops at row 300; leave it). Every week, read the run's `bet tracker cells:`
  line. It should say "carried exactly as saved" and list his formulas under
  "formulas you added". A `WARNING: the Bet Tracker did NOT carry cleanly` means
  the build changed his sheet: stop, do not hand him that workbook, fix the
  build. The run reads the SAVED file, so remind him to Cmd+S after adding
  anything.
- **Bet Tracker charts: every week, update the ones still on his sheet**
  (2026-10-12). Each weekly build redraws whichever of the model's charts he
  has kept, over all his logged bets, where and at the size he left them. Never
  put back one he deleted, never drop one he kept. Every week, read the run's
  `bet tracker charts:` line and check it against his last save; it should name
  exactly the charts he kept. If it does not (a count of 0, or one "left off"
  that he did not delete), fix that before handing him the workbook. Renaming
  a chart's first series orphans his copy of it (`excel._chart_identity`), so
  do not rename one without carrying the old name. He can ask for a deleted
  chart back, or a new one, at any time.

He also has a separate MLB model (`MLB-Betting-model-`) whose de-vig bug
(comparing against raw implied odds) is still unfixed — he was offered a fix
and has not taken it up.

---

## 8. Working agreement

- **Lead with hold-out numbers.** Never report tuning-season results as
  results. Real money rides on this; a false positive that sends him betting is
  far worse than a missed improvement.
- **Try to break good-looking results before reporting them.** Two near-misses
  already: a 53.2% tuning-season ROI and a leaked 56.5% ATS.
- **Say plainly when something doesn't work.** He responds well to it and the
  whole project depends on it.
- Answer the question asked; he asks direct practical questions and wants
  direct answers.

---

## 9. Known gaps / open items

- The hold-out is not fully clean: the factor set, card ranking, the +250 and
  -200 caps and the ramp were all chosen with 2021-25 in view (the ramp also
  holds on 2013-20). 2026 live is the only untouched test.
- "Favorites in Week 15+" (+1.0) came on when the ramp shipped. On 2021-25 it is
  neutral on error and its card is inside the noise. It first acts in Week 15;
  re-check it in the Week 14 trend report before letting it price a game.
- A long-time starter's value sits mostly in the TEAM rating, and a QB below
  `min_qb_starts` is pooled at replacement level, so losing a starter is
  underpriced (PHI with McKee, Weeks 6-8). The QB rule stops the bets; the
  straight-up pick and margin still use the pooled value. The run WARNS when a
  slate starter is unrated.
- The live rest weight (0.048 a day) is fit through 2025; fit on 2013-20 alone
  it is 0.004. It is harmless and unproven.
- The replay knows every actual starter and the final injury report; a mid-week
  live build has neither. That gap is not measured.
- Forecast wind is Open-Meteo 10 m open-field wind; historical wind is the
  gamebook's stadium reading. Retractable roofs never count as outdoors.
- The trend check reads `data/cache/base_projections_2013_2025.parquet`; rebuild
  it (`build_base_projections.py`) if the ratings engine itself changes.
- Trades are not in the ratings or the injury factor.
- No test covers `backtest.py` directly. `HFA_TEAM_DELTAS` and several config
  knobs are declared but unused. The six-book shopping code (`shop.py`, `odds.py`)
  is kept for `MY_BOOK = None` and is not used live.
