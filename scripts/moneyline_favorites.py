"""
moneyline_favorites.py — do the card's moneyline favorites earn their place?

Expert review round 3 (2026-11-15): on 2021-25 the card's moneyline favorites
returned -13% while its spreads returned +8%, and ranking the card by "chance
the bet wins" pulls it toward exactly those bets. Before changing anything the
same split has to show up in 2013-2020, the seasons the rules were built on.
Canonical replay, live rules, closing prices. Scores a rule in BOTH periods:

  as shipped            the card as it runs
  no ML favorites       a moneyline at minus odds never qualifies (card refills)
  ML favorites to -200  only favorites priced -200 or shorter are dropped

    .venv/bin/python -W ignore scripts/moneyline_favorites.py
"""
import sys

sys.path.insert(0, "src")
import numpy as np

from nflmodel import replay

d = replay.deployed()


def show(label, x):
    if not len(x):
        print(f"    {label:<30} none")
        return
    se = x.units.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else float("nan")
    dec = x[x.out != "P"]
    print(f"    {label:<30} {len(x):>4} bets  won {(dec.out == 'W').mean():.1%}  said "
          f"{x.chance.mean():.1%}  ROI {x.units.mean():+.2%} (SE {se:.2%}, t {x.units.mean() / se:+.1f})")




for name, seasons in (("2013-2020 (rules were built here)", replay.TUNE),
                      ("2021-2025 (hold-out)", replay.HOLD)):
    p = d[d.season.isin(seasons)].reset_index(drop=True)
    p.attrs = d.attrs
    b = replay.card(p)
    ml, sp = b[b.market == "MONEYLINE"], b[b.market == "SPREAD"]
    print(f"\n  {name}")
    show("card as shipped", b)
    show("spreads", sp)
    show("moneyline favorites", ml[ml.odds < 0])
    show("  -101 to -150", ml[(ml.odds < 0) & (ml.odds >= -150)])
    show("  -151 to -200", ml[(ml.odds < -150) & (ml.odds >= -200)])
    show("  -201 and longer", ml[ml.odds < -200])
    show("moneyline underdogs", ml[ml.odds > 0])
    show("card without ML favorites*", b[~((b.market == "MONEYLINE") & (b.odds < 0))])
    show("card without ML fav past -200*", b[~((b.market == "MONEYLINE") & (b.odds < -200))])
print("\n  * bets removed, slots NOT refilled (an upper bound on what a rule could change).")
