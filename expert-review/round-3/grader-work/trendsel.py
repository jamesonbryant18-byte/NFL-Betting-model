import sys; sys.path.insert(0,'src')
import numpy as np, pandas as pd
from nflmodel import replay
from nflmodel.trends import MARGIN_CANDIDATES, _ridge_capped
d0=replay.load(); f=d0.assign(projected_margin=d0.base)
fns={k:fn for k,_,fn in MARGIN_CANDIDATES}
keys=['model_far_from_market','late_season_favorite']
X=np.column_stack([np.nan_to_num(np.asarray(fns[k](f),float)) for k in keys])
r=(d0.result-d0.base).to_numpy(); disc=d0.season.between(2013,2020).to_numpy(); hold=d0.season.between(2021,2025).to_numpy()
b=_ridge_capped(X[disc],r[disc]); print('beta_disc (2 keys)',b)
full=replay.deployed()
state={'joint':{'status':'confirmed','keys':keys,'beta_disc':list(map(float,b)),'beta_all':list(map(float,b))},'calibration':{}}
alt=replay.deployed(state=state)
for nm,x in (('as deployed (2021+ pruned)',full),('2013-20 selection only (no 2021+ prune)',alt)):
    h=x[x.season.isin(replay.HOLD)].reset_index(drop=True); h.attrs=x.attrs; s=replay.scorecard(h); c=replay.card_summary(replay.card(h))
    print(f"{nm}: SU {s['su_model']:.4f} (fav {s['su_favorite']:.4f}) MAE {s['mae_model']:.4f} Brier {s['brier_model']:.4f} card n {c['n']} ROI {c['roi']:+.4f}")
e1=np.abs(full.result-full.proj)[hold]; e2=np.abs(alt.result-alt.proj)[hold]; x=(e2-e1); print('MAE diff (unpruned - deployed)',x.mean(),'t',x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
