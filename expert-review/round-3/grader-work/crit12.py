import sys; sys.path.insert(0,'src')
import numpy as np, pandas as pd
from nflmodel.market import devig
S=sys.argv[1]
d=pd.read_parquet(S+'/work/holdout.parquet')
print(d.columns.tolist()); print(len(d), d.season.value_counts().sort_index().to_dict())
res=d.result.values.astype(float); line=d.spread_line.values.astype(float); wp=d.wp.values; proj=d.proj.values
mk=np.array([devig(float(h),float(a))[0] if pd.notna(h) and pd.notna(a) else np.nan for h,a in zip(d.home_moneyline,d.away_moneyline)])
print('missing ML',np.isnan(mk).sum(),'pickem',(line==0).sum(),'ties',(res==0).sum())
dec=(res!=0)
ph=wp>=0.5
# favorite by closing spread; pick'em by ML; 
fav=np.where(line!=0,line>0,mk>=0.5)
mr=(ph==(res>0)); fr=(fav==(res>0))
def rep(mask,label):
    m=mask&dec; x=mr[m].astype(float)-fr[m].astype(float)
    dis=m&(ph!=fav)
    print(f"{label}: n={m.sum()} model {mr[m].mean():.4f} fav {fr[m].mean():.4f} diff {100*x.mean():+.2f} SE {100*x.std(ddof=1)/np.sqrt(m.sum()):.2f} disagree {dis.sum()} won {mr[dis].sum()} ({mr[dis].mean() if dis.sum() else float('nan'):.3f})")
rep(np.ones(len(d),bool),'ALL')
rep(line!=0,'excl pickem')
for s in sorted(d.season.unique()): rep((d.season==s).values,str(s))
# also projected-margin sign pick rule vs wp
pm=proj>0
print('pick by proj sign differs from wp pick in',(pm!=ph).sum())
# alternative rules
m=dec
dis=(ph!=fav)
gap=np.abs(wp-0.5)
print('ALT RULES SU: model %.4f fav %.4f'%(mr[m].mean(),fr[m].mean()))
for thr in [0.52,0.55,0.58,0.60]:
    p=np.maximum(wp,1-wp)
    use=dis&(p>=thr)
    pick=np.where(use,ph,fav); r=(pick==(res>0))
    print(f' disagree only if model p>={thr}: SU {r[m].mean():.4f}  n_dis {(use&m).sum()} won {mr[use&m].sum()}')
for w in [0.25,0.5,0.75]:
    ok=m&~np.isnan(mk)
    b=w*wp+(1-w)*mk; pick=b>=0.5; r=(pick==(res>0))
    print(f' blend {w} model: SU {r[ok].mean():.4f} (fav on same {fr[ok].mean():.4f}) brier {((b[ok]-(res[ok]>0))**2).mean():.4f}')
# disagreement by |edge|
edge=np.abs(proj-line)
for lo,hi in [(0,1.5),(1.5,3),(3,99)]:
    k=dis&m&(edge>=lo)&(edge<hi); print(f' disagree edge {lo}-{hi}: {k.sum()} won {mr[k].sum()}')
# disagreement by |line|
for lo,hi in [(0,1.5),(1.5,3.01),(3.01,99)]:
    k=dis&m&(np.abs(line)>=lo)&(np.abs(line)<hi); print(f' disagree |line| {lo}-{hi}: {k.sum()} won {mr[k].sum()}')
# 2a
em=np.abs(res-proj); el=np.abs(res-line); x=em-el
print(f"MAE model {em.mean():.4f} line {el.mean():.4f} diff {x.mean():+.4f} t {x.mean()/(x.std(ddof=1)/np.sqrt(len(x))):.2f}")
for s in sorted(d.season.unique()):
    k=(d.season==s).values; print(' ',s,round(em[k].mean(),3),round(el[k].mean(),3))
# base only
eb=np.abs(res-d.base.values); print('MAE base',eb.mean(), 'base+trend',np.abs(res-d.base.values-d.trend.values).mean())
# 2b
ok=dec&~np.isnan(mk); y=(res>0).astype(float)
bm=((wp[ok]-y[ok])**2); bk=((mk[ok]-y[ok])**2); x=bm-bk
ll=lambda p:-(y[ok]*np.log(p)+(1-y[ok])*np.log(1-p))
print(f"Brier n={ok.sum()} model {bm.mean():.5f} mkt {bk.mean():.5f} diff {x.mean():+.5f} t {x.mean()/(x.std(ddof=1)/np.sqrt(ok.sum())):.2f}  LL {ll(np.clip(wp[ok],1e-6,1-1e-6)).mean():.4f} {ll(mk[ok]).mean():.4f}")
# incl ties as 0.5? report
# 2c calibration slope
import statsmodels.api as sm
lg=np.log(wp/(1-wp))
r=sm.Logit(y[dec],sm.add_constant(lg[dec])).fit(disp=0); print('calib (home wp) const,slope',r.params,'se',r.bse)
pp=np.where(ph,wp,1-wp); won=np.where(ph,res>0,res<0).astype(float)
r=sm.Logit(won[dec],sm.add_constant(np.log(pp/(1-pp))[dec])).fit(disp=0); print('calib picked side',r.params,r.bse)
r0=sm.Logit(won[dec],np.log(pp/(1-pp))[dec]).fit(disp=0); print('picked side no-const slope',r0.params,r0.bse)
t=pd.DataFrame(dict(p=pp[dec],w=won[dec])); t['b']=pd.cut(t.p,[.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,1.01],right=False)
g=t.groupby('b',observed=True).agg(n=('w','size'),said=('p','mean'),won=('w','mean')); g['off']=100*(g.won-g.said); print(g.round(3))
# market calibration same buckets for reference
# 3b
X=sm.add_constant(np.column_stack([line,proj])); r=sm.OLS(res,X).fit(); print('OLS res~line+proj',r.params.round(4),r.bse.round(4),r.tvalues.round(2))
X=sm.add_constant(np.column_stack([line,proj-line])); r=sm.OLS(res,X).fit(); print('OLS res~line+(proj-line)',r.params.round(4),r.bse.round(4),r.tvalues.round(2))
r=sm.OLS(res,X).fit(cov_type='HC1'); print(' robust t',r.tvalues.round(2))
X=sm.add_constant(np.column_stack([line,d.base.values-line])); r=sm.OLS(res,X).fit(); print('base only',r.params.round(4),r.tvalues.round(2))
for s in sorted(d.season.unique()):
    k=(d.season==s).values; X=sm.add_constant(np.column_stack([line[k],(proj-line)[k]])); r=sm.OLS(res[k],X).fit(); print(' ',s,r.params[2].round(3),r.tvalues[2].round(2))
print('corr proj,line',np.corrcoef(proj,line)[0,1],'mean|edge|',edge.mean(),'share edge>=1.5',(edge>=1.5).mean(),'>=3',(edge>=3).mean())
