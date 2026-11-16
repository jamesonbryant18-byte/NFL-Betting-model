# Round 3 fix list (graded 2026-11-15, 62/100, rubric v2)

Jameson's instruction for this round: "make the grade, explain the fixes, then
execute." So these were explained and applied in one pass; nothing touches the four
locked choices or anything he declined before.

## Fixes (applied)

1. **Depth chart reader dropped rookie starters and stopped at Thursday.**
   Criterion: 8a, 8b | Est. gain: +2 to +4 going forward | Effort: S | Risk: low
   Why: 2026 Week 10's Sunday run priced ARI with Gardner Minshew and MIA with Malik
   Willis while the chart had listed Carson Beck and Kyle McCord as QB1 since Wednesday.
   ARI +9.5 was bet on that; the QB rule would have blocked it with Beck (0 starts).
2. **Show the hold-out without the 2021+ trend pruning.**
   Criterion: 4a, 1a | Est. gain: +1 to +2 | Effort: S | Risk: low
   Why: the trend gate drops a reason when it hurts 2021+, so the headline hold-out has
   seen those seasons once. Unpruned: 65.77% straight up (vs 66.06%), error 9.893 (vs
   9.876), card -2.37% (vs -1.81%).
3. **Stale headline text.**
   Criterion: 4a, 3c, 10c | Est. gain: +1 | Effort: S | Risk: low
   Why: README and CLAUDE.md said "ships in advisory mode"; CLAUDE.md still quoted 653
   bets / -0.3%; the Reference sheet said "through Week 7"; the Bet Log said every close
   is FanDuel's (2 of 58 are DraftKings').
4. **Name broken formulas on his Bet Tracker.**
   Criterion: 10a | Est. gain: +1 | Effort: S | Risk: low
   Why: O46 holds #REF! and blanks Avg CLV; it was carried silently. Carried exactly
   (his sheet is never repaired), now named in the run output.
5. **Ledger: the market's chance at bet time, and the price source.**
   Criterion: 5a | Est. gain: +0 to +1 | Effort: S | Risk: low
   Why: two of the fields the grader listed as missing can be derived from the archive.
   Stake and cover chance for Weeks 1-7 cannot be recovered.
6. **Monday night re-price becomes a real run.**
   Criterion: 8b, 9a | Est. gain: +1 going forward | Effort: S | Risk: low
   Why: Week 9's MIN +150 stopped qualifying after the final injury report but stayed on
   the card of record because the re-price was done in a scratch copy.
7. **Test moneyline favorites in both periods; ship only what holds.**
   Criterion: 6a | Est. gain: 0 unless it holds | Effort: S | Risk: med
   Why: the card's moneyline favorites returned -13.3% on 2021-25. Result: +2.9% on
   2013-20. Does not hold in both periods. NOT shipped.

## Needs your input

- **Your tracker, O46 and N46** (Week 9, CIN @ ATL): O46 has #REF! and N46 points at
  column G. Copy N45:O45 and paste onto N46:O46.
- **Your tracker, row 50** (LV @ SF, spread): Line Taken is blank, so the bet-type chart
  data is $5 off. Type 9.5 in F50.

## Strategy questions

- **Moneyline favorites.** Lost on the hold-out (232 bets, -13.3%, t -2.6), fine on
  2013-20 (400 bets, +2.9%). Favorites priced past -200 are negative in both (-3.4%,
  -10.0%), neither significant. Live 2026: 10-6, +0.29 units, value at the close -3.1%.
  Options: leave as is; cap moneyline favorites at -200 (like your +250 dog cap); or
  drop moneyline favorites. Any of these would be chosen with 2021-25 in view.
- **The 3-point trend cliff** (3c): a smooth pull tests better on error in both periods
  and was not shipped in round 2 on card grounds inside the noise. Still your call.
- **Picks against the favorite** (1b): 47% on the hold-out, 3 of 8 live. A "52%+ to go
  against the favorite" rule scores 66.69% vs 66.06%. You declined favorite-based rules.

## Not fixable

- 5c (0/6): the bets are worth -2.7% at the close (t -4.0). No process change creates
  an edge.
- 2c (0/4): one calibration band; refitting to it would be fitting to the test.
- 8a, 8b, 9a past misses (Weeks 1, 5, 7, 9) already happened.

## Rubric gaps the grader raised (not scored; adding any makes v3)

5c's bar ("beat the close" vs "beat the close by the vig"); 2c turning on one 107-game
band; nothing scores sub-markets or selection effects; anchors with counts get harder as
weeks pile up; the live rest weight (0.048) has a clean-fit value of 0.004.
