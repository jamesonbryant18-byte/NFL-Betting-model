import sys, json, glob; sys.path.insert(0,'src'); sys.path.insert(0,sys.argv[1]+'/work')
import numpy as np, pandas as pd
from nflmodel.market import devig
from nflmodel import data
from stats import ols, logit
S=sys.argv[1]; WEEKS=range(1,10)
g=data.load_games(); g=g[(g.season==2026)]
rows=[]
for w in WEEKS:
    pk=pd.read_csv(f'picks/2026/week{w:02d}_picks.csv'); cl=pd.read_csv(f'picks/2026/week{w:02d}_closing.csv').set_index('game_id')
    ln=pd.read_csv(f'picks/2026/week{w:02d}_leans.csv').set_index('game_id')
    for p in pk.itertuples():
        home,away=(p.winner,p.loser) if p.at_home else (p.loser,p.winner)
        gg=g[(g.week==w)&(g.home_team==home)&(g.away_team==away)]
        if gg.empty: print('NO GAME',w,p.matchup); continue
        gg=gg.iloc[0]; gid=gg.game_id
        c=cl.loc[gid] if gid in cl.index else None
        l=ln.loc[gid] if gid in ln.index else None
        hwp=p.win_prob if p.at_home else 1-p.win_prob
        proj=p.proj_margin if p.at_home else -p.proj_margin
        rows.append(dict(week=w,gid=gid,home=home,away=away,pick=p.winner,hwp=hwp,proj=proj,pub_line=getattr(p,'spread_line',np.nan),
            mf=p.market_favorite, res=gg.result, nfv_line=gg.spread_line, nfv_hml=gg.home_moneyline,nfv_aml=gg.away_moneyline,
            cs=None if c is None else c.close_spread, chml=None if c is None else c.close_home_ml, caml=None if c is None else c.close_away_ml, csrc=None if c is None else c.close_source,
            l_line=None if l is None else l.spread_line, l_hml=None if l is None else l.home_ml, l_aml=None if l is None else l.away_ml, l_proj=None if l is None else l.projected_margin, l_hwp=None if l is None else l.home_win_prob,
            hq=gg.home_qb_name, aq=gg.away_qb_name))
d=pd.DataFrame(rows); d.to_csv(S+'/work/live_games.csv',index=False)
print('games',len(d),'per week',d.week.value_counts().sort_index().to_dict())
print('close missing',d.cs.isna().sum(),'sources',d.csrc.value_counts().to_dict())
print('picks vs leans mismatch proj', (np.abs(d.proj-d.l_proj)>1e-6).sum(), 'pub_line vs leans line', (np.abs(d.pub_line.astype(float)-d.l_line.astype(float))>1e-6).sum(), 'pub_line NaN',d.pub_line.isna().sum())
res=d.res.values.astype(float); dec=res!=0
pickhome=d.pick==d.home
mr=(pickhome==(res>0))
# favorite at publication: flag
favpub_home=np.where(d.mf,pickhome,~pickhome)
# check vs leans line/moneyline
ll=d.l_line.astype(float).values
chk=np.where(ll!=0, ll>0, d.l_hml.astype(float).values<d.l_aml.astype(float).values)
print('market_favorite flag disagrees with archived line sign:',int((chk!=favpub_home).sum()), d.loc[chk!=favpub_home,['week','gid','pick','mf','l_line','l_hml','l_aml']].to_string())
cs=d.cs.astype(float).values
mkc=np.array([devig(float(h),float(a))[0] if pd.notna(h) and pd.notna(a) else np.nan for h,a in zip(d.chml,d.caml)])
favclose_home=np.where(cs!=0,cs>0,mkc>=0.5)
print('pickem at close',int((cs==0).sum()),'pickem at pub',int((ll==0).sum()),'ties',int((~dec).sum()))
fp=(favpub_home==(res>0)); fc=(favclose_home==(res>0))
def rep(nm,f,fh):
    x=mr[dec].astype(float)-f[dec].astype(float); dis=dec&(pickhome!=fh)
    print(f'{nm}: n={dec.sum()} model {mr[dec].sum()} ({mr[dec].mean():.3f}) fav {f[dec].sum()} ({f[dec].mean():.3f}) diff {x.sum():+.0f} ({100*x.mean():+.2f} pts, SE {100*x.std(ddof=1)/np.sqrt(dec.sum()):.2f}); against fav {dis.sum()} won {mr[dis].sum()}')
    return dis
dp=rep('vs favorite at publication',fp,favpub_home); dc=rep('vs favorite at close',fc,favclose_home)
d['model_right']=mr; d['fav_close_right']=fc
print(d.loc[dp|dc,['week','away','home','pick','hwp','proj','l_line','cs','res','model_right','aq','hq']].round(3).to_string())
for w in WEEKS:
    k=(d.week==w).values&dec; print(' wk',w,'model',mr[k].sum(),'favpub',fp[k].sum(),'favclose',fc[k].sum(),'of',k.sum())
pp=np.where(pickhome,d.hwp,1-d.hwp); 
print('expected wins model',pp[dec].sum().round(1),'sd',np.sqrt((pp[dec]*(1-pp[dec])).sum()).round(2),'market(close)',np.where(pickhome,mkc,1-mkc)[dec].sum().round(1))
# MAE
proj=d.proj.values
em=np.abs(res-proj); ec=np.abs(res-cs); en=np.abs(res-d.nfv_line.values.astype(float)); ep=np.abs(res-ll)
x=em-ec; print(f'MAE live n={len(d)} model {em.mean():.3f} FD close {ec.mean():.3f} nflverse close {en.mean():.3f} pub line {ep.mean():.3f}; diff vs FD close {x.mean():+.3f} t {x.mean()/(x.std(ddof=1)/np.sqrt(len(x))):.2f}')
y=(res>0).astype(float); ok=dec&~np.isnan(mkc); hwp=d.hwp.values
bm=(hwp[ok]-y[ok])**2; bk=(mkc[ok]-y[ok])**2; x=bm-bk
mkn=np.array([devig(float(h),float(a))[0] for h,a in zip(d.nfv_hml,d.nfv_aml)])
print(f'Brier n={ok.sum()} model {bm.mean():.4f} FD close {bk.mean():.4f} diff {x.mean():+.4f} t {x.mean()/(x.std(ddof=1)/np.sqrt(ok.sum())):.2f}; nflverse-close market {((mkn[ok]-y[ok])**2).mean():.4f}')
ll_=lambda p:-(y[ok]*np.log(p[ok])+(1-y[ok])*np.log(1-p[ok])); print('logloss model %.4f market %.4f'%(ll_(hwp).mean(),ll_(mkc).mean()))
b,se=logit(y[dec],np.log(hwp/(1-hwp))[dec]); print('calib slope live',b.round(3),se.round(3))
won=np.where(pickhome,res>0,res<0).astype(float)
t=pd.DataFrame(dict(p=pp[dec],w=won[dec])); t['b']=pd.cut(t.p,[.5,.55,.6,.65,.7,.75,.8,.85,.9,1.01],right=False)
gq=t.groupby('b',observed=True).agg(n=('w','size'),said=('p','mean'),won=('w','mean')); gq['se']=np.sqrt(gq.said*(1-gq.said)/gq.n); print(gq.round(3))
b,se,tt=ols(res,np.column_stack([cs,proj-cs])); print('OLS live res~close+(proj-close)',b.round(3),se.round(3),tt.round(2))
print('mean |proj - close|',np.abs(proj-cs).mean().round(2),'mean |proj - pub line|',np.abs(proj-ll).mean().round(2),'mean |pub-close|',np.abs(ll-cs).mean().round(2))
