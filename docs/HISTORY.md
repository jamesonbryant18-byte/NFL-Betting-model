# History: the dated session log

Every working session on this model, oldest first, as it was written at the time.
It is a record, not a guide: numbers and rules in older entries were true on their
date and many have since changed. For how things stand now, read `CLAUDE.md`
section 0; for the weekly procedure, `OPERATING.md`; for what was tested,
`IMPROVEMENT.md` and `expert-review/REFERENCE.md`.

Add a dated entry at the END of this file after every session.

---

## 2026-08-28 to 09-24

The build, the 54-agent audit, and Weeks 1-3 are summarized in
`docs/ORIGINAL_VALIDATION.md` and in `CLAUDE.md` sections 1-3. The log below starts
with the changes of 2026-09-25/26.

## 2026-09-25 onward

What changed 2026-09-25/26, all at Jameson's request:

1. **FanDuel only.** `config.MY_BOOK = "fanduel"`: every line, spread juice and
   moneyline pair comes from FanDuel (`shop._attach_single_book`). No
   consensus, no best-of-six shopping table — he bets at one book and asked
   not to be shown others.
2. **Weekly self-tune, EPA version** (OFF since 2026-10-29) (`selftune.py`, `config.SELFTUNE`): each
   team is nudged by how well it actually PLAYED (EPA margin) vs what the
   model projected, never by the final score (the weekly ratings refit
   already uses scores, so a score nudge counts them twice). Max 0.5 pt per
   game. Small, measured at +0.012 pt MAE on the hold-out.
3. **Miss-trend checker** (`trends.py`, `scripts/miss_report.py`,
   `data/trends.json`): the main "learn from mistakes" loop. Fixes a REASON
   the model keeps missing on only if it holds in 2013-2020 AND 2021+ AND
   earns its place alongside the other fixes (per-reason gate, audited).
   As of 2026-09-26 exactly ONE margin fix is live: when the model disagrees
   with the line by 3+ pts, pull it 1.5 toward the line (2021+ MAE
   10.13 → 10.02, t = 6.0). Big/mid favorites, home dogs, night favorites
   and new QB are real but COVERED by it (same cause: compressed spreads).
   Full table, gate and audit in IMPROVEMENT.md.
4. **Longshot fix.** Symmetric win-% recalibration (dogs +151 and longer are
   overrated in both periods, z 6.9 / 5.1; +401 dogs said 25%, won 12-13%)
   and Jameson's hand-set rule: no moneyline dogs longer than +250
   (`THRESHOLDS.ml_max_underdog`). Underdog share of bets 88% → 68%.
5. **Weather** (`weather.py`): Open-Meteo kickoff forecast for every outdoor
   game, shown in the run output, the Weekly Slate and the archive; gamebook
   rain/snow history 2016+ feeds the trend checker. Weather × team style (his
   hypothesis: pass-heavy team in rain) was tested and REJECTED — sign
   opposite in 2013-20, gone in 2021+. Wind and rain/snow favorites are on the
   trend WATCH list; a watch reason is promoted only prospectively (40+ games
   predicted live since 2026, same sign as history, one-sided p < 0.05) and
   must still pass the 2021+ prune. Realistically that takes a season or more.
6. **Workbook**: Weekly Slate gained Weather + Trend fixes columns; new
   **Miss Report** sheet.
7. Mid-week re-runs re-price only unstarted games; Thursday's published pick
   is carried forward untouched.

2026 season so far: Week 1 11-5 SU, Week 2 10-6 SU (locked), Week 3 TNF
ATL 35-14 over GB (model picked GB). Week 3 Sunday/MNF overrides:
`--qb WAS="Marcus Mariota" --qb CHI="Case Keenum"` (Bagent concussion,
Williams doubtful; SEA back to Darnold from the depth chart). Week 3 bets as
of Saturday after the audit fixes: CHI +4.5 $25, MIA +10.5 $25, NYG −138
$25, IND +108 $16, BAL −178 $9. Tuesday's original Week 3 picks are in
`picks/2026/superseded/`. An 11-agent adversarial audit of the new code ran
2026-09-26; every finding is fixed or documented (IMPROVEMENT.md).

**2026-09-28 (Mon, before MNF): factor lab.** Jameson clarified that "adjust
the model" means ADD FACTORS to the core model (what it's missing), NOT
re-rank teams/QBs off results. He cut early-season uncertainty and turnover
luck; asked to test efficiency, matchups, weather, rest/travel, non-QB
injuries, coaching/situation, optimized for BOTH straight-up winners and
betting value. Built `src/nflmodel/factors.py` (pregame, no-leak features;
detailed pbp cached in `data/cache/pbp_wide/`) and `scripts/factor_lab.py`
(ridge fit 2013-20, scored 2021-25). Result on 2021-25: efficiency, matchup,
weather, rest/travel, situation = NO HELP (CV picked max penalty; error
slightly worse). **Non-QB injuries = only candidate**: ~0.62 pts per
full-time-starter-equivalent out, hold-out error -0.09 (t 2.7), SU up in
4/5 hold-out seasons, same coefficient for IR vs weekly report and fresh vs
stale. Vs the LINE it is not significant (fixed-coef t 1.1): helps picking
winners, not proven for betting. NOT wired into run_week — awaiting his call.
Batch 2 same day (`factors.FAMILIES2`, `factors2_2013_2025.parquet`): schedule
spots (letdown/lookahead/after OT/after London/3rd road game), interim coach,
last-3 form vs line, team-specific home field + altitude + surface, referee
crew home bias, 2+ starters out at one unit, total-aware win-% conversion.
ALL no help on 2021-25, alone or on top of injuries (referee "passes" by
0.0004 pts = nothing). Injuries remain the only keeper.

**GAME FACTORS ARE LIVE from 2026 Week 4** (Jameson: "consider more than 3
things", pick favorites, adjust any that perform poorly). `config.FACTORS`:
non-QB injuries 0.703 pt/starter-equivalent out, opponent-adjusted net EPA/play
x1.191, rest-day diff x0.087 (weights = ridge fit 2013-2025). Clean hold-out
(weights fit 2013-20 only, with the live trend pull): SU 65.6% -> 65.8%, error
9.966 -> 9.901, ATS 50.1% -> 52.1%, ML ROI -7.8% -> -1.8%, 3/5 seasons.
Injuries alone is the best BETTING version; EPA was added for winners at a
small betting cost; wind was rejected (sign backwards). Wiring:
`factors.live_factor_shifts` -> `model.factor_adjust` -> `Prediction.factor_adj`;
archived per game (factor_inj/epa/rest/notes); `raw_margin` excludes it so the
trend checker still learns on the frozen model. `--no-factors` opts out. Live
injuries = latest roster status (IR etc.) + this week's Out/Doubtful report,
so a Tuesday run undercounts -- re-run late week. Weekly report card:
`scripts/factor_check.py` (flags a factor at 48+ games and t <= -2; a flag
means re-fit/replace via factor_lab.py, never auto re-weight).
**2026-10-29: EPA/play dropped, weights re-fit** (injuries 0.637, rest 0.048;
see the 10-29 entry below).

**2026-09-30 (Wed): Week 3 locked, stale-QB data fix, Week 4 built.**
Week 3 final 8-8 SU (expected 10.4, inside the band), leans 4-1. His
tracker: 2-2 +$1.74 (the TEN @ NY row is TEN @ NYG, a win the review can't
match -- he was told to fix the matchup text).

The review's "WAS/SEA starter wrong" flags were FALSE. nflverse pre-fills
home/away_qb with the probable starter and does not always correct it:
Week 3 listed Jayden Daniels (sat; Mariota threw all 31) and Drew Lock
(Darnold threw 45). Same in history: 4 games 2022, 32 in 2024, 7 in 2025, and
2026 Week 2 ATL (listed Tua, 0 attempts; Cooper Rush -- the model's override
-- did start, so that -31 miss was NOT an input error). `data.load_games` now
runs `correct_stale_qbs`: a listed QB with ZERO pass attempts for that team
that week is replaced by the attempts leader (nflverse `stats_player_week`,
cached as `qb_attempts_{season}.parquet`). Early in-game injuries (threw >= 1
pass) keep nflverse's listing. Measured 2021-25 hold-out, same code both ways:
MAE 10.090 -> 10.085 (t -0.6), SU 64.08% -> 63.87% (3 games), ATS@1.5
50.46% -> 50.26% -- neutral; shipped as a process-defect fix. Test:
`tests/test_qb_correction.py`.

Week 4 run with `--qb TB="Jalon Daniels" --qb CHI="Tyson Bagent" --qb
WAS="Marcus Mariota"` (Mayfield out 3+ wks; Williams out 3-4 wks, Johnson says
Bagent starts if healthy; Daniels "may sit", market prices Mariota). SEA =
Darnold (depth chart, correct). Bets: JAX +2.5 $25, TB +3.5 $25, CHI -176 $25,
CAR +168 $13, BUF -330 $12. TB +3.5 rests on the rookie being only
replacement level (-2.29); the <8-starts watch item says such QBs run ~1 pt
worse than the model. The model rates Mariota = Daniels (-0.15/-0.16), so the
WAS QB call moves nothing in the model but will move the market line.

**2026-10-04 (Sun):** Week 4 re-run at 12:20 ET, flat $5 stake
(`STAKING.flat_stake`). Bets JAX +2.5, ATL +2.5, CHI -3.5, TB +3, BUF -350,
NYG +118.

**2026-10-07 (Wed): Week 4 locked, Week 5 built.** Week 4 final 11-5 SU
(expected 10.5), leans 4-1-1. The review used to print a push as "loss"
(TB +3, lost 17-14); `review_week.py` now grades leans with
`history.grade_lean`, same as the workbook's Bet Log. Season: 40-24 SU, model
error 9.78 vs closing line 9.63. Factor report card: 16 games, nothing to judge
yet. Trend fixes unchanged.

Week 5 run with `--qb TB="Jalon Daniels" --qb CHI="Tyson Bagent" --qb
BAL="Tyler Huntley"` (Mayfield thumb, out 3+ wks; Ben Johnson named Bagent;
Lamar ankle "unlikely"). WAS = Jayden Daniels from the depth chart (Glazer:
WAS plans to start him; Mariota MCL, out about a month). First build had 10
bets; Jameson: "10 bets seems absurd", wants only the most confident, 4 to 7-8
a week, no forced primetime bet. **Weekly card** (`STAKING.card_max = 7`,
`card_min = 4`, `model._weekly_card`): qualifying bets ranked by the model's
chance the BET wins (pushes left out), top 7 kept, slots already used by bets
on started games count, a thin week is topped up only with positive-EV near
misses labeled FILLER. 2021-25 hold-out: all qualifying 52.2% / ROI -3.9% ->
top 7 by chance 55.4% / -0.7% (se ~3.5%, not an edge); top 7 by biggest edge
was worse (50.8% / -4.4%), so "big edge" is NOT the ranking. Tests:
`tests/test_card.py`. Week 5 card: CIN -310, SEA -162, MIN -1.5, TEN +7.5,
TB +8.5, BAL +3.5, NYG +3.5 (cut: CLE +1.5, ARI +5.5, BUF +138).
His actual Week 4 bets (from his tracker, AutoRecover copy): 4-1, season 6-3
+$16.11; he bet TB +3.5 at -148 (a win), not the model's +3. He types
sportsbook codes ('JAC @ CIN'); `history.TEAM_ALIASES` now matches them.
**BAL +3.5 rests on the QB fit valuing Huntley at +0.36 vs
Lamar +0.71** (0.35 pt apart; the market moved about 6). That is the
ridge-shrunk joint QB fit working as tuned, not a bug. Do not hand-adjust it;
flag it. Re-verify BAL and WAS before Sunday and re-pass all three overrides
on any re-run.

**Closing lines + CLV live from 2026-10-07** (`closing.py`, wired into
`review_week.py` and the Bet Log): the Wednesday review records every game's
close (FanDuel via Action Network, then DraftKings, then nflverse) to
`picks/2026/weekNN_closing.csv` and prints the model's CLV from its
FIRST-published number (`weekNN_first_leans.csv`, kept by `archive_week`) plus
his bets' CLV from the line he typed. Weeks 1-4 backfilled (61 FanDuel, 2 DK,
1 nflverse) but scored from the final card. Season through Week 4: model
spreads +0.35 pts avg on 10 (beat 4, matched 6, worse 0); moneylines +0.1% on
14. Week 5 first-published card seeded 10/7 from the 3:21 PM build. Jameson
now does a **Sunday morning roster run** (OPERATING.md). He saved his Week 4
workbook 10/7 3:48 PM; Week 5 rebuilt after to carry his 9 tracker rows.

**2026-10-08 (Thu night): Game Detail shows BOTH teams.** He complained the
"What drives it" table filled only the Home column (every game-level term
was written there) and Away had just rating + QB. Now every row is points per
team with home − away = net, and a PROJECTED MARGIN row whose two column totals
net to the margin. Per-side inputs come from `factors.live_factor_shifts`
(home_/away_inj_out, _net_epa, _rest, factor_*_home/_away) and
`model.components()` (home_tune/away_tune). Capped terms (self-tune 0.5,
rest 7 days) are scaled so they still net; game-level terms (HFA, situational,
trend fixes) sit under the team they favor. `excel._side_shares` does the
split. Live Week 5 workbook NOT rebuilt (Excel had it open, saved 22:14);
the Sunday morning roster run picks it up. Pre-existing: 2 test_history CLV
failures from b3bc5bb, not yet fixed.

**2026-10-09 (Fri 10:35): Week 5 rebuilt for the both-teams Game Detail.** He
asked whether the old Home-only table meant away inputs were missing from the
math: they never were (every term was already home − away; all 15 Wednesday
margins rebuild exactly from both teams' inputs). Rebuilt with `--refresh`
and the same overrides (TB Jalon Daniels, CHI Tyson Bagent, BAL Tyler
Huntley). His 10:01 save is at `output/superseded/NFL_Model_2026_Week05_saved_2026-10-09_1001.xlsx`;
his 10 tracker rows carried (new: Wk5 TB +8.5 −107 $5 W). Card unchanged
except SEA ML −162 → −174. Depth chart now names Caleb Williams for CHI
(QB RISK 2.2 pt): verify Sunday morning. TB@DAL (played) is no longer in the
Game Detail dropdown, as with any carried-forward game.

**2026-10-11 (Sun 11:58 ET): Week 5 roster run.** Same three overrides, all
confirmed by news (Bagent: Williams ruled out; Huntley: Lamar ruled out Fri;
WAS = Jayden Daniels cleared, NYG = Winston, SEA = Darnold from the depth
chart). **Fixed the Week 4 London bug**: `archive.kicked_off` now counts
kickoff TIME (nflverse `gametime`, Eastern), so the in-progress 9:30 PHI@JAX
game was left as published instead of re-priced (`tests/test_kickoff.py`).
Card vs Friday: CIN ML dropped (-320 -> -360, no longer a price the model
likes), CHI -120 ML added (rests on Bagent at replacement level + GB's injury
count), TEN +7.5 -> +6.5, MIN -1.5 -> -2.5, NYG +3.5 now -110, SEA -172,
BAL +3.5 unchanged. Straight-up pick flipped in NYG@WAS (WAS -> NYG, 50.7%,
WAS injuries). Excel had the Week 5 workbook open; its only unsaved changes
were Game Detail dropdown flips (AutoRecover .xlsb decoded with pyxlsb and
diffed against disk), so his 13:07 save was backed up to
`output/superseded/NFL_Model_2026_Week05_saved_2026-10-09_1307.xlsx` and the
workbook rebuilt; 10 tracker rows carried. Weeks 1-4 checksums unchanged.

**2026-10-12 (Mon, before MNF): Bet Tracker charts; his K6 is pinned.** He
added cells of his own above the tracker table (J5:K6, a Kalshi price ->
sportsbook odds converter with the formula in K6; M4:M5, total staked) and
asked that K6 be kept, plus charts beside the table ("I can always delete what
I want"). The tracker is carried as the sheet itself, so his cells already
survive every build; `tests/test_tracker_carry.py` now pins K6, and
`_sheet_tracker` (the rebuild-from-CSV fallback) writes the same cells.

Four charts sit at R12 on the Bet Tracker, below the frozen rows: profit bet by
bet (title is a cell, so it shows the live bankroll), profit by week, win % vs
the break-even his odds needed, profit by bet type. They read a new hidden
model sheet, **Chart Data** (formulas over tracker rows 12-500, so they move as
he logs bets; a row that is not a graded bet repeats the point before it, so
nothing is ever blank). `excel._tracker_charts`: a tracker that has never had
them gets all four; after that only the ones still on his sheet are redrawn,
where and at the size he left them, so **a chart he deleted stays deleted**.
The model's charts are redrawn every build, never carried: openpyxl does not
read a chart back whole.

Learned by rendering in real Excel (it can be scripted: `osascript`, a scratch
copy opened with `open -g`, "save as PDF", then `close ... saving no`; put the
scratch file under `~/Library/Containers/com.microsoft.Excel/Data/` so Excel
can write beside it, and never touch a workbook he has open):
a legend needs `overlay = False` or it sits on the axis labels; `varyColors =
False` on a scatter chart puts the dots off the line in a PDF/print; a balance
axis would start at $0 and flatten the line, hence profit; openpyxl drops
`roundedCorners` on a second load/save.

The Week 5 workbook was NOT re-run (the unstarted MNF game would have been
re-priced). The charts were added to his 10:28 save in place with one openpyxl
pass. **A plain openpyxl load/save of a workbook Excel has saved drops the Game
Detail dropdown** (Excel moves a cross-sheet list into its x14 block); it was
read from the raw XML and put back, and a cell-for-cell diff (44,287 cells,
styles, formats, dropdowns) came out clean. His save is at
`output/superseded/NFL_Model_2026_Week05_saved_2026-10-12_1028.xlsx`. A dry run
of Week 6 in a scratch copy of the repo carried K6 and all four charts.
His tracker through Sunday: 16 bets, 11-5, +$25.02. His `MIN @ NO` row has the
line typed as 1.5 (at -121 it is almost certainly MIN -1.5), which files it
under spread underdogs; he was told.

**Same afternoon: the charts left on his sheet get updated every week** (his
ask, now a standing rule in §7). He deleted "profit by bet type" and kept three:
bankroll, profit by week, win % vs break-even. The run now prints what it did,
`bet tracker charts: 3 redrawn (...); deleted, left off: profit by bet type`.
When he asked, the deletion was only in the open Excel window (3 charts there,
4 on disk, `saved` false), so a build before he presses Cmd+S would put the
fourth back; he was told to save.

**2026-10-13 (Tue): his tracker cells and formulas, every week.** His ask:
"keep the items like K6 and M5 on the Bet Tracker sheet the same, copy over the
formulas I have added as well, and update the graphs if needed; that should be
part of the weekly run." The carry already did this (the sheet itself comes
through); the run now proves it. After saving, `build_workbook` reads his sheet
back from the new file and compares every cell with the sheet it loaded
(`betlog.tracker_changes`, `excel._tracker_carry_line`), printing
`bet tracker cells: 2140 carried exactly as saved (1968 formulas); formulas you
added: M5, K6`, or a `WARNING` naming each cell that differs. "Formulas you
added" is any formula outside the model's own (`_TRACKER_MODEL_SUMMARY` and
table columns J, K, N, O), so one he adds later is named without a code change.
Rule in section 7. Checked against real Excel: the 380 cells Excel showed in
A1:P60 of his open window matched both his saved file and a scratch Week 6 dry
run, formula for formula. He saved Week 5 at 11:04 with "profit by bet type"
deleted (3 charts on disk now).

**Same day: Week 5 locked, Week 6 built.** Week 5: 8-6 straight up plus a tie
(NYG @ WAS 27-27), model bets 4-3, his own 5-2 (season 11-5, +$25.02). Season
48-31 SU; model error 9.86 vs closing line 9.78. CLV to date: spreads +0.30
pts on 15, moneylines +0.2% on 17, i.e. about zero. Trend fixes unchanged; no
factor near its 48-game verdict. Two review/run defects fixed: the process
check called the tie "a played game with no archived pick" (it now compares
against the archive), and QB RISK listed "Michael Penix Jr." as Penix's own
backup at a 4.0-pt swing (names are compared without suffixes now; the real
ATL alternative is Tua Tagovailoa, 1.0 pt). His `MIN @ NO` tracker row still
has the line typed as 1.5, which shows his CLV on it as +4.0 instead of +1.0.

Week 6 built Tuesday with `--qb TB="Jalon Daniels"` (Bowles 10/9: "we plan on
starting Jalon Daniels against the Steelers"; he is unrated, so replacement
level -2.39). **Re-pass it on every re-run.** Card, $5 each: PHI -1.5, JAX
-2.5, NYG -104, DEN +3 (TNF), IND -340, BAL -225, GB -110; TB +2.5 qualified
and was left off. Unconfirmed, left on the depth chart, check before Sunday:
CHI (Caleb Williams expected back at practice Wednesday; if Bagent starts the
line moves 2.8 pts and ATL +3.5 likely becomes a bet), BAL (Lamar "real chance"
to return; the model rates Huntley within 0.1 pt of him, the market does not),
ATL (Penix questionable, ribs). Tracker carried: 2,140 cells exact, K6 and M5
named, 3 charts redrawn. Weeks 1-5 workbooks' checksums unchanged.

**2026-10-14 (Wed 10:20 ET): Week 6 re-priced ("confirm week 6 picks").**
Re-run with `--refresh --qb TB="Jalon Daniels"` (Garafolo Wed: odds are
Daniels one more week; nflverse's depth chart now lists Mayfield, ignore it).
Excel had nothing open and the Week 6 file was unsaved since Tuesday's build,
so it was rebuilt in place; tracker 2,140 cells exact, K6/M5 named, 3 charts
redrawn; Weeks 1-5 checksums unchanged. Card, $5 each: PHI -1.5, JAX -2.5,
IND -330, GB -116 (unchanged); DEN +3 -> **DEN +2.5 -104** (TNF); NYG -104 ML
-> **NYG +1.5 -122**; **BAL -225 dropped** (Lamar hope moved it to -250);
**ATL +3 -105 added**. TB +2.5 still qualified, left off. New bets were
appended to `week06_first_leans.csv` (Tuesday's rows kept).

**Flagged, not changed: the 3-pt trend-fix trigger is a cliff.** The
"far from the line" fix pulls 1.5 only when the FROZEN projection is 3+ off,
so a game at 3.1 off shows 1.6 of edge and one at 2.9 shows 2.9. Both of
today's new/stronger bets came from crossing it: ATL (line 3.5 -> 3 toward
the model, frozen gap 3.25 -> 2.66, pull switched off, final edge 1.4 -> 2.8)
and NYG (frozen view of NYG fell ~0.5, gap 3.35 -> 2.88, edge 2.4 -> 3.5).
A smooth pull has not been tested on the hold-out; his call whether to.
Still open for the Sunday roster run: CHI (Williams Q hamstring, model assumes
him; Bagent = 2.8 pt toward ATL), ATL (Penix Q ribs; Tua 1.0 pt), BAL (Lamar Q
ankle; Huntley 0.1 pt in the model).

**Same day: "Penix rated better than Williams?"** Yes in the QB column
(Penix +1.57, Williams +0.40), but that column is the QB's share of a JOINT
team+QB fit, not a QB ranking. ATL has many non-Penix games to compare
(Cousins 22 starts 2024-25 at +0.26, Cooper Rush 2026 at -2.15); Williams
started 38 of CHI's last 43, so ridge puts most of his value in CHI's team
rating (+1.34 vs ATL -1.72). Team+QB: CHI +1.74, ATL -0.15. **Found while
checking, untested:** the market prior (54% weight in Week 6) is backed out of
2026 spreads with no QB term, so it already contains each team's QBs, and the
model adds the QB on top. Backing the model's QB values out of those lines
first moves CHI@ATL 0.33 toward CHI (ATL +3 edge 2.8 -> ~2.5, still above 1.5)
and some teams up to 0.76 (ARI +0.76, MIA +0.73, TEN +0.70, TB +0.64 -- teams
that started backups). Needs a 2021-25 hold-out test before any change; his
call. Script: scratch only, logic is in this paragraph.

**2026-10-17 (Sat 13:10 ET): Week 6 roster run** (he asked Saturday, not
Sunday). News: Hurts OUT (calf blood clot, found moving on a Wed ultrasound),
Tanner McKee starts; Lamar OUT Fri, Huntley starts; Mayfield OUT, Jalon Daniels
starts (Bowles Fri); Winston starts for NYG; Penix cleared, no designation;
**Caleb Williams Questionable** (full practice all week, Bears decide by Sun
11:30 ET; if Bagent starts, 2.8 pts toward ATL, re-run with
`--qb CHI="Tyson Bagent"`). Run: `--refresh --qb TB="Jalon Daniels" --qb
PHI="Tanner McKee" --qb BAL="Tyler Huntley"`. **Re-pass all three.** McKee is
unrated (replacement level -2.39), same as Daniels. Excel had Week 6 open with
an unsaved tracker row (his TNF bet, SEA @ DEN DEN +3.5 -121 $5 W) and J6
0.53 -> 0.547; he saved at 13:06 and closed it, the save matched the open
window cell for cell, backed up to
`output/superseded/NFL_Model_2026_Week06_saved_2026-10-17_1306.xlsx`. Tracker
2,149 cells exact, K6/M5 named, 3 charts redrawn; Weeks 1-5 checksums
unchanged. Card vs Wednesday: **PHI -1.5 -> PHI +3.5 -122** (line moved 5,
CAR -3.5; straight-up pick flipped to CAR 53.5%; the bet rests on McKee at
replacement level and the <8-starts watch item says such QBs run about 1 pt
worse than the model), **ATL +3 dropped** (line now +1.5, still qualifies,
ranked 9th), **BUF -245 added**; NYG +1.5 -122, JAX -2.5 -110, IND -340,
GB -118 unchanged; DEN +2.5 carried (TNF). Straight-up flip: CHI -> ATL
(53.5%). CLV note: first_leans keys on game+market+team, so Wednesday's
PHI -1.5 stays the number CLV is measured from for PHI spread (about -5 pts
against the model from the Hurts news). Left off: KC -7.5, ATL +1.5, BAL -3.

**2026-10-19 (Mon, before MNF WAS @ SF): Week 6 graded, NOT locked.** The
review was run with `lock_week` stubbed out (meta.json unchanged), so **lock
it Wednesday with `review_week.py --week 6`**, which also records the closes.
Sunday: 6-7 SU (expected 8.7, band 5.4-11.9, noise); FanDuel's closing
favorites went 7-6. Card 3-4 (DEN +2.5, BUF, GB won; NYG +1.5, PHI +3.5,
JAX -2.5, IND -340 lost), -$8.91 at $5. No input errors (Williams, McKee,
Huntley, Daniels all correct). Provisional CLV of the Saturday card vs
FanDuel's close: spreads +0.5 PHI, 0 on the rest; moneylines IND -340 ->
-290 (-2.9%), GB -118 -> -104 (-3.1%), BUF even. Dropped bets closed worse
(BAL -225 -> -174, lost; ATL +3 -> +1.5, lost). Season: 54-38 SU, model
error 9.55 vs close 9.39, card 19-18-1. **He left the model's IND -340 out
of his tracker on purpose** (it lost); it stays in the archive/Bet Log as a
model bet. NYG +1.5 is not in his tracker either (unknown if he bet it).
His tracker: Week 6 3-2 +$0.63, season 14-7 +$25.66. His `HOU @ JAX` row has
Line Taken 2.5 for JAX (the favorite, so -2.5): result unaffected, but CLV
shows +5.0 instead of 0.0; with the `MIN @ NO` typo his season spread CLV
reads +1.05 on 11 when it is about +0.32. He was told.

**2026-10-21 (Wed): Week 6 locked, Week 7 built.** Week 6 final 7-7 SU
(MNF WAS @ SF right; expected 9.5, band 6.2-12.8, noise), card 3-4, no input
errors. Closes recorded (14 FanDuel). Season 55-38 SU, model error 9.49 vs
close 9.31. CLV from first-published numbers: spreads +0.10 pts on 20,
moneylines -0.3% on 22 -- the market is not being beaten. His tracker:
14-7 +$25.66 (no MNF bet logged). Trend fixes unchanged (statuses and the
one live pull identical; win-% calibration slope re-estimated 1.492 ->
1.485). Factor card at 45 games: **EPA/play t = -1.7 (helped 14, hurt 21)**;
the 48-game verdict lands after Week 7 -- if t <= -2 it is flagged for a
re-fit/replacement in factor_lab.py, never an auto re-weight.

Week 7 run with `--refresh --qb TB="Jalon Daniels" --qb BAL="Tyler Huntley"
--qb PHI="Tanner McKee"`. **Re-pass all three.** Hurts out for the season
(DVT/pulmonary emboli, IR). Mayfield Q: threw Mon, thumb swelled; Bowles
game-planning for Daniels (Mayfield = 2.4 pts to TB if he plays). Lamar Q:
no practice since 10/4 (Huntley = Lamar within 0.3 pt in the model; the
market will move more). SEA = Darnold (Macdonald rejected benching him for
Lock; nflverse game file still says Lock, ignore it). Replacement level is
now -2.86 (was -2.39). Byes: BUF, JAX, LAC, WAS. TNF NE @ CHI = no bet.
PIT @ NO is a 9:30 ET international game. Card, $5 each, exactly 7
qualified: DEN -4.5, PHI +4.5 (MNF; rests on McKee at replacement level),
CIN +2.5 -100, PIT -174, CLE -126, MIA +205, DET -172. Tracker 2,183 cells
exact, K6/M5 named, 3 charts redrawn; Weeks 1-6 checksums unchanged.
Sunday roster run: verify TB (Mayfield) and BAL (Lamar).

**2026-10-25 (Sun 12:50 ET): Week 7 roster run, SCRATCH COPY ONLY.** Lamar
OUT (Huntley), Mayfield PLAYED (depth chart had him; the TB="Jalon Daniels"
override was dropped). Re-pass only `--qb BAL="Tyler Huntley" --qb
PHI="Tanner McKee"`. Sunday card: DEN -4.5, PHI +4.5 (MNF), DET -190, CLE -130,
PIT (carried); CIN +2.5 and MIA +205 dropped. His open workbook had unsaved
tracker rows, so the real rebuild waited -- and never happened: the archive
(`week07_*.csv`) is still the WEDNESDAY build, and that is what Week 7 grades.

**2026-10-26 (Mon, before MNF DAL @ PHI): Week 7 graded, NOT locked** (review
run with `lock_week` stubbed; lock Wednesday with `review_week.py --week 7`,
which also records the closes). Straight up 8-5 (expected 8.4, noise); every
pick was the market favorite except CIN @ BAL (picked BAL, lost). Wednesday
card 6-0 with PHI +4.5 pending (DEN -4.5, CIN +2.5, PIT -174, CLE -126,
MIA +205, DET -172; +$29.55 at $5). Expected about 3.3 wins by its own
numbers; a sweep was ~2.5% (model) / ~1.5% (market). Model error 9.95 vs close
9.96 that week (Week 6: 7.37 vs 6.71); season 9.54 vs 9.41. Provisional CLV
from first-published numbers: DEN 0, CIN +5.5 pts (Lamar news; the model's own
number was more pro-BAL than the close), PIT -1.1%, CLE +0.8%, MIA +4.8%, DET
+4.0%; season spreads +0.34 pts on 22, moneylines +0.1% on 26. By EPA the
Week 7 card "deserved" 5-1 (DET out-played) and Week 6 4-3; three Week 7 wins
were by exactly 3. Nothing in the code or config changed between the Week 6
and Week 7 cards (only trends.json, statuses identical). Factor card at 58
games: EPA/play t -1.7 (46 games), not flagged. Process: NYG started J.J.
McCarthy (model used Winston from the depth chart; 0.1-pt swing, no bet
affected); TB Daniels->Mayfield was caught only in the scratch Sunday run.
The review flagged "Michael Penix" vs "Michael Penix Jr." as a wrong QB; fixed
(process check compares `teamstats.normalize_name`). His tracker: Week 7 6-0
+$25.46, season 20-7 +$51.13. His CIN +2.5 was bought at -199 on Sunday (alt
line; the market was CIN -3), so the tracker's +5.5 CLV on it overstates it;
the real value is about zero.
MNF re-priced in a scratch copy (`--refresh`, same two overrides): unchanged,
PHI +4.5 -112 at FanDuel, model DAL by 2.5, edge 2.0 (needs 1.5), cover 58.4%.
Injuries counted (PHI: D. Smith, Wicks, N. Smith, Carter out, Dickerson IR;
DAL: Winters, Turpin out, J. Thompson IR; net 0.2 to DAL). It stops qualifying
at +4 (edge 1.48) or if Barkley (Q, 0.74 starter-eq = 0.5 pt) is ruled out
(edge ~1.46). Rests on McKee at replacement level; the <8-starts watch item
(-0.86 if applied) would also drop it below 1.5. Real Week 7 workbook NOT
rebuilt (MNF pick unchanged); his 11:00 save is untouched.

**2026-10-27 (Tue 21:20 ET): Week 7 locked** (he asked to grade only, no Week 8
picks). MNF DAL 38-21 at PHI: straight-up pick DAL right, PHI +4.5 lost. Final
9-5 SU (expected 8.9, noise); card 6-1 (+$24.55 at $5). Closes recorded (14
FanDuel). Season 64-43 SU (59.8%), model error 9.59 vs close 9.41 (market
sharper by 0.19). CLV from first-published numbers: spreads +0.33 pts on 23,
moneylines +0.1% on 26 -- 49 bets, the 40-50 mark the plan set. The two big
spread moves were QB news (CIN +5.5 Lamar out, PHI -4.5 Hurts out) and
roughly cancel; the rest are mostly 0 or +1. Moneylines are flat: no edge
shown yet. His tracker (saved 21:16, Excel closed): Week 7 6-1, season 20-8
+$46.13. Process check: TB (Daniels assumed, Mayfield started; caught only in
the scratch Sunday run) and NYG (Winston vs McCarthy). Trend check: the one
live fix unchanged; divisional underdogs moved absorbed -> watching (2021+
MAE no longer improves; neither status is applied). Factor card at 59 games:
EPA/play t -1.7 on 47, not flagged. Weeks 1-7 workbook checksums unchanged.

**2026-10-29 (Thu): expert review round 1, fixes shipped.** He asked for a
grade on seven live weeks ("whats working and what hasnt and why, lets do more
of whats working and fix what isnt"). Goals, in order: straight-up accuracy,
then edge bets that are "great and not lucky". Locked, bug-checked only:
FanDuel, spreads + moneylines, $5 a bet, 4-7 bets a week. A fresh grader scored
round 1 against a locked rubric (now `expert-review/`, committed: rubric v2,
brief, research, grades; scores stay there, out of the repo docs, and a
grader gets a copy of the repo without that folder, so it starts unanchored;
`expert-review/README.md` says how to re-grade without redoing the research).
He approved every fix except "pick the favorite in close games" ("basic and
boring") and game-day QB guardrails (his own check). Branch
`expert-review/round-1`, merged to main:
- Replay = live: the market prior uses the week being predicted in both
  (`fit_market_ratings`). One canonical replay, `src/nflmodel/replay.py` (fit
  2013-20, score 2021-25), behind `scripts/replay_deployed.py`, `ablation.py`
  and `refit_factors.py`. Quote these numbers, never a lab's own rebuild.
- EPA/play factor DROPPED (Brier worse, t +2.0); `config.FACTORS` = injuries
  0.637, rest 0.048. Self-tune OFF (neutral once EPA was out).
- Win-% slope fit on the model as it runs (trends adds the factors): 1.483 ->
  1.402. Caches rebuilt with the live loader; trend gate still holds.
- `review_week.py`: VS THE FAVORITE and GOOD OR LUCKY? (`scorecard.py`), graded
  from the archive, never his tracker (his call). Moneyline CLV de-vigged at
  both ends; non-FanDuel closes flagged.
- Bug in a locked part: a spread price borrowed from the stored line was
  labeled FanDuel's; now labeled and warned.
- His Bet Tracker: blank Closing Line/Odds cells filled from FanDuel's recorded
  close (his ask), listed on their own line after `bet tracker cells:`.
- Workbook: 'Bet Wins %' is the bet's own chance (was the game's win %); Bet
  Log adds Favorite, Favorite Right?, Model Bet Value @ Close; Reference
  verdict rewritten. The 2 test_history failures fixed; 236 tests.
Deployed model on 2021-25: SU 65.99% vs taking the favorite 66.48%; error
9.876 vs line 9.762; card ROI +0.7% (SE 3.6%), model said 61.5%, won 55.6%.
Live Weeks 1-7: 64-42 vs favorite 67-39; card 25-19-1 but value at the price
taken -2.8% a bet (+/- 1.5%). The card-ranking blend he asked about was
tested and not switched (IMPROVEMENT.md).

**Week 8 built 2026-10-29 11:49 ET (before TNF CAR @ GB), on the fixed
model**: `run_week.py --week 8 --refresh`, NO overrides (the depth chart
already has BAL Lamar Jackson, Questionable ankle, full practice Wed, reported
likely to play; PHI Tanner McKee, Hurts on IR for the season). Card, $5 each:
PHI +5.5 (rests on McKee at replacement level, -3.30), MIN +3.5, SEA -3,
LV +1.5, MIA +7, BUF -168 (assumes Lamar; Huntley = 1.5 pts toward BUF).
TNF CAR @ GB: no bet, GB 66.8%. Straight-up picks against the market
favorite: LV over NYJ (52.6%), DEN over KC (50.6%). Tracker: 2,242 cells
exact, K6/M5 named, 3 charts redrawn, 42 blank closing cells filled from
FanDuel. Weeks 1-7 checksums unchanged. `week08_meta.json` records
factor_weights and selftune_alpha 0. **Sunday roster run: verify BAL; if Lamar
sits, re-run with `--qb BAL="Tyler Huntley"`.** His tracker typos still show
in its CLV columns now that closes are filled: MIN @ NO line 1.5 (is MIN
-1.5), HOU @ JAX 2.5 for JAX (is -2.5); his alt-line rows (CIN +2.5 at -199,
TB +3.5 at -148) are measured against the main-line close.

**2026-10-31 (Sat): expert review round 2 shipped, Week 8 re-run.** A second
fresh grader (same rubric v2) found: the replay's win-% margin table still
held 2021-25's own scores; `grade.py` graded rematches with the earlier
meeting and ties as losses; two game-day cards never reached the record
(Week 5 overwritten by his open Excel, Week 7 run only in a scratch copy).
He approved all ten fixes ("ship only what holds" for the design tests).
Branch `expert-review/round-2`, merged:
- Replay win % walk-forward (`replay.win_plan`): each season's slope and
  margin table from earlier seasons only. 2021-25: SU 66.06% vs favorite
  66.48% (t -0.6), MAE 9.876 vs 9.762, Brier 0.2158 vs 0.2115, calibration
  slope 0.962 (picks called 80-85% won 73.8% on 107, -2.3 SE), card 653 bets
  ROI -0.3% (SE 3.6%). Quote these. The Reference sheet now lists the choices
  made after looking at 2021-25; 2026 live is the only untouched test.
- `grade.py` scorecard: own week, ties as ties, vs the favorite with a band.
- Review: the model's bets by market, side, price, edge; graded ledger
  `data/model_bet_ledger_2026.csv` (rebuilt by the review; commit it).
- "Still a bet at": every bet prints and archives the worst number or price
  at which it still qualifies (`NFLModel.still_qualifies`, trend pull
  re-decided at each number); This Week's Bets has the column.
- `run_week.py` never writes over a workbook Excel has open
  (`workbook_guard.py`: asks Excel only if it is running; saves beside it as
  `... (new Sun HHMM).xlsx`; the archive updates either way), prints `CARD vs
  the last build`, and flags a `--qb` override as STALE when the depth chart
  names a QB who is not on the injury report.
- Ablation now has the market prior (helps: error t -3.1), joint QB fit and
  home field (small, not significant); nothing hurts.
- Tested, NOT shipped (`scripts/design_checks.py`): QB values taken out of the
  market prior (SU 65.49% vs 66.06%, t -2.0) and a smooth trend pull at the
  same cap (error t -2.4 but SU flat, fewer bets, card -1.8% vs -0.3%, and
  the trend gate then switched on a fix it had rejected). The cliff stays.

Week 8 re-run Sat 10/31 (`--refresh`, NO overrides; TNF CAR @ GB carried, no
bet). Card, $5 each, with "still a bet at": MIN +3.5 -122 (+3), PHI +5.5
-105 (+4; rests on McKee at replacement level -3.30), LV +1.5 -115 (+1),
SEA -3 -115 (-3), MIA +7 -115 (+7), BUF -174 (-194; assumes Lamar, who is
off the injury report), TEN +12.5 -110 (new; +12.5). Straight up: LV over
NYJ is the one pick against the favorite; KC @ DEN flipped to KC (52.5%).
The depth chart snapshot is still Wed 10/28: do the Sunday roster run.
Tracker 2,284 cells exact, K6/M5 named, 3 charts redrawn; Weeks 1-7
checksums unchanged.

**2026-10-31 (Sat, afternoon): the reference and the half-point rule.** Jameson
asked for everything researched, graded and tested written down as a reference
and a database: `expert-review/REFERENCE.md` (one document) and
`expert-review/test_database.csv` (every test, one row each; 68 rows). **Check
both before testing any idea, and add a row for every new test.** Also asked:
no spread bets at a whole number ("I can't do that");
`THRESHOLDS.spread_half_points_only`, see section 7.
Week 8 re-run 12:33 with the rule (`--refresh`, NO overrides; TNF carried), $5
each, with "still a bet at": MIN +3.5 -122 (+3.5), PHI +5.5 -105 (+4.5; McKee at
replacement level -3.30), LV +1.5 -115 (+1.5), SEA -168 moneyline (was SEA -3;
-218), BUF -174 (-194; assumes Lamar), TEN +12.5 -110 (+12.5). MIA +7 dropped
(whole number; the game has no bet). Straight up unchanged: LV over NYJ the one
pick against the favorite, KC over DEN 52.5%. Depth chart still Wed 10/28: do
the Sunday roster run. Tracker 2,284 cells exact, K6/M5 named, 3 charts redrawn;
Weeks 1-7 checksums unchanged.

**2026-11-02 (Mon, before MNF CHI @ SEA): "why do you bet the eagles all the
time".** The card bet PHI with McKee three weeks running (+3.5, +4.5, +5.5);
PHI lost by 11, 17 and 17. Cause (`scripts/backup_qb_rule.py`, output in
`expert-review/backup-qb-rule/`, tests 69-70): the joint team + QB fit puts
most of a long-time starter's value in the TEAM rating (Hurts alone +0.3 to
+0.9), and McKee sits at the pooled replacement level (-2.4 to -3.3). So
Hurts -> McKee was priced at 2.6 pts (Week 6) to 4.2 (Week 8) against a
5-pt market move, and the model sat 2.5-3 pts above FanDuel on PHI every McKee
week. Same blind spot 2013-25: bets on backup-QB teams won 41-52% while the
model said 58-61%, in both periods. "No bets on a team whose QB has under 8
career starts" (the trend checker's own definition): +16.8 units 2013-20
(t 1.2), +1.7 2021-25 (t 0.2). It costs nothing and earns nothing measurable,
and it would have stopped all three PHI bets (2026 bets it flags: 2-4-1).
Offered as Jameson's call, NOT shipped. Week 8 card from final scores, MNF
pending: LV +1.5 W, BUF -174 W, TEN +12.5 W, MIN +3.5 L (by 4), PHI +5.5 L;
SEA -168 Monday. The ledger was rebuilt from the archive: its Week 8 rows had
still been the Saturday 12:00 build (SEA -3, MIA +7).

**2026-11-02 (Mon 15:20 ET, before MNF CHI @ SEA): Week 8 Sunday graded, NOT
locked** (review run with `lock_week` stubbed; lock Wednesday with
`review_week.py --week 8`, which also records the closes). 11-2 SU through 13
games (expected 8.5, noise). Favorite 10-3 at publication and at FanDuel's close;
the one pick against it (LV over NYJ) was the difference. Misses: DAL 73.3% (ARI
33-30), KC 52.5% (DEN 28-24). Error 10.08 vs close 10.46 on the 13. Season 75-44,
one tie left out (63.0%), favorite 77-42; the "64-43 / 59.8%" written after Week
7 counted the Week 5 tie as a miss, it was 64-42 (60.4%). Scores match ESPN on
all 13. No input errors. Card 3-2, +0.35 units, +$1.77 (LV +1.5, BUF -174, TEN
+12.5 won; MIN +3.5 lost by 4, PHI +5.5 lost by 17); season 28-21-1. Provisional
value at the FanDuel close (scratch only, closes not recorded): every bet negative,
-6.2% a bet (+/- 3.2), season -3.1% (+/- 1.4), 24.4 wins expected by the close vs
28 actual. CLV from first-published numbers: PHI, MIN, LV 0, TEN -1.0, BUF +1.1%.
His tracker at the 14:59 save: Week 8 3-2 +$2.56, season 23-10 +$48.69, no SEA row.

MNF re-priced in a scratch copy at 15:01 (`--refresh`, no overrides); archive and
workbook NOT touched, so the card of record stays SEA -168 at 69.1%. Now: FanDuel
SEA -186 / CHI +156, SEA -3.5 (-102) / CHI +3.5 (-120). Model SEA 66.0%, by 4.5
(Saturday 69.1%, 5.4). Still SEA moneyline: edge 3.5% vs the 3% minimum, model EV
+1.5% of stake. No spread bet (1.0 pt edge, needs 1.5). The whole drop is the injury
factor, +0.88 SEA -> -0.11 CHI: the Saturday 12:33 build predates the final report
(SEA Cross 0.78, Shaheed 0.64, Nwosu 0.52, V. Jones 0.01; CHI Monangai 0.41 starter-eq
x 0.637 = the 0.988 swing exactly). Williams and Darnold both start. `still a bet at`
prints SEA -186, but `still_qualifies` steps 5 cents (-186 -> -191), so the real
cutoff is about -190 (-190/+158 edge 3.16%, -192/+160 2.89%). Bradford (SEA G, Q,
0.98 starter-eq on last year's snaps = 0.62 pt = ~2% win) out would kill the bet at
-186 (only 0.16 pt of room). Trades are not in the ratings or the injury factor
(Nelson to SEA, Simmons to CHI). Not locked; closes not written.

**2026-11-04 (Wed): Week 8 locked, QB rule and Bet Range shipped, Week 9 built.**
Week 8 final 11-3 SU (expected 9.2, noise), favorite 10-4; MNF CHI 34-17 at SEA.
Card 3-3, -0.65 units. Season 75-45 with 1 tie left out, favorite 77-43, error 9.75
vs close 9.57; card 28-22-1, +6.55 units, value at the price taken -3.1% a bet
(+/- 1.4). CLV: spreads +0.22 pts on 29, moneylines +0.2% on 28. Trend fix unchanged.
His tracker 23-11, +$43.69. His SEA row is ML at -107 vs a -180 close (a loss either
way, but its +12.6% CLV looks like a typo; he was told).

**QB rule** (`qb_rule.py`, `THRESHOLDS.qb_min_career_starts` / `qb_min_season_starts`):
his version of test 70. No bets ON a team whose QB has under 8 career starts AND under
5 this season; either clears him, so a rookie with 5 starts is bettable. Betting
against that team is still allowed. Replayed, card refills: 2013-20 +12.8 units
(t +0.94), 2021-25 +6.6 (t +0.61). A guardrail, not profit. It is in the canonical
replay: `replay.card(d)` is rule on, `replay.card(d, model=NFLModel())` is rule off.
**Hold-out card with today's rules: 594 bets, won 52.7% vs 54.3% break-even, model said
59.2%, ROI -1.81% (SE 3.97). Quote this, not -0.3% on 653** (spreads 246 bets +7.77%,
SE 6.10; moneylines 348 bets -8.58%, SE 5.20).

**Bet Range** (`NFLModel.bet_range`, first sheet column J, run output, archive):
he declined one flat -120 limit (test 72) and asked for each bet's own range of lines.
Spreads: each half-point number with its worst price, up to 2 pts above the bet's
number, `TB +5.5 (-136) | +6.5 (-158)`. Moneylines: `DEN -214 or better`,
`MIN +125 to +250` (top end = longshot cap). `still_qualifies` moneylines now step one
cent and cross even money, so that column agrees. It is where the model says bet, not
proven profit: 2013-25 spreads said 57.6%, won 54.6%; 2021-25 moneylines said 60.0%,
won 50.3%. Alt-line rungs have no history. Text in a cell may not start with + or -
(`excel._safe_text` adds a visible apostrophe), hence the leading team name.

Week 9 built 10:48 ET with `--refresh --qb BAL="Joe Fagnano"` (Huntley out, Minter named
Fagnano for TNF; depth chart still says Huntley). Card, $5 each: DEN -152, CIN -164
(Sun 9:30 AM), TB +6.5 -114, LV +9.5 -108, IND +5.5 -106, MIN +148 (MNF), CLE +136.
WAS +215 qualified, left off. TNF JAX @ BAL: no bet. QB rule: BAL Fagnano (0/0), PHI
McKee (5 career, 3 this season; PHI +148 kept off). **Sunday roster run: CLE (Watson Q
concussion; Sanders has 7 career, 0 this season, so CLE +136 comes off if Sanders starts;
it also has only 2 cents of room, limit +134). MIN (Murray Q; Wentz 1.0 pt). LA
(Stafford Q). LV: one CBS preview called Cousins out for the season, but Raiders
previews, the depth chart and ESPN's injury feed have him starting; if rookie Mendoza
starts, LV +9.5 comes off.** Tracker 2,346 cells exact, K6/M5 named, 3 charts redrawn.
Weeks 1-8 checksums unchanged. First sheet opened in real Excel from a scratch copy.

**2026-11-06 (Fri 10:33 ET): TNF graded, Week 9 re-run on QB news.** TNF JAX 33,
BAL 10: model JAX by 8.3 (76%), FanDuel JAX -9.5, no bet; right straight up, missed
by 14.7 vs the line's 13.5 (Fagnano 10/18, 60 yds, 2 INT). Week 9 1-0 SU. He asked
"no Sam Darnold, check current injury reports". Re-run with `--refresh --qb
BAL="Joe Fagnano" --qb SEA="Drew Lock" --qb MIN="Carson Wentz" --qb PHI="Joe Milton"
--qb CLE="Shedeur Sanders"` (re-pass all five). News (ESPN feed, Fri AM): Darnold OUT
(quad + cracked rib, week-to-week); Lock Q (elbow, limited Thu; if he can't go,
Milroe = QB rule on SEA); Watson "unlikely to start" (Rapoport), Browns' official
word later Fri; Wentz named MNF starter; Milton named PHI starter over McKee;
Stafford full practice; Cousins starts. Card: TB +6.5 -115, DEN -2.5 -120 (was DEN
-152; line moved to 2.5), LV +9.5 -110, IND +5.5 -105, NO -162 (NEW, replaces CLE
+136, which the QB rule took off), CIN -166 (Sun 9:30), MIN +150 (room only to
+144). NO -162 rests on Sanders at replacement level (-3.58; 3.0-pt swing): if
Watson is cleared, re-run with CLE back on the depth chart and NO comes off. The
model prices Darnold -> Lock at 0.3 pts while FanDuel moved SEA 11.5 -> 8.5; SEA is
no bet (cover 51.4%). His 10:31 save backed up to `output/superseded/`; workbook
rebuilt in place (not open); tracker 2,346 cells exact, K6/M5 named, 3 charts
redrawn. No Week 9 rows in his tracker yet. Weeks 1-8 checksums unchanged.

**2026-11-09 (Mon 08:40 ET, before MNF BUF @ MIN): Week 9 graded, NOT locked** (review
run with `lock_week` stubbed; meta.json still `"locked": false`; lock Wednesday with
`review_week.py --week 9`, which also records the closes). 13-1 SU through 14 games
(expected 9.5, z +2.0, luck; no input errors). Only miss: NE 59.1% (GB won 45-27 at
NE). Every pick was the market favorite; favorite also 13-1. Season 88-46 with 1 tie
left out (65.7%), favorite 90-44, expected 86.4 by the model. Card 5-1, +2.87 units
(TB +6.5, DEN -2.5, IND +5.5, NO -162, CIN -166 won; LV +9.5 lost by 21); season
33-23-1, +9.42 units. Provisional value at FanDuel's close (scratch only, closes not
written): week +1.1% a bet (+/- 3.8), season -2.6% (+/- 1.4) = no edge. Biggest
values: NO -162 vs -235 close (Watson news), IND +5.5 vs +3.5. CLE +136 (taken off
Friday by the QB rule) closed +194 and lost 22-23. His tracker at the 08:36 save:
Week 9 5-0 (no LV, no MIN row yet), season 28-11 +$61.44.
MNF re-priced in a scratch copy at 08:38 (`--refresh`, same five overrides); archive
and workbook NOT touched, so the card of record stays MIN +150. **Now NO BET**: FanDuel
MIN +148 / BUF -176, model MIN 41.5% (Friday 42.4%), market 38.7%, edge 2.8% vs the
3% minimum. The whole drop is the final injury report: Jauan Jennings (MIN WR, 0.72
starter-eq) and Josh Palmer (BUF WR, 0.34) both Out after Friday's build, net
0.24 pt to BUF (matches -0.058 -> -0.302 exactly). It qualifies again at
+150 or longer (checked by re-pricing at each cent, overround held). Wentz starts
(Murray out). Ledger rows for Week 9 added.

**2026-11-11 (Wed): Week 9 locked, Week 10 built.** Week 9 final 14-1 SU
(only miss GB @ NE), favorite also 14-1; season 89-46 + 1 tie, favorite 91-44.
Card 5-2 (LV +9.5, MIN +150 lost), season 33-24-1; value at the close
-2.7% a bet (+/-1.3%) = prices taken were worse than the close, record ahead
of the bets. CLV season: spreads +0.27 pts on 33, ML +0.2% on 33. Trend check:
no change to the fixes; factor check ok (88 games). Week 10 built with
`--qb SEA="Drew Lock"` only (Darnold out per Macdonald; Lock has a minor
oblique). Card: SEA -6.5, MIN +138 ML, ARI +9.5, DAL +4.5, NYG -134 (TNF WAS @
NYG), CIN -184, NO -138. Open QB questions to settle before Sunday: BAL
(depth chart Brissett vs game file Huntley vs Fagnano, 2.8 pt swing), LAC
Herbert Q, KC Mahomes Q, NYG McCarthy Q, CLE Watson (report Out, ESPN says
plans to start), MIN (model assumes Cousins from depth chart; Wentz started
Wk9), PHI (Milton vs McKee). SEA @ LV rests on Mendoza at replacement level;
LV is blocked by the QB rule. TNF is Thursday, so re-run Wed night / Thu AM.


**2026-11-15 (Sun): Week 10 roster run, then expert review round 3.** Roster run
12:38 ET, `--refresh --qb SEA="Drew Lock"`: card NO -106 ML, ARI +9.5, DAL +4.5,
MIN +2.5 (-100), plus NYG -134 placed Thursday (lost). SEA -6.5 and CIN -184
dropped. From the game file Sunday night, not locked: card 1-4 (MIN +2.5 won).

Round 3 (same rubric v2, fresh grader, Weeks 1-9 locked; grade and fix list in
`expert-review/round-3/`). Shipped on branch `expert-review/round-3`:
- **Depth chart bug that put a bet on the card.** `depth.resolve_starters`
  dropped a chart QB1 who had never played an NFL game and kept the game file's
  older name without a word, and it cut snapshots off at the WEEK's first kickoff
  (Thursday), so a Sunday run read Wednesday's chart. Week 10: ARI priced with
  Gardner Minshew and MIA with Malik Willis while the chart had listed Carson
  Beck and Kyle McCord QB1 since Wed 11/11. ARI +9.5 was bet; with Beck (0 starts)
  the QB rule blocks it. Now: the rookie is used at replacement level and the swap
  is printed; each team's chart is read up to its own kickoff
  (`depth.kickoff_cutoffs`). `tests/test_depth_chart_week.py`.
- `replay_deployed.py` prints the hold-out WITHOUT the 2021+ trend pruning
  (`replay.unpruned_state`): 65.77% SU, MAE 9.893, card -2.37% on 579. Quote both.
- The run names broken formulas on his Bet Tracker (`bet tracker formulas with an
  error`), never repairs them. His O46 has `#REF!` and N46 points at column G
  (copy N45:O45 down to fix); row 50 (LV @ SF spread) has no Line Taken.
- Ledger: `p_market_at_bet` (de-vigged two-sided price at publication) and
  `odds_source`.
- Tested, NOT shipped (`scripts/moneyline_favorites.py`): the card's moneyline
  favorites lost 13.3% on 2021-25 (t -2.6) but made 2.9% on 2013-20; favorites
  past -200 are negative in both (-3.4%, -10.0%, neither significant). A rule
  would be drawn from the hold-out alone. His call; live 2026 they are 10-6.
- **Monday night re-price is now a REAL run** (OPERATING.md), not scratch: a bet
  the final injury report kills comes off the card of record (Week 9 MIN +150).
- Stale text fixed: advisory-mode wording, 653 bets / -0.3%, Reference sheet.
275 tests. **Week 10 workbook NOT rebuilt** (games in progress); the new run
output shows from the next build. Lock Week 10 Wed with `review_week.py --week 10`.

**2026-11-15 (Sun night, later): pushed; docs reorganized; -200 cap and ramped trend
pull shipped.** He said "go ahead", asked for the repo to be organized with nothing
contradicting or repeated (this file, `docs/ORIGINAL_VALIDATION.md`, the short README
and the current-state-only `CLAUDE.md` section 0 date from here), then: "I like a -200
cap thats kinda what we have been doing recently" and "any changes you think can help
those other things not done go ahead and do them". Shipped: `ml_max_favorite` -200
(every moneyline favorite bet since Week 7 was -184 or shorter; past -200 the model was
1-2 this season); the trend pull as a ramp (error better in both periods, t -2.1 /
-2.4; the gate then keeps "favorites in week 15+" at +1.0). Hold-out now: SU 66.13% vs
favorite 66.48%, error 9.834, slope 0.957, card 457 bets -3.82% (SE 4.59%). He was told
the card number is no better, only the accuracy. Nothing done for value at the close,
past process misses, or unarchived Week 1-7 stakes: no model change fixes those.
Week 10 workbook not rebuilt; Monday's real re-run of BAL vs LAC will use the ramp.
276 tests.

**2026-11-18 (Wed): Week 10 locked, Week 11 built.** Opened with just "NFL betting
model" (Wed = lock + build). Week 10 final 9-5 SU (expected 9.2), card 1-4, season
98-51 SU, card 34-28-1, value at the close -2.9% a bet (+/-1.3), CLV spreads +0.27 on
37, ML +0.1% on 37 = no edge. His tracker 29-16 +$41.49. Trend report: no change to
the fixes; factor check ok (102 games). Week 11 (13 games, six byes): IND +12.5, TB +7.5,
NO +11.5, BAL +2.5, MIN +138 ML. Tracker carried exactly (M5, K6), 3 charts redrawn,
O46 still #REF!.

**2026-11-22 (Sun): Week 11 Sunday roster run.** Opened with "NFL betting model", then
"1" (the roster run). News check: ARI Beck out (Josh Johnson, override added), Mayfield
active per DraftKings 11:48 ET, Geno Smith no designation, BAL Brissett (Lamar Jackson
IR), MIN Kirk Cousins (Kyler Murray out), PHI Milton, MIA McCord, NYG McCarthy.
Unverified: NO Shough, SF Purdy vs Mac Jones (Q). IND@HOU played Thursday (lost 26-3), so
IND +12.5 is already placed and carried. Card vs Wed: TB +7.5 -> +3.5 (-105), MIN +138 ->
+146, BAL -110 -> -105; NO +11.5 unchanged. Tracker carried exactly (M5, K6), 3 charts
redrawn, O46 still #REF!.

**2026-11-28 (Sat): Week 11 locked, Week 12 built late, five games replayed blind.**
Opened with "NFL betting model but pretend the games that have happened this week
havent do your predictions and bets for everything and then grade yourself".
Week 11 final 9-4 SU (expected 9.3), card 2-3, value at the close -6.5% a bet;
season 107-55 SU, card 36-31-1, value -3.2% (+/-1.2). Trend fixes unchanged; factor
check ok (115 games). News check: Maye, Herbert, Beck, Purdy out, all already handled
by the depth chart; no `--qb` overrides.

Blind replay: scratch copy with the five finished games' scores, play-by-play, QB
stats and Week 12 roster rows (those ten teams) erased, then the normal run on all
16 games with no hand settings. Lines are FanDuel's last pregame numbers (not what a
Wednesday run would have seen) and the injury report is the final one. Card: IND +5.5,
TB -174, NE -158, SEA -118, PIT +205. Played games: pick LA W, CHI W, DAL L (PHI
39-38), BUF W, DEN L (PIT 27-5) = 3-2, the same five teams as the favorites; margin
error 9.67 vs FanDuel line 9.80; spread side by margin (GB, DET, PHI, BUF, PIT)
2-2-1, none but PHI more than 0.4 pt off the line; PIT +205 won (+$10.25), value at
the de-vigged price -4.0%. Not in `picks/` and not in any season total.

Official record: `run_week.py` will not archive a week that has begun, so a one-off
wrapper called `archive_week(force=True)` on the unstarted slate only (11 games;
asserted no played game was in it). Same four live bets and numbers as the blind run.
Tracker carried exactly (M5, K6), 3 charts redrawn, 9 blank closes filled, O46 still
#REF!.

**2026-12-01 (Tue): Week 12 locked, Week 13 built.** Opened with "NFL betting
model" (all of Week 12 final). Week 12 on the 11 recorded games: 8-3 SU (expected
7.4), favorite 8-3, card 2-2 (IND +5.5, NE -158 won; TB -174, SEA -118 lost),
value at the close -0.3% a bet (+/-4.0). Season 115-58 SU vs favorite 117-56,
card 38-33-1, value -3.0% (+/-1.2), CLV spreads +0.38 on 42, ML +0.1% on 41.
Process check flags only the five games never published. Trend fixes unchanged;
factor check ok (126 games). His saved tracker (11/28 15:03) has no Week 12 rows;
31-19, +$35.16. Excel was running with no workbook open (leftover Week 12 lock
file), so nothing unsaved was visible.

Week 13 built with `--refresh`, no `--qb`. FanDuel 14/14. Card: JAX +3.5, NE
+9.5, NO +6.5, ATL +4.5, PIT +124, TEN +240, all value bets against the model's
pick; TNF KC @ LA no bet. QB rule: Beck, Milton, McCord. News 12/1: Herbert in
concussion protocol (Uiagalelei if out), Purdy decision after Wed practice, Shough
Q (model prices Rattler at only 0.3 pt, so NO +6.5 would overstate if Shough sits),
Beck Q (Slovis), Williams and Burrow expected to play, Watson and Maye out
(Sanders, DeVito already modeled). No Week 13 injury report existed yet, so the
injuries factor reflects reserve lists only. Tracker 2,520 cells exact, M5/K6
named, 3 charts redrawn; earlier workbooks' checksums unchanged.


**2026-12-02 (Wed): Week 13 re-run, tracker O46 repaired.** Opened with "NFL betting
model"; he said "re run fix the error", and that the missing Week 12 rows are because he
placed no Week 12 bets. Web news searches returned older seasons only, so no QB status
was taken from them. His Week 13 file (saved 10:17) was backed up to output/superseded/,
then N46 (pointed at column G) and O46 (`#REF!`) were rewritten in the sheet XML to the
row-45 pattern (O46 = -0.0025, a ML at -182 vs close -180); charts and other cells left
alone. Re-run `--refresh`: tracker 2,521 cells carried exactly, M5/K6 named, 3 charts
redrawn, no formula-error line. Card: JAX +3.5, NE +9.5, ATL +5.5, TEN +200 ML; NO +6.5
(now 7.0, whole number) and PIT +124 dropped. Row 50 (LV @ SF) still has no Line Taken.

**2026-12-09 (Wed): Week 13 locked, Week 14 built.** Opened with "NFL betting model".
Week 13 9-5 SU (expected 9.4), favorite 9-5, card 2-2 (value at the close +1.3% a bet,
+/-7.9). Season 124-63 SU vs favorite 126-61, card 40-35-1, value -2.8% (+/-1.2), CLV
spreads +0.36 on 46, ML +0.3% on 43. Process check: ARI Slovis started, not Beck.
Trend check: fixes unchanged (favorites week 15+ still FIXED +1.0); factor check ok
(140 games). Week 14 built, no `--qb`, FanDuel; tracker 2,521 cells exact, M5/K6
named, 3 charts redrawn. Card: LA +6.5, NE +4.5, NO +5.5, DEN -2.5, IND +2.5,
BUF -2.5, HOU -154. Week 13 workbook untouched (saved 12/2 10:19).

**2026-12-13 (Sun): Week 14 roster run.** Opened with "NFL betting model". Web news:
Stafford (shoulder) full practice, Williams (mallet finger) off the injury report, Daniels
(ankle) full practice and MRI clean: no `--qb` overrides. Ran `--refresh --week 14`; FanDuel
lines. vs the Wed 12/9 build: BUF -2.5 became BUF -144 ML, DEN -2.5 now -120, IND +2.5 now
-110, HOU -154 dropped, LAC +2.5 added. Card of record: NE +4.5 (Thursday, played), LA +6.5,
NO +5.5, DEN -2.5, IND +2.5, LAC +2.5, BUF -144. QB rule keeps bets off MIA, PHI, LV.
Tracker 2,521 cells exact, M5/K6 named, 3 charts redrawn, no formula-error line.

**2026-12-20 (Sun): catch-up.** Opened with "NFL betting model" then "retry". The Wed 12/16 lock and Week 15 build had not
been run. Ran `review_week.py --week 14` (locked; model 11-4 SU, favorite 10-5, card 4-3, season SU 135-67, CLV spreads
+0.31 on 53, ML +0.4% on 45), `miss_report.py` (no change), `factor_check.py` (ok, 155 games), then `run_week.py --week 15`
at 12:35 ET with no overrides. Archive refused (3 games already played, week never published), so Week 15 is on screen and in
the workbook only. Card: MIN -200, PIT -2.5, CIN -3.5, IND +1.5, NYJ -4.5, NE +10.5, MIA +13.5; ATL +230 qualified, left off.

**2026-12-20 (Sun, later): Week 15 archived.** He said "you do those checks" and "run it for today" (he missed a week for
finals). QB web check: MIA Willis starts, JAX Ewers, NO Rattler, NE DeVito Q (NE@KC is Monday). Ran `--refresh
--archive-anyway`: the flag also switched off the skip-started-games filter, so CHI@BUF (played, BUF 34-28) was priced and
BUF -3.5 entered the card. Caught it before commit, fixed `run_week.py` (started games are never re-priced, flag only
forces the archive), deleted the week15_* picks files and re-ran. Archive = 13 games, 7 bets. 276 tests pass.

**2026-12-24 (Thu): Week 15 locked, Week 16 built.** Opened with "NFL betting model". The Wed 12/23 steps had not been
run. Week 15: model 5-7 SU (expected 8.3, z -2.1), favorite 6-6, card 2-5; his tracker 1-5, -$20.33 (season 32-25,
+$9.83). No wrong-quarterback flag. Trend fixes unchanged; factor check ok (168 games). Week 16 built with `--refresh`,
then re-run with `--qb NO="Spencer Rattler"` (web: Shough ruled out); card unchanged: NO -6.5, NE +2.5, KC +154,
CHI -180, CAR -156. Tracker carried, M5/K6 named, 3 charts redrawn, 11 blank closing cells filled from FanDuel.
Earlier workbooks' checksums unchanged. 276 tests pass.
