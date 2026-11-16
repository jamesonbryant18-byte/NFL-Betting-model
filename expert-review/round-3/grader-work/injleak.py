import sys; sys.path.insert(0,'src')
import numpy as np, pandas as pd
from nflmodel.config import CACHE_DIR
from nflmodel.roster import UNAVAILABLE_STATUS, OUT_DESIGNATIONS
pl=pd.read_parquet(CACHE_DIR/'players.parquet')[['pfr_id','gsis_id']].dropna()
m=dict(zip(pl.pfr_id,pl.gsis_id))
tot=0;bad=0;bad_imp=0
for y in (2021,2022,2023,2024,2025):
    r=pd.read_parquet(CACHE_DIR/f'roster_weekly_{y}.parquet'); r=r[r.game_type=='REG'] if 'game_type' in r else r
    sn=pd.read_parquet(CACHE_DIR/f'snap_counts_{y}.parquet'); sn=sn[sn.game_type=='REG'] if 'game_type' in sn else sn
    sn['gsis_id']=sn.pfr_player_id.map(m); sn['snaps']=sn.offense_snaps+sn.defense_snaps
    played=sn[sn.snaps>0][['week','gsis_id','snaps']]
    u=r[r.status.isin(UNAVAILABLE_STATUS)][['week','team','gsis_id','status','position','full_name']].dropna(subset=['gsis_id'])
    j=u.merge(played,on=['week','gsis_id'])
    i=pd.read_parquet(CACHE_DIR/f'injuries_{y}.parquet'); i=i[i.report_status.isin(OUT_DESIGNATIONS)].dropna(subset=['gsis_id'])
    ji=i.merge(played,on=['week','gsis_id'])
    print(y,'RES-type rows',len(u),'who played offense/defense snaps that same week',len(j),'| Out/Doubtful rows',len(i),'who played',len(ji), ji.report_status.value_counts().to_dict())
    if y==2023: print(j.head(8).to_string())
