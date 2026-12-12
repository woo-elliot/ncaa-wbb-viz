"""Explore: when a star leaves, do crowds leave? Usage: stars_check.py RAW_DIR"""
import duckdb, sys
import numpy as np, pandas as pd
raw = sys.argv[1]
con = duckdb.connect()
# season scoring per player-team (regular + post), games actually played
p = con.execute(f"""select season, team_id, athlete_id, any_value(athlete_display_name) name, any_value(team_location) team,
  count(*) gp, sum(points) pts, sum(points)/count(*) ppg
  from '{raw}/game_box.parquet' where not coalesce(did_not_play,false) and coalesce(minutes,0)>0
  group by 1,2,3""").fetchdf()
print('ppg dist (gp>=20):', p[p.gp>=20].ppg.quantile([.9,.99,.995,.999]).round(1).to_dict())
team_pts = p.groupby(['season','team_id']).pts.sum()
p['share'] = p.pts / p.set_index(['season','team_id']).index.map(team_pts)
nxt = set(zip(p.season, p.team_id, p.athlete_id))
anyt = set(zip(p.season, p.athlete_id))
p['stayed'] = [(s+1, t, a) in nxt for s,t,a in zip(p.season,p.team_id,p.athlete_id)]
p['elsewhere'] = [(s+1, a) in anyt for s,a in zip(p.season,p.athlete_id)]

g = con.execute(f"""select season, home_id, away_id, home_location home, away_location away, attendance a
  from '{raw}/games.parquet' where season_type=2 and not neutral_site and attendance>0 and attendance<60000 and season>=2020""").fetchdf()
g = g[g.groupby(['home_id','season']).a.transform('size')>=5].copy()
def om(s):
    v=s.values; return pd.Series([np.median(np.delete(v,i)) for i in range(len(v))], index=s.index)
g['usual']=g.groupby(['home_id','season'],group_keys=False).a.apply(om); g['extra']=g.a-g.usual
home = g.groupby(['home_id','season']).a.median().unstack()
road = g.groupby(['away_id','season']).extra.mean().unstack()

rows=[]
for s in [2022,2023,2024,2025]:
    sport = np.nanmedian(np.log(home[s+1]/home[s]))
    star = p[(p.season==s)&(p.gp>=15)].sort_values('ppg',ascending=False).drop_duplicates('team_id')  # each team's top scorer
    for _,r in star.iterrows():
        t=r.team_id
        if t not in home.index or pd.isna(home.at[t,s]) or pd.isna(home.at[t,s+1]): continue
        rows.append(dict(season=s, team=r.team, name=r['name'], ppg=r.ppg, share=r.share, stayed=r.stayed, elsewhere=r.elsewhere,
          h0=home.at[t,s], h1=home.at[t,s+1], rel=np.log(home.at[t,s+1]/home.at[t,s])-sport,
          r0=road.at[t,s] if t in road.index else np.nan, r1=road.at[t,s+1] if t in road.index else np.nan))
d=pd.DataFrame(rows)
d['pct']=np.expm1(d.rel)
d['tier']=pd.cut(d.ppg,[0,15,18,21,40],labels=['<15','15-18','18-21','21+'])
print(len(d),'team-seasons')
print(d.groupby(['tier','stayed']).agg(n=('pct','size'),med=('pct','median'),mean=('pct','mean'),road0=('r0','median'),road1=('r1','median')).round(3).to_string())
big=d[d.ppg>=21].sort_values('pct')
print(big[['season','team','name','ppg','share','stayed','elsewhere','h0','h1','pct','r0','r1']].round(2).to_string())
d.to_csv('/private/tmp/claude-501/s/144994153191/scratchpad/stars.csv',index=False)
