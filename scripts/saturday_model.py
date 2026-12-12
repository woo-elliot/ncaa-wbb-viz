"""Is the Saturday effect real after controls? Team-season fixed effects on log attendance,
with day-of-week, conference-game and month dummies; cluster bootstrap by team for a 95% CI."""
import duckdb, sys, numpy as np, pandas as pd
raw = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None
df = duckdb.connect().execute(f"""select home_id, season, attendance, conference_competition conf_game,
  dayname(game_date_time AT TIME ZONE 'America/New_York') d, month(game_date_time AT TIME ZONE 'America/New_York') m
  from '{raw}/games.parquet' where season between 2023 and 2026 and season_type=2 and not neutral_site
  and attendance>0 and attendance<60000""").fetchdf()
df['y'] = np.log(df.attendance); df['g'] = df.home_id.astype(str) + '_' + df.season.astype(str)
df['wk'] = df.d.isin(['Monday','Tuesday','Wednesday','Thursday']).astype(float)
X = pd.get_dummies(df[['d','m']].astype(str), drop_first=False).astype(float)
X = X.drop(columns=['d_Saturday', 'm_1'])           # Saturday and January are the baselines
X['conf_game'] = df.conf_game.fillna(False).astype(float)
cols = list(X.columns)
def fit(idx):
    sub = df.loc[idx]; Xs = X.loc[idx]
    Xd = Xs - Xs.groupby(sub.g.values).transform('mean'); yd = sub.y - sub.groupby('g').y.transform('mean')
    b = np.linalg.lstsq(Xd.values, yd.values, rcond=None)[0]
    return dict(zip(cols, b))
b = fit(df.index)
days = [c for c in cols if c.startswith('d_')]
print(f"n games {len(df):,}, team-seasons {df.g.nunique():,}")
print("Effect vs Saturday (same team-season, controls: conference game, month):")
for c in sorted(days, key=lambda c: b[c]): print(f"  {c[2:]:10} {np.expm1(b[c]):+.1%}")
print(f"  conference game {np.expm1(b['conf_game']):+.1%}")
# weeknight (Mon-Thu) average vs Saturday, weighted by game counts
w = df[df.wk == 1].d.value_counts()
wk_eff = lambda bb: sum(bb['d_'+k]*n for k, n in w.items()) / w.sum()
point = -wk_eff(b)
teams = df.home_id.unique(); rng = np.random.default_rng(7); bs = []
by_team = {t: df.index[df.home_id == t] for t in teams}
for _ in range(200):
    pick = rng.choice(teams, len(teams), replace=True)
    idx = np.concatenate([by_team[t] for t in pick])
    sub_df = df.loc[idx].copy(); sub_df.index = range(len(sub_df))
    # re-key groups so repeated teams count separately
    sub_df['g'] = sub_df.g + '_' + np.repeat(np.arange(len(pick)), [len(by_team[t]) for t in pick]).astype(str)
    Xs = X.loc[idx].copy(); Xs.index = sub_df.index
    Xd = Xs - Xs.groupby(sub_df.g.values).transform('mean'); yd = sub_df.y - sub_df.groupby('g').y.transform('mean')
    bb = dict(zip(cols, np.linalg.lstsq(Xd.values, yd.values, rcond=None)[0]))
    bs.append(-wk_eff(bb))
lo, hi = np.percentile(bs, [2.5, 97.5])
print(f"Saturday vs weeknight (Mon-Thu), adjusted: {np.expm1(point):+.1%}  95% CI [{np.expm1(lo):+.1%}, {np.expm1(hi):+.1%}]")
if out:
    import json
    D = json.load(open(out))
    D['effect'].update(adj=round(float(np.expm1(point)), 4), lo=round(float(np.expm1(lo)), 4), hi=round(float(np.expm1(hi)), 4), n_model=int(len(df)))
    json.dump(D, open(out, 'w'), separators=(',', ':'))
    print('wrote', out, D['effect'])
