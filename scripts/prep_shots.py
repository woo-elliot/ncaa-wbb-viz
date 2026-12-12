"""Hex-binned shot chart data for 2025-26 (the only season with shot coordinates).
Usage: prep_shots.py RAW_DIR OUT_JSON
Court units are feet: hoop at (25, 0), baseline at y = -5.25, half court at y = 41.75."""
import duckdb, sys, json, math
import numpy as np

raw, out = sys.argv[1], sys.argv[2]
con = duckdb.connect()
df = con.execute(f"""
  select p.team_id, p.coordinate_x_raw x, p.coordinate_y_raw y, p.scoring_play::int made, p.score_value
  from '{raw}/play_by_play.parquet' p
  where p.season = 2026 and p.shooting_play and p.coordinate_x_raw is not null
    and p.type_text not like '%FreeThrow%'
    and p.coordinate_y_raw between -5.25 and 31 and p.coordinate_x_raw between 0 and 50
""").fetchdf()
teams = con.execute(f"select team_id, display_name, short_name, conference_short_name from '{raw}/teams.parquet'").fetchdf()

# d3-hexbin layout (pointy-top hexagons), so the page can draw the same grid
R = 1.25
dx, dy = R * 2 * math.sin(math.pi / 3), R * 1.5
py = df.y.values / dy; pj = np.round(py)
px = df.x.values / dx - (pj.astype(int) & 1) / 2; pi = np.round(px)
py1 = py - pj
far = np.abs(py1) * 3 > 1
px1 = px - pi; pi2 = pi + np.where(px < pi, -1, 1) / 2; pj2 = pj + np.where(py < pj, -1, 1)
px2 = px - pi2; py2 = py - pj2
use2 = far & (px1**2 + py1**2 > px2**2 + py2**2)
fi = np.where(use2, pi2 + (pj2.astype(int) & 1) / 2, pi + (pj.astype(int) & 1) / 2)
fj = np.where(use2, pj2, pj)
df['cx'] = np.round(fi * dx, 3); df['cy'] = np.round(fj * dy, 3)

# zones (NCAA three-point line: 22.146 ft arc, 21.65 ft in the corners)
d = np.hypot(df.x - 25, df.y)
three = df.score_value.eq(3) | (d >= 22.146) | ((np.abs(df.x - 25) >= 21.65) & (df.y <= 8.6))
df['pts'] = df.made * np.where(three, 3, 2)
df['zone'] = np.select([three, d < 4, d < 10], ['three', 'rim', 'short'], 'mid')

cells = df.groupby(['cx', 'cy']).size().reset_index(name='n')
cells = cells[cells.n >= 40].reset_index(drop=True)            # drop the rare stray spots
idx = {(r.cx, r.cy): i for i, r in cells.iterrows()}
df['h'] = [idx.get(k, -1) for k in zip(df.cx, df.cy)]
df = df[df.h >= 0]

def pack(sub):
    g = sub.groupby('h').agg(n=('made', 'size'), m=('made', 'sum'), p=('pts', 'sum'))
    flat = []
    for h, row in g.iterrows(): flat += [int(h), int(row.n), int(row.m), int(row.p)]
    z = sub.groupby('zone').made.agg(['size', 'sum'])
    zones = {k: [int(z.loc[k, 'size']), int(z.loc[k, 'sum'])] if k in z.index else [0, 0] for k in ['rim', 'short', 'mid', 'three']}
    return flat, zones

all_flat, all_z = pack(df)
T = []
counts = df.team_id.value_counts()
for _, t in teams.iterrows():
    n = int(counts.get(t.team_id, 0))
    if n < 800: continue                                         # Division I teams with real coverage
    flat, z = pack(df[df.team_id == t.team_id])
    T.append(dict(id=int(t.team_id), name=t.short_name or t.display_name, conf=t.conference_short_name, n=n, h=flat, z=z))
T.sort(key=lambda t: t['name'])
J = dict(R=R, hex=[[float(r.cx), float(r.cy)] for r in cells.itertuples()], all=dict(n=int(len(df)), h=all_flat, z=all_z), teams=T)
json.dump(J, open(out, 'w'), separators=(',', ':'))
fg = df.made.mean()
print(f"{len(df):,} shots, {len(cells)} hexes, {len(T)} teams, FG {fg:.1%}")
print({k: (v[0], round(v[1] / v[0], 3)) for k, v in all_z.items()})
