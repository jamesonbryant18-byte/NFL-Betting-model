# Round 3: what was changed (2026-11-15)

Branch `expert-review/round-3`. 275 tests pass (272 before).

| # | Change | Where | Verified by |
|---|---|---|---|
| 1 | A depth-chart QB1 with no NFL games is used (replacement level) and the swap printed, instead of silently keeping the game file's name | `src/nflmodel/depth.py` `resolve_starters` | `tests/test_depth_chart_week.py::test_chart_starter_with_no_nfl_games_is_used_and_reported` |
| 1 | Each team's depth chart is read up to its own kickoff, not the week's first game | `depth.kickoff_cutoffs`, `depth_chart_starters(asof=dict)` | `test_sunday_game_reads_the_chart_up_to_its_own_kickoff`; the 2025 Week 5 leak test still passes |
| 2 | Hold-out replay without the 2021+ trend pruning | `replay.unpruned_state`, `scripts/replay_deployed.py` | Output in `fix-outputs/replay_deployed.txt`: 65.77%, 9.893, card -2.37% on 579; equals the grader's own numbers |
| 3 | Advisory-mode wording, 653/-0.3% card numbers, incremental-coefficient note | `README.md`, `CLAUDE.md` section 1, `scripts/design_checks.py` docstring, `OPERATING.md` | Read back |
| 3 | Reference sheet "through Week 7" text; Bet Log close label | `src/nflmodel/excel.py` | Tests pass; shows from the next workbook build |
| 4 | Run names tracker formulas showing an error; never repairs them | `excel._tracker_carry_line` | `tests/test_tracker_carry.py::test_broken_formula_on_his_sheet_is_named_not_repaired` |
| 5 | Ledger columns `p_market_at_bet`, `odds_source` | `src/nflmodel/scorecard.py`, `data/model_bet_ledger_2026.csv` | Every earlier column identical for Weeks 1-9 (checked); 41 of 63 rows have the market chance (all moneylines, spreads from Week 8) |
| 6 | Monday night re-price is a real run | `OPERATING.md` roster run, step 8 | Procedure only |
| 7 | Moneyline favorites, both periods | `scripts/moneyline_favorites.py`, `fix-outputs/moneyline_favorites.txt` | NOT shipped: 2013-20 +2.86% (400 bets), 2021-25 -13.32% (232 bets) |

Not done: the Week 10 workbook was not rebuilt (games in progress, Excel running). The
new run output and labels appear on the next build. No hold-out number changed: the
replay uses actual starters, so the depth-chart fix affects live runs only.

## After the round (same day, Jameson's follow-up)

"I like a -200 cap ... and any changes you think can help those other things not done go ahead."

| Change | Where | Verified by |
|---|---|---|
| No moneyline favorite past -200 (was -350) | `config.THRESHOLDS.ml_max_favorite` | Replayed as a rule in both periods: neutral (`fix-outputs/moneyline_favorites.txt`); tests pass |
| Trend pull is a ramp (full at 3 pts), not a switch | `trends.MARGIN_CANDIDATES`, `trends.FAR_FULL_AT`, `data/trends.json` | `fix-outputs/ramp_and_cap.txt`; `tests/test_trends.py::test_far_from_the_line_pull_is_a_ramp_not_a_switch`; 276 tests |
| Hold-out headline numbers updated everywhere they are quoted | `README.md`, `CLAUDE.md`, `OPERATING.md`, workbook Reference text (`excel.HOLDOUT`) | `fix-outputs/replay_deployed_after_ramp_and_cap.txt` |

What these address from the grade: 2c (the 80-85% band now reads 82% called, 82% won),
2a (error 9.834 vs the line's 9.762, t +1.9), 3c (the cliff is gone), 1b (picks against
the favorite 110 -> 57 on the hold-out), 6a's moneyline-favorite finding. What they do
not address: 5c and 6a overall. The replayed card is -3.82% (SE 4.59%) on 457 bets,
a lower point estimate than before and inside the noise. Not re-graded.
