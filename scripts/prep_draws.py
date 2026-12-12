"""Road draws and sport-wide growth, added to seats.json.
Usage: prep_draws.py RAW_DIR SEATS_JSON
draws: extra fans a visitor brings = game attendance minus the host's median home crowd that season,
       excluding that game (regular season, no neutral sites, hosts with 5+ home games).
growth: each team's median home crowd vs its own 2018-19 median; the median across teams per season."""
import duckdb, sys, json
import numpy as np, pandas as pd

raw, out = sys.argv[1], sys.argv[2]
g = duckdb.connect().execute(f"""select season, home_id, home_location home, away_location away, attendance a
  from '{raw}/games.parquet' where season_type = 2 and not neutral_site and attendance > 0 and attendance < 60000
  and season >= 2017""").fetchdf()
g = g[g.groupby(['home_id', 'season']).a.transform('size') >= 5].copy()

def others_median(s):
    v = s.values
    return pd.Series([np.median(np.delete(v, i)) for i in range(len(v))], index=s.index)
g['usual'] = g.groupby(['home_id', 'season'], group_keys=False).a.apply(others_median)
g['extra'] = g.a - g.usual

cur = g[g.season == 2026].groupby('away').agg(games=('extra', 'size'), extra=('extra', 'mean'))
top = cur[cur.games >= 6].sort_values('extra', ascending=False).head(8)
iowa24 = g[(g.away == 'Iowa') & (g.season == 2024)].extra.mean()
by_season = {t: {int(s): round(float(v)) for s, v in g[g.away == t].groupby('season').extra.mean().loc[2023:].items()}
             for t in ['UConn', 'Iowa']}
ex = g[(g.away == 'UConn') & (g.season == 2026)].sort_values('extra', ascending=False).iloc[0]

med = g.groupby(['home_id', 'season']).a.median().unstack()
base = med[2019]
growth = {int(s): round(float((med[s] / base).median()), 3) for s in [2023, 2024, 2025, 2026]}

D = json.load(open(out))
D['draws'] = dict(
    top=[dict(team=t, games=int(r.games), extra=round(float(r.extra))) for t, r in top.iterrows()],
    iowa24=round(float(iowa24)), by_season=by_season,
    example=dict(host=ex.home, a=int(ex.a), usual=round(float(ex.usual))))
D['growth'] = growth
json.dump(D, open(out, 'w'), separators=(',', ':'))
print(json.dumps(D['draws'], indent=1)); print('growth', growth)
