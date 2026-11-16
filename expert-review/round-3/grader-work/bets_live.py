import sys, json; sys.path.insert(0,'src')
import numpy as np, pandas as pd
from scipy.optimize import brentq
from nflmodel.market import devig
from nflmodel import data
from nflmodel.trends import margin_model_for_history
S=sys.argv[1]; WEEKS=range(1,10)
g=data.load_games(); hist=g[(g.season.between(2013,2025))&g.result.notna()&g.spread_line.notna()]
g=g[g.season==2026]
mm=margin_model_for_history()
pay=lambda o:o/100 if o>0 else 100/abs(o)
be=lambda o:-o/(-o+100) if o<0 else 100/(o+100)
# independent spread pricing: empirical ATS residual (result - closing line) 2013-25, symmetric
resid=(hist.result-hist.spread_line).values; resid=np.concatenate([resid,-resid])
def indep_cover(close_home_line, home_fair, taken_home_line, bet_home):
    # shift residual so P(home covers close)=home_fair (excl push); then price taken line
    def gap(s):
        r=resid+s; ph=(r>0).mean(); pa=(r<0).mean(); return ph/(ph+pa)-home_fair
    s=brentq(gap,-6,6)
    m=close_home_line+resid+s   # simulated home margins
    ph=(m>taken_home_line).mean(); pa=(m<taken_home_line).mean(); pp=1-ph-pa
    return (ph,pp,pa) if bet_home else (pa,pp,ph)
def repo_cover(close_home_line, home_fair, taken_home_line, bet_home):
    f=lambda m:(lambda ph,pp,pa: ph/(ph+pa)-home_fair)(*mm.cover_prob(m,close_home_line))
    m=brentq(f,-40,40); ph,pp,pa=mm.cover_prob(m,taken_home_line)
    return (ph,pp,pa) if bet_home else (pa,pp,ph)
def bets_from(fn,w,cl):
    out=[]
    try: ln=pd.read_csv(fn)
    except FileNotFoundError: return pd.DataFrame()
    for l in ln.itertuples():
        side=str(l.bet_side) if pd.notna(l.bet_side) else ''
        if not side: continue
        gg=g[(g.week==w)&(g.home_team==l.home_team)&(g.away_team==l.away_team)].iloc[0]
        mk=str(l.bet_market).upper(); team=side.split()[0]; bh=team==l.home_team; odds=float(l.bet_odds)
        c=cl.loc[l.game_id]
        res=float(gg.result)*(1 if bh else -1)
        fair_pub=devig(float(l.home_ml),float(l.away_ml))[0] if pd.notna(l.home_ml) and pd.notna(l.away_ml) else np.nan
        cfair=devig(float(c.close_home_ml),float(c.close_away_ml))[0]
        if mk=='SPREAD':
            tick=float(side.split()[1]); hl=-tick if bh else tick   # home line in "home favored by" convention
            assert abs(hl-float(l.spread_line))<1e-9,(side,l.spread_line)
            beat=res+tick; 
            ph,pp,pa=mm.cover_prob(float(l.projected_margin),float(l.spread_line)); pw=(ph if bh else pa); pl=(pa if bh else ph); p_model=pw/(pw+pl)
            p_mkt=np.nan
            sf=devig(float(c.close_home_spread_odds),float(c.close_away_spread_odds))[0] if pd.notna(c.close_home_spread_odds) and pd.notna(c.close_away_spread_odds) else 0.5
            a=repo_cover(float(c.close_spread),sf,hl,bh); b=indep_cover(float(c.close_spread),sf,hl,bh)
            val=a[0]*pay(odds)-a[2]; val_i=b[0]*pay(odds)-b[2]; p_close=a[0]/(a[0]+a[2])
            close_tick=-float(c.close_spread) if bh else float(c.close_spread)
            clv_pts=tick-close_tick   # + = got better number
            # CLV in probability: fair prob of taken number at close minus de-vigged prob at the closing number (side)
            close_side_fair=sf if bh else 1-sf
            clv=p_close-close_side_fair
            edge=abs(float(l.spread_edge_pts)); fav=tick<0; close_odds=float(c.close_home_spread_odds if bh else c.close_away_spread_odds)
        else:
            tick=np.nan; beat=res
            p_model=float(l.home_win_prob) if bh else 1-float(l.home_win_prob)
            p_mkt=fair_pub if bh else 1-fair_pub
            p_close=cfair if bh else 1-cfair
            val=p_close*pay(odds)-(1-p_close); val_i=val
            clv_pts=np.nan; clv=p_close-(p_mkt)   # de-vig both ends
            edge=float(l.ml_edge_home if bh else l.ml_edge_away); fav=odds<-100 if not (pd.notna(l.home_ml)) else ((l.home_ml<l.away_ml) if bh else (l.away_ml<l.home_ml))
            close_odds=float(c.close_home_ml if bh else c.close_away_ml)
        units=pay(odds) if beat>0 else (0 if beat==0 else -1)
        out.append(dict(week=w,gid=l.game_id,bet=side,market=mk,odds=odds,tick=tick,p_model=p_model,p_mkt_pub=p_mkt,p_close=p_close,be=be(odds),edge=edge,fav=bool(fav),
             conf=getattr(l,"confidence",""), stake=getattr(l,'stake',np.nan), src=getattr(l,"odds_source","(not archived)"), units=units, value=val, value_indep=val_i, clv_pts=clv_pts, clv_prob=clv, close_odds=close_odds, csrc=c.close_source,
             close_tick=(np.nan if mk!='SPREAD' else close_tick), rec=l.recommendation))
    return pd.DataFrame(out)
allb=[];first=[]
for w in WEEKS:
    cl=pd.read_csv(f'picks/2026/week{w:02d}_closing.csv').set_index('game_id')
    allb.append(bets_from(f'picks/2026/week{w:02d}_leans.csv',w,cl)); first.append(bets_from(f'picks/2026/week{w:02d}_first_leans.csv',w,cl))
b=pd.concat(allb,ignore_index=True); f=pd.concat(first,ignore_index=True)
b.to_csv(S+'/work/model_card_live.csv',index=False); f.to_csv(S+'/work/model_card_first.csv',index=False)
pd.set_option('display.width',250)
print(b[['week','bet','market','odds','p_model','p_close','be','edge','units','value','value_indep','clv_pts','clv_prob','close_odds','close_tick','conf','stake','src','csrc']].round(3).to_string())
def tt(x):
    x=np.asarray(x,float); x=x[~np.isnan(x)]; se=x.std(ddof=1)/np.sqrt(len(x)); return f'n={len(x)} mean {x.mean():+.4f} sd {x.std(ddof=1):.4f} se {se:.4f} t {x.mean()/se:+.2f}'
def summ(x,nm):
    dec=x[x.units!=0]; w=(x.units>0).sum(); l=(x.units<0).sum(); p=(x.units==0).sum()
    pm=dec.p_model.values; pc=dec.p_close.values
    print(f'{nm}: {len(x)} bets {w}-{l}-{p} units {x.units.sum():+.2f} ROI {x.units.mean():+.3f} (se {x.units.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else float("nan"):.3f}) BE {dec.be.mean():.3f} win {(dec.units>0).mean():.3f} | exp wins model {pm.sum():.1f}±{np.sqrt((pm*(1-pm)).sum()):.1f} close {pc.sum():.1f}±{np.sqrt((pc*(1-pc)).sum()):.1f} | value {x.value.mean():+.4f} (se {x.value.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else float("nan"):.4f})')
summ(b,'ALL Wk1-9'); summ(b[b.week<=7],'Wk1-7'); summ(b[b.week>=8],'Wk8-9 (post-fix model)')
for nm,k in [('spreads',b.market=='SPREAD'),('moneylines',b.market=='MONEYLINE'),('favorites',b.fav),('underdogs',~b.fav),('filler',b.conf=='Filler')]:
    if k.sum(): summ(b[k],nm)
for nm,k in [('ML<=-200',(b.market=='MONEYLINE')&(b.odds<=-200)),('ML -199..-101',(b.market=='MONEYLINE')&(b.odds>-200)&(b.odds<-100)),('ML +100..+150',(b.market=='MONEYLINE')&(b.odds>=100)&(b.odds<=150)),('ML +151+',(b.market=='MONEYLINE')&(b.odds>150))]:
    if k.sum(): summ(b[k],nm)
for nm,k in [('sp edge 1.5-2.5',(b.market=='SPREAD')&(b.edge<2.5)),('sp edge 2.5-3.5',(b.market=='SPREAD')&(b.edge>=2.5)&(b.edge<3.5)),('sp edge 3.5+',(b.market=='SPREAD')&(b.edge>=3.5)),('ML edge 3-5%',(b.market=='MONEYLINE')&(b.edge<.05)),('ML edge 5-8%',(b.market=='MONEYLINE')&(b.edge>=.05)&(b.edge<.08)),('ML edge 8%+',(b.market=='MONEYLINE')&(b.edge>=.08))]:
    if k.sum(): summ(b[k],nm)
print('VALUE at price taken (final card), repo key-number model:',tt(b.value)); print('  independent residual pricing:',tt(b.value_indep))
print('  spreads',tt(b[b.market=="SPREAD"].value),'| ML',tt(b[b.market=="MONEYLINE"].value))
i=b.value.abs().idxmax(); print('  largest |value| bet:',b.loc[i,['week','bet','odds','close_odds','close_tick','value']].to_dict()); print('  without it:',tt(b.drop(i).value))
i2=b.value.idxmax(); print('  largest + bet:',b.loc[i2,['week','bet','odds','close_odds','value']].to_dict(),' without:',tt(b.drop(i2).value))
i3=b.value.idxmin(); print('  largest - bet:',b.loc[i3,['week','bet','odds','close_odds','value']].to_dict(),' without:',tt(b.drop(i3).value))
print('  FanDuel closes only:',tt(b[b.csrc.str.contains("fanduel")].value), ' non-FD closes on card:',(~b.csrc.str.contains("fanduel")).sum())
print('  by week:'); print(b.groupby('week').agg(n=('value','size'),value=('value','mean'),units=('units','sum'),clv_prob=('clv_prob','mean')).round(4))
print('CLV prob (spread: fair prob of ticket at close minus fair prob of closing side; ML de-vig both ends):',tt(b.clv_prob))
print('CLV spread pts:',tt(b.clv_pts.dropna()),' beat/same/worse',(b.clv_pts>0).sum(),(b.clv_pts==0).sum(),(b.clv_pts<0).sum())
print('CLV ML prob:',tt(b[b.market=="MONEYLINE"].clv_prob))
print('--- FIRST-PUBLISHED (wk5-9) ---', len(f))
if len(f):
    summ(f,'first leans wk5-9'); print(' value',tt(f.value)); print(' clv prob',tt(f.clv_prob)); print(' same weeks final card value',tt(b[b.week>=5].value))
    m=f.merge(b,on=['week','gid'],how='outer',suffixes=('_first','_final'),indicator=True); print(m._merge.value_counts().to_dict()); print(m[['week','bet_first','odds_first','bet_final','odds_final','value_first','value_final']].round(3).to_string())
# compare to repo ledger
led=pd.read_csv('data/model_bet_ledger_2026.csv'); led=led[led.week<=9]
print('ledger rows wk1-9',len(led),'mine',len(b),'ledger value mean',led.value_at_close.mean().round(4),'units',led.units.sum().round(2), 'W-L-P',(led.out=='W').sum(),(led.out=='L').sum(),(led.out=='P').sum())
mmg=b.merge(led,left_on=['week','bet'],right_on=['week','bet'],how='outer',indicator=True); print(mmg._merge.value_counts().to_dict(),'max |value diff|',(mmg.value-mmg.value_at_close).abs().max(), 'max |units diff|',(mmg.units_x-mmg.units_y).abs().max(),'max p_model diff',(mmg.p_model_x-mmg.p_model_y).abs().max())
