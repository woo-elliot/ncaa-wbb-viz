"""Build data for '27 Million Empty Seats' (Viz 1): 2025-26 arena fill by venue + scheduling check."""
import duckdb, sys, json
raw, out = sys.argv[1], sys.argv[2]
con = duckdb.connect()
con.execute(f"""create table cap as select venue_id, max(venue_capacity) cap from '{raw}/games.parquet' where venue_capacity>500 group by 1""")
con.execute(f"""create table cn as select distinct group_id cid, conference_short_name cname from '{raw}/teams.parquet'""")
con.execute(f"""create table g as select g.*, c.cap from '{raw}/games.parquet' g join cap c using(venue_id)
  where season_type=2 and not neutral_site and attendance>0 and attendance<60000""")
tot = con.execute("""select count(*) n, sum(cap-least(attendance,cap))::bigint empty, sum(attendance)::bigint fans, sum(cap)::bigint seats,
  median(attendance/cap) med_fill, avg((attendance>=0.9*cap)::int) p90 from g where season=2026""").fetchone()
venues = con.execute(f"""select g.home_id id, any_value(g.home_location) team, any_value(g.venue_full_name) venue, g.cap,
  count(*) n, round(avg(attendance)) avg, round(avg(least(attendance/g.cap,1)),3) fill, sum(g.cap-least(attendance,g.cap))::bigint empty,
  coalesce(any_value(cn.cname),'Other') conf
  from g left join cn on cn.cid=g.home_conference_id
  where season=2026 group by g.home_id, g.venue_id, g.cap having count(*)>=5 order by empty desc""").fetchdf()
# one main venue per team: the one with most games
venues = venues.sort_values('n', ascending=False).drop_duplicates('id').sort_values('empty', ascending=False)
conf = con.execute(f"""select coalesce(cn.cname,'Other') conf, sum(g.cap-least(attendance,g.cap))::bigint empty, round(avg(least(attendance/g.cap,1)),3) fill, count(*) n
  from g left join cn on cn.cid=g.home_conference_id where season=2026 group by 1 order by 2 desc""").fetchdf()
# scheduling: raw weekday medians vs within-team relative (2022-23 to 2025-26)
dow_raw = con.execute("""select dayname(game_date_time AT TIME ZONE 'America/New_York') d, round(median(attendance)) med, count(*) n
  from g where season=2026 group by 1""").fetchall()
dow_rel = con.execute("""with b as (select *, dayname(game_date_time AT TIME ZONE 'America/New_York') d, median(attendance) over (partition by season, home_id) tm
  from g where season>=2023) select d, round(median(attendance/tm),3) rel, count(*) n from b where tm>0 group by 1""").fetchall()
data = dict(total=dict(games=int(tot[0]), empty=int(tot[1]), fans=int(tot[2]), seats=int(tot[3]), medFill=round(float(tot[4]),3), p90=round(float(tot[5]),4)),
  venues=json.loads(venues.to_json(orient='records')), conf=json.loads(conf.to_json(orient='records')),
  dowRaw=[dict(d=d, med=int(m), n=n) for d,m,n in dow_raw], dowRel=[dict(d=d, rel=float(r), n=n) for d,r,n in dow_rel])
json.dump(data, open(out,'w'), separators=(',',':'))
print(data['total']); print(len(venues), 'venues'); print(venues.head(5).to_string()); print(venues.sort_values('fill',ascending=False).head(8)[['team','cap','avg','fill','conf']].to_string())
print(conf.head(12).to_string()); print(sorted(dow_raw)); print(sorted(dow_rel))
