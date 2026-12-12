"""Data for 'After the Star': when a team's top scorer leaves, what happens to its crowds?
Usage: prep_stars.py RAW_DIR OUT_JSON
star       = each team's top scorer by points per game (15+ games played), seasons 2021-22 to 2024-25
stayed     = she played at least one game for the same team the next season (so injuries count as leaving)
home crowd = the team's median regular-season home attendance (no neutral sites, 5+ home games)
change     = log change in that median from her season to the next, minus the median log change of all
             teams that year (so sport-wide growth is taken out); shown as a percent
road draw  = average extra fans at road games (attendance minus the host's median of its other home games)"""
import duckdb, sys, json
import numpy as np, pandas as pd
raw, out = sys.argv[1], sys.argv[2]
con = duckdb.connect()
p = con.execute(f"""select season, team_id, athlete_id, any_value(athlete_display_name) name, any_value(team_location) team,
  count(*) gp, sum(points)/count(*) ppg
  from '{raw}/game_box.parquet' where not coalesce(did_not_play,false) and coalesce(minutes,0)>0
  group by 1,2,3""").fetchdf()
played = set(zip(p.season, p.team_id, p.athlete_id))
p['stayed'] = [(s+1, t, a) in played for s, t, a in zip(p.season, p.team_id, p.athlete_id)]

g = con.execute(f"""select season, home_id, away_id, attendance a from '{raw}/games.parquet'
  where season_type=2 and not neutral_site and attendance>0 and attendance<60000 and season>=2022""").fetchdf()
g = g[g.groupby(['home_id', 'season']).a.transform('size') >= 5].copy()
def others_median(s):
    v = s.values; return pd.Series([np.median(np.delete(v, i)) for i in range(len(v))], index=s.index)
g['usual'] = g.groupby(['home_id', 'season'], group_keys=False).a.apply(others_median)
g['extra'] = g.a - g.usual
home = g.groupby(['home_id', 'season']).a.median().unstack()
road = g.groupby(['away_id', 'season']).extra.mean().unstack()

rows = []
for s in [2022, 2023, 2024, 2025]:
    sport = np.nanmedian(np.log(home[s+1] / home[s]))
    top = p[(p.season == s) & (p.gp >= 15)].sort_values(['ppg', 'athlete_id'], ascending=[False, True], kind='stable').drop_duplicates('team_id')
    for _, r in top.iterrows():
        t = r.team_id
        if t not in home.index or pd.isna(home.at[t, s]) or pd.isna(home.at[t, s+1]): continue
        rd = lambda y: round(float(road.at[t, y])) if t in road.index and not pd.isna(road.at[t, y]) else None
        rows.append(dict(season=s, tid=t, team=r.team, name=r['name'], ppg=float(r.ppg), stayed=bool(r.stayed),
          h0=float(home.at[t, s]), h1=float(home.at[t, s+1]),
          rel=float(np.log(home.at[t, s+1] / home.at[t, s]) - sport), r0=rd(s), r1=rd(s+1)))
d = pd.DataFrame(rows).sort_values(['season', 'team', 'name'], kind='stable').reset_index(drop=True)
d['pct'] = np.expm1(d.rel)
rng = np.random.default_rng(7)

def boot_med(x, n=2000):
    return np.percentile([np.median(rng.choice(x, len(x))) for _ in range(n)], [10, 90])

# scissors: medians by scoring band, stayed vs left
bands = [(10, 13), (13, 16), (16, 19), (19, 22), (22, 40)]
sc = []
for lo, hi in bands:
    for st in [True, False]:
        x = d[(d.ppg >= lo) & (d.ppg < hi) & (d.stayed == st)].pct.values
        a, b = boot_med(x)
        sc.append(dict(lo=lo, hi=hi, stayed=st, n=len(x), med=round(float(np.median(x)), 4), lo80=round(float(a), 4), hi80=round(float(b), 4)))
# headline: 21+ scorers
big = d[d.ppg >= 21]
L, S = big[~big.stayed].pct.values, big[big.stayed].pct.values
gap = [np.median(rng.choice(S, len(S))) - np.median(rng.choice(L, len(L))) for _ in range(4000)]
# dose response: rel ~ left*ppg + season, bootstrap by team
dd = d[d.ppg >= 10].copy(); dd['left'] = (~dd.stayed).astype(float)
def fit(x):
    X = np.column_stack([np.ones(len(x)), x.left, x.ppg - 15, x.left * (x.ppg - 15)] + [(x.season == s).astype(float) for s in [2023, 2024, 2025]])
    return np.linalg.lstsq(X, x.rel.values, rcond=None)[0][:4]
teams = np.array(sorted(dd.team.unique())); by = {t: dd[dd.team == t] for t in teams}
B = np.array([fit(pd.concat([by[t] for t in rng.choice(teams, len(teams))])) for _ in range(500)])
b = fit(dd)
road_big = {k: round(float((gr.r1 - gr.r0).median())) for k, gr in big.dropna(subset=['r0', 'r1']).groupby('stayed')}

stars = big.sort_values(['pct', 'name'], kind='stable')
D = dict(
  n_all=int(len(d)), n_big=int(len(big)), n_left=int(len(L)), n_stayed=int(len(S)),
  left_med=round(float(np.median(L)), 4), stayed_med=round(float(np.median(S)), 4),
  left_fell=round(float((L < 0).mean()), 3), stayed_fell=round(float((S < 0).mean()), 3),
  gap=round(float(np.median(S) - np.median(L)), 4), gap_ci=[round(float(v), 4) for v in np.percentile(gap, [2.5, 97.5])],
  per_point=round(float(b[3]), 4), per_point_ci=[round(float(v), 4) for v in np.percentile(B[:, 3], [2.5, 97.5])],
  road=dict(left=road_big[False], stayed=road_big[True]),
  scissors=sc,
  stars=[dict(name=r['name'], team=r.team, season=int(r.season), ppg=round(r.ppg, 1), stayed=r.stayed,
              h0=round(r.h0), h1=round(r.h1), pct=round(float(r.pct), 4), r0=r.r0, r1=r.r1) for _, r in stars.iterrows()])
# ---- arc: crowds in the seasons around a departing star's final season, net of sport-wide growth
# index of the whole sport: chained median of each team's year-over-year log change
idx = {2022: 0.0}
for y in range(2023, 2027): idx[y] = idx[y - 1] + float(np.nanmedian(np.log(home[y] / home[y - 1])))
KS = [-2, -1, 0, 1]
lines = []
for _, r in big[(~big.stayed) & big.season.between(2023, 2025)].iterrows():
    t, L = r.tid, int(r.season)
    base = np.log(home.at[t, L]) - idx[L]
    pts = {}
    for k in KS:
        y = L + k
        if y in idx and y in home.columns and not pd.isna(home.at[t, y]):
            pts[k] = round(float(np.exp(np.log(home.at[t, y]) - idx[y] - base)), 4)
    lines.append(dict(name=r['name'], team=r.team, last=L, pts=pts))
arc = []
for k in KS:
    x = np.array([l['pts'][k] for l in lines if k in l['pts']])
    lo, hi = (np.percentile([np.median(rng.choice(x, len(x))) for _ in range(2000)], [10, 90]) if k else (1.0, 1.0))
    arc.append(dict(k=k, n=int(len(x)), med=round(float(np.median(x)), 4), lo80=round(float(lo), 4), hi80=round(float(hi), 4)))
D['arc'] = dict(lines=lines, med=arc)

# ---- biographies: home crowd and road draw by season for well-known stars
g2 = con.execute(f"""select season, home_id, away_id, attendance a from '{raw}/games.parquet'
  where season_type=2 and not neutral_site and attendance>0 and attendance<60000 and season>=2020 and season<>2021""").fetchdf()
g2 = g2[g2.groupby(['home_id', 'season']).a.transform('size') >= 5].copy()
g2['usual'] = g2.groupby(['home_id', 'season'], group_keys=False).a.apply(others_median)
g2['extra'] = g2.a - g2.usual
home2 = g2.groupby(['home_id', 'season']).a.median().unstack()
road2 = g2.groupby(['away_id', 'season']).extra.mean().unstack()
road2n = g2.groupby(['away_id', 'season']).extra.size().unstack()
PICK = [(['Caitlin Clark'], 'Iowa'), (['JuJu Watkins'], 'USC'), (['Elizabeth Kitley'], 'Virginia Tech'),
        (['Alissa Pili'], 'Utah'), (['Maddy Siegrist', 'Lucy Olsen'], 'Villanova'), (['Angel Reese'], 'LSU'),
        (['Mackenzie Holmes'], 'Indiana'), (['Paige Bueckers'], 'UConn'), (['Audi Crooks'], 'Iowa State')]
bios = []
for names, tm in PICK:
    mine = p[p.name.isin(names) & (p.team == tm)]
    if mine.name.nunique() != len(names): raise SystemExit(f'not found: {names} {tm}')
    t = int(mine.team_id.iloc[0])
    yrs = sorted({int(y) for y in mine.season})
    ser = []
    for y in [2020, 2022, 2023, 2024, 2025, 2026]:
        h = home2.at[t, y] if t in home2.index and y in home2.columns and not pd.isna(home2.at[t, y]) else None
        rd = road2.at[t, y] if t in road2.index and y in road2.columns and not pd.isna(road2.at[t, y]) and road2n.at[t, y] >= 5 else None
        ser.append(dict(y=y, home=None if h is None else round(float(h)), road=None if rd is None else round(float(rd))))
    bios.append(dict(names=names, team=tm, years=yrs, s=ser))
D['bios'] = bios
json.dump(D, open(out, 'w'), separators=(',', ':'))
print('arc', arc, 'n lines', len(lines))
for b_ in bios: print(b_['names'], b_['years'], [(x['y'], x['home'], x['road']) for x in b_['s']])
print({k: v for k, v in D.items() if k not in ('stars', 'scissors')})
for r in sc: print(r)
