import duckdb, sys, numpy as np, pandas as pd
raw = sys.argv[1]; con = duckdb.connect()
g = con.execute(f"""select season, game_date_time t, home_id, home_location home, away_id, away_location away,
  attendance a, conference_competition conf, home_winner, broadcast_name bc, broadcast_market bm,
  month(game_date_time AT TIME ZONE 'America/New_York') m
  from '{raw}/games.parquet' where season_type=2 and not neutral_site and attendance>0 and attendance<60000 and season>=2014""").fetchdf()
g['med'] = g.groupby(['home_id','season']).a.transform('median'); g['n'] = g.groupby(['home_id','season']).a.transform('size')
g = g[g.n >= 5]; g['lift'] = g.a / g.med
pd.set_option('display.width', 200)
print("== 1. Best road draws, 2025-26 (avg crowd vs host's median, 6+ road games)")
s = g[g.season == 2026].groupby('away').agg(games=('lift','size'), lift=('lift','mean'), extra=('a', 'sum'))
s['extra'] = (g[g.season==2026].assign(x=lambda d: d.a - d.med).groupby('away').x.mean())
print(s[s.games >= 6].sort_values('lift', ascending=False).head(12).round(2).to_string())
print("\n== Iowa and others over time (road lift)")
for t in ['Iowa','South Carolina','UConn','LSU','USC','Texas','Notre Dame','TCU']:
    r = g[g.away == t].groupby('season').lift.mean().round(2)
    print(t, dict(r.loc[2019:]))
print("\n== 2. Sport-wide: total and median attendance per season (D-I home games)")
y = g.groupby('season').agg(games=('a','size'), total=('a','sum'), median=('a','median'), mean=('a','mean')).round(0)
print(y.loc[2017:].to_string())
# same-team index: each team's median vs its own 2019 median
b = g.groupby(['home_id','season']).a.median().unstack()
idx = (b.div(b[2019], axis=0)).median().round(3)
print("median team crowd vs its own 2018-19:", dict(idx.loc[2017:]))
print("\n== 3. Does winning fill seats? change in team median vs change in home win%")
w = g.groupby(['home_id','season']).agg(med=('a','median'), win=('home_winner','mean')).reset_index().sort_values(['home_id','season'])
w['dmed'] = np.log(w.med) - np.log(w.groupby('home_id').med.shift()); w['dwin'] = w.win - w.groupby('home_id').win.shift()
w2 = w.dropna(); w2 = w2[(w2.season != 2021) & (w2.season != 2022)]
print("corr", round(w2[['dmed','dwin']].corr().iloc[0,1],3), " slope (%% crowd per +10pts home win%%):", round(np.polyfit(w2.dwin, w2.dmed, 1)[0]*0.1*100, 2), "n", len(w2))
print("\n== 4. Month effect, within team-season (2023-26)")
r = g[g.season >= 2023]; print(r.groupby('m').agg(games=('lift','size'), lift=('lift','median')).round(3).to_string())
print("\n== 5. TV: broadcast networks (2025-26), within team")
r = g[g.season == 2026].copy(); r['net'] = r.bc.fillna('none').str.split('/').str[0].str.strip()
top = r.net.value_counts().head(15).index
print(r[r.net.isin(top)].groupby('net').agg(games=('lift','size'), lift=('lift','median')).sort_values('lift', ascending=False).round(3).to_string())
print(r.bm.value_counts().head())
print(r.groupby(r.bm.fillna('none')).lift.agg(['size','median']).round(3))
