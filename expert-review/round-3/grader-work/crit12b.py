import sys; sys.path.insert(0,'src'); sys.path.insert(0,sys.argv[1]+'/work')
import numpy as np, pandas as pd
from nflmodel.market import devig
from stats import ols,logit
S=sys.argv[1]
d=pd.read_parquet(S+'/work/holdout.parquet')
res=d.result.values.astype(float); line=d.spread_line.values.astype(float); wp=d.wp.values; proj=d.proj.values
mk=np.array([devig(float(h),float(a))[0] for h,a in zip(d.home_moneyline,d.away_moneyline)])
dec=res!=0; ph=wp>=0.5; y=(res>0).astype(float)
lg=np.log(wp/(1-wp))
b,se=logit(y[dec],lg[dec]); print('calib home wp const,slope',b.round(4),se.round(4))
b,se=logit(y[dec],lg[dec],const=False); print('no-const slope',b.round(4),se.round(4))
pp=np.where(ph,wp,1-wp); won=np.where(ph,res>0,res<0).astype(float)
b,se=logit(won[dec],np.log(pp/(1-pp))[dec]); print('picked side const,slope',b.round(4),se.round(4))
lm=np.log(mk/(1-mk)); b,se=logit(y[dec],lm[dec]); print('market calib',b.round(4),se.round(4))
t=pd.DataFrame(dict(p=pp[dec],w=won[dec])); t['b']=pd.cut(t.p,[.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,1.01],right=False)
g=t.groupby('b',observed=True).agg(n=('w','size'),said=('p','mean'),won=('w','mean')); g['off']=100*(g.won-g.said); g['se']=100*np.sqrt(g.said*(1-g.said)/g.n); print(g.round(3))
for nm,X in [('line+proj',np.column_stack([line,proj])),('line+(proj-line)',np.column_stack([line,proj-line])),('line+(base-line)',np.column_stack([line,d.base.values-line])),('line+(base+trend-line)',np.column_stack([line,d.base.values+d.trend.values-line])),('line+fac',np.column_stack([line,d.fac.values]))]:
    b,se,t_=ols(res,X); b2,se2,t2=ols(res,X,True); print(nm,'coef',b.round(4),'se',se.round(4),'t',t_.round(2),'robust t',t2.round(2))
for s in sorted(d.season.unique()):
    k=(d.season==s).values; b,se,t_=ols(res[k],np.column_stack([line[k],(proj-line)[k]])); print(' ',s,b[2].round(3),t_[2].round(2))
edge=np.abs(proj-line)
print('corr',np.corrcoef(proj,line)[0,1],'mean|edge|',edge.mean(),'>=1.5',(edge>=1.5).mean(),'>=3',(edge>=3).mean(), 'max',edge.max())
# best blend weight of margin
for w in [0,.1,.2,.3,.4,.5,1]:
    print(' blend margin w',w, np.abs(res-(w*proj+(1-w)*line)).mean().round(4))
# ATS by edge bucket at -110 flat & actual spread odds
side_home=proj>line
cover=np.where(side_home,res>line,res<line); push=res==line
ho=d.home_spread_odds.values; ao=d.away_spread_odds.values
odds=np.where(side_home,ho,ao).astype(float)
pay=np.where(odds>0,odds/100,100/np.abs(odds))
u=np.where(push,0,np.where(cover,pay,-1))
print('ATS by |edge| bucket (hold-out, all games, real closing juice)')
for lo,hi in [(0,0.5),(0.5,1),(1,1.5),(1.5,2),(2,3),(3,4),(4,99)]:
    k=(edge>=lo)&(edge<hi); kk=k&~push
    print(f'  {lo}-{hi}: n={k.sum()} ATS {cover[kk].mean():.3f} ROI {u[k].mean():+.3f} se {u[k].std(ddof=1)/np.sqrt(k.sum()):.3f}')
# ML by edge bucket
eh=wp-mk; ea=(1-wp)-(1-mk)
sideh=eh>0; e=np.where(sideh,eh,ea); o=np.where(sideh,d.home_moneyline,d.away_moneyline).astype(float)
pay=np.where(o>0,o/100,100/np.abs(o)); win=np.where(sideh,res>0,res<0); u2=np.where(res==0,0,np.where(win,pay,-1))
print('ML by edge bucket (all games, price caps -350/+250 applied)')
cap=(o>=-350)&(o<=250)
for lo,hi in [(0,.015),(.015,.03),(.03,.045),(.045,.06),(.06,.09),(.09,1)]:
    k=(e>=lo)&(e<hi)&cap
    print(f'  {lo}-{hi}: n={k.sum()} win {win[k].mean():.3f} ROI {u2[k].mean():+.3f} se {u2[k].std(ddof=1)/np.sqrt(k.sum()):.3f}')
