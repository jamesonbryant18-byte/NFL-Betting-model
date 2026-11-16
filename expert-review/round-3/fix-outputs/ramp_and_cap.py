import sys, json, io, contextlib; sys.path.insert(0,'src')
import numpy as np
from nflmodel import replay, trends
old=json.load(open(sys.argv[1]))
with contextlib.redirect_stdout(io.StringIO()):
    new=trends._clean(trends.run_all(2026, verbose=False))
print('new joint:', {k:new['joint'][k] for k in ('keys','pruned','beta_disc','beta_all','status','conf_t')})
d0=replay.load()
# old cliff: recompute the cliff subject by hand so the comparison is the model as it ran
gap=(d0.base-d0.spread_line).to_numpy(float)
cliff=np.where(np.abs(gap)>=3,-np.sign(gap)*1.5,0.0)
ramp_only={**new,'joint':{**new['joint'],'keys':['model_far_from_market'],'beta_disc':[-1.5],'beta_all':[-1.5]}}
runs={'cliff (as it ran)':replay.deployed(d=d0,trend=cliff,state=old),
      'ramp only':replay.deployed(d=d0,state=ramp_only),
      'ramp + gate (ships)':replay.deployed(d=d0,state=new)}
base=runs['cliff (as it ran)']
for per,seas in (('2013-20',replay.TUNE),('2021-25',replay.HOLD)):
    print(per)
    for nm,x in runs.items():
        m=x.season.isin(seas).to_numpy(); h=x[m].reset_index(drop=True); h.attrs=x.attrs
        s=replay.scorecard(h); c=replay.card_summary(replay.card(h))
        e=np.abs(x.result-x.proj)[m].to_numpy(); eb=np.abs(base.result-base.proj)[m].to_numpy(); dd=e-eb
        t=dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))) if dd.std()>0 else 0
        r=x.result[m].to_numpy(); dec=r!=0
        su=((x.wp[m].to_numpy()>=.5)==(r>0))[dec]; sb=((base.wp[m].to_numpy()>=.5)==(r>0))[dec]; ds=su.astype(float)-sb
        ts=ds.mean()/(ds.std(ddof=1)/np.sqrt(len(ds))) if ds.std()>0 else 0
        print(f"  {nm:<22} SU {s['su_model']:.2%} (t {ts:+.1f}; fav {s['su_favorite']:.2%})  MAE {s['mae_model']:.3f} (t {t:+.1f})  Brier {s['brier_model']:.4f}  slope {s['calibration_slope']:.3f}  card {c['n']} bets {c['roi']:+.2%} (SE {c['roi_se']:.2%})  vs fav {s['disagree_won']}/{s['disagree']}")
json.dump(new,open(sys.argv[2],'w'))
