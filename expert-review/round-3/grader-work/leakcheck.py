import sys; sys.path.insert(0,'src')
import numpy as np, pandas as pd, json
from dataclasses import replace
from nflmodel.config import CACHE_DIR, RATINGS
from nflmodel.model import NFLModel
from nflmodel.ratings import qb_value
df=pd.read_parquet(CACHE_DIR/'dataset_2010_2025.parquet').sort_values(['season','week']).reset_index(drop=True)
bp=pd.read_parquet(CACHE_DIR/'base_projections_2013_2025.parquet')
best=json.loads((CACHE_DIR/'tuning_results.json').read_text())[0]
params=replace(RATINGS,**{k:v for k,v in best.items() if k in RATINGS.__dataclass_fields__})
print('params',params, 'qb_lambda',best['qb_lambda'])
def proj(d,season,week):
    m=NFLModel(params=params,qb_lambda=best['qb_lambda']); m.fit(d,season,week,market_games=d)
    sl=d[(d.season==season)&(d.week==week)&d.played&d.spread_line.notna()]
    return {g.game_id:(m.team_ratings.get(g.home_team,0)+qb_value(m.qb_ratings,g.home_qb_name))-(m.team_ratings.get(g.away_team,0)+qb_value(m.qb_ratings,g.away_qb_name))+(0 if g.neutral else m.hfa) for g in sl.itertuples()}
mx=0
for s,w in [(2021,1),(2021,9),(2022,5),(2023,14),(2024,18),(2025,3),(2025,20),(2016,7)]:
    p=proj(df,s,w); c=bp[bp.game_id.isin(p)].set_index('game_id').projected_margin
    dmax=max(abs(p[k]-c[k]) for k in p); mx=max(mx,dmax)
    # leak test: truncate future (drop all games after this week) and blank this week's results
    d2=df[(df.season<s)|((df.season==s)&(df.week<=w))].copy()
    cur=(d2.season==s)&(d2.week==w)
    d2.loc[cur,'result']=np.nan; d2.loc[cur,'played']=False if False else d2.loc[cur,'played']
    # scramble own-week results instead
    d3=d2.copy(); d3.loc[cur,'result']=99.0
    for c_ in ('home_score','away_score','home_net_epa'):
        if c_ in d3: d3.loc[cur,c_]=0
    p3=proj(d3,s,w); l=max(abs(p[k]-p3[k]) for k in p)
    print(s,w,'n',len(p),'max|fresh-cache|',round(dmax,6),'max change when future removed & own results scrambled',round(l,9))
print('MAX',mx)
