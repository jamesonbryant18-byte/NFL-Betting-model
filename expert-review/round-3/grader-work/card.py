import sys; sys.path.insert(0,'src')
import numpy as np, pandas as pd
from nflmodel import replay
from nflmodel.model import NFLModel
from dataclasses import replace
from nflmodel.config import THRESHOLDS, STAKING
d=replay.deployed(); hold=d[d.season.isin(replay.HOLD)].reset_index(drop=True); hold.attrs=d.attrs
b=replay.card(hold); b.to_csv(sys.argv[1]+'/work/holdout_card.csv',index=False)
def s(x,nm):
    if len(x)==0: return
    se=x.units.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else np.nan
    dec=x[x.out!='P']; print(f'  {nm:<28} n={len(x):4d} win {(dec.out=="W").mean():.3f} said {x.chance.mean():.3f} ROI {x.units.mean():+.4f} se {se:.4f} 95% [{x.units.mean()-1.96*se:+.3f},{x.units.mean()+1.96*se:+.3f}]')
s(b,'ALL'); s(b[b.market=='SPREAD'],'spreads'); s(b[b.market=='MONEYLINE'],'ML')
print('bets/week dist',b.groupby(['season','week']).size().value_counts().sort_index().to_dict(), 'weeks',b.groupby(['season','week']).ngroups,'of',hold.groupby(['season','week']).ngroups)
print('whole-number spread bets',int(((b.market=='SPREAD')&(b.side.str.split().str[1].astype(float)%1==0)).sum()),'odds range ML',b[b.market=='MONEYLINE'].odds.min(),b[b.market=='MONEYLINE'].odds.max(),'spread odds',b[b.market=='SPREAD'].odds.min(),b[b.market=='SPREAD'].odds.max())
# independent settle check
m=b.merge(hold[['game_id','result','spread_line','home_moneyline','away_moneyline','home_spread_odds','away_spread_odds']],on='game_id')
def settle(r):
    tm=r.result if r.home else -r.result
    if r.market=='SPREAD': tm+= float(r.side.split()[1])
    o=r.odds; pay=o/100 if o>0 else 100/abs(o)
    return pay if tm>0 else (0 if tm==0 else -1)
print('settle mismatches',int((np.abs(m.apply(settle,axis=1)-m.units)>1e-9).sum()))
exp_odds=np.where(m.market=='SPREAD',np.where(m.home,m.home_spread_odds,m.away_spread_odds),np.where(m.home,m.home_moneyline,m.away_moneyline)); print('odds = real closing odds for the side:',int((np.abs(exp_odds-m.odds)>1e-9).sum()),'mismatch')
print('BY EDGE (card bets)')
sp=b[b.market=='SPREAD']; ml=b[b.market=='MONEYLINE']
for lo,hi in [(1.5,2),(2,2.5),(2.5,3),(3,99)]: s(sp[(sp.edge>=lo)&(sp.edge<hi)],f'spread edge {lo}-{hi}')
for lo,hi in [(0,3),(3,5),(5,8),(8,99)]: s(ml[(ml.edge>=lo)&(ml.edge<hi)],f'ML edge {lo}-{hi}%')
print('BY CHANCE (rank variable)')
for lo,hi in [(0,.55),(.55,.6),(.6,.65),(.65,1)]: s(b[(b.chance>=lo)&(b.chance<hi)],f'chance {lo}-{hi}')
s(b[b.filler],'filler'); s(b[(b.market=='MONEYLINE')&(b.odds<0)],'ML favorites'); s(b[(b.market=='MONEYLINE')&(b.odds>0)],'ML dogs')
for y in replay.HOLD: s(b[b.season==y],str(y))
# all qualifying (no card cap)
st=replace(STAKING,card_max=None)
try:
    mdl=NFLModel(staking=st); from nflmodel.qb_rule import history_blocks; mdl.no_bet_teams=history_blocks()
    q=replay.card(hold,model=mdl); s(q,'ALL QUALIFYING (no top-7)'); s(q[q.market=='SPREAD'],' spreads'); s(q[q.market=='MONEYLINE'],' ML')
    sp=q[q.market=='SPREAD']; ml=q[q.market=='MONEYLINE']
    for lo,hi in [(1.5,2),(2,2.5),(2.5,3),(3,99)]: s(sp[(sp.edge>=lo)&(sp.edge<hi)],f' q spread edge {lo}-{hi}')
    for lo,hi in [(3,5),(5,8),(8,99)]: s(ml[(ml.edge>=lo)&(ml.edge<hi)],f' q ML edge {lo}-{hi}%')
except Exception as e: print('qualifying variant failed',repr(e))
# without QB rule, and without half-point rule
p=replay.card(hold,model=NFLModel()); s(p,'card, no QB rule')
m2=NFLModel(thresholds=replace(THRESHOLDS,spread_half_points_only=False)); m2.no_bet_teams=history_blocks(); s(replay.card(hold,model=m2),'card, whole numbers allowed')
# tune period for contrast
tune=d[d.season.isin(replay.TUNE)].reset_index(drop=True); tune.attrs=d.attrs; s(replay.card(tune),'2013-20 (in-sample) card')
