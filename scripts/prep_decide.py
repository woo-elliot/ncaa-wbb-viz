"""Per-team decision inputs for 2025-26: median crowd, weeknight (Mon-Thu) home games, and the within-team weekday effect."""
import duckdb, sys, json
raw, seats = sys.argv[1], sys.argv[2]
con = duckdb.connect()
con.execute(f"""create table g as select g.*, dayname(game_date_time AT TIME ZONE 'America/New_York') d from '{raw}/games.parquet' g
  where season_type=2 and not neutral_site and attendance>0 and attendance<60000""")
eff = con.execute("""with b as (select *, median(attendance) over (partition by season, home_id) tm from g where season>=2023)
  select case when d='Saturday' then 'sat' when d in ('Monday','Tuesday','Wednesday','Thursday') then 'wk' else 'other' end grp,
  median(attendance/tm) rel, count(*) n from b where tm>0 group by 1""").fetchall()
eff = {k: (float(r), n) for k, r, n in eff}
per = {r[0]: r[1:] for r in con.execute("""select home_id, median(attendance), count(*) filter (where d in ('Monday','Tuesday','Wednesday','Thursday')), count(*)
  from g where season=2026 group by 1""").fetchall()}
D = json.load(open(seats))
for v in D['venues']:
    m, wk, n = per[v['id']]
    v['med'], v['wk'], v['n_all'] = int(m), int(wk), int(n)
D['effect'] = dict(sat=round(eff['sat'][0], 4), wk=round(eff['wk'][0], 4), n_sat=eff['sat'][1], n_wk=eff['wk'][1])
json.dump(D, open(seats, 'w'), separators=(',', ':'))
print(D['effect']); print([v for v in D['venues'] if v['team'] == 'Purdue'][0])
