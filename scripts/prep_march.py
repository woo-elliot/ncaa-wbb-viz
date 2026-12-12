"""Build data for 'The Last March' (Viz 2): Iowa's 2023-24 road crowds vs the same arenas in 2025-26."""
import duckdb, sys, json, csv, re
raw, gaz_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
con = duckdb.connect()
G = f"'{raw}/games.parquet'"
# Host's usual crowd: median home attendance that season, excluding the Iowa game and neutral sites
con.execute(f"""create table g as select * from {G} where attendance>0 and attendance<60000""")
con.execute("""create table base as select season, home_location host, median(attendance) med, count(*) n
  from g where away_location<>'Iowa' and not neutral_site and season_type=2 group by 1,2""")
def road(season):
    return con.execute(f"""select g.game_date::varchar date, g.home_location opp, g.venue_full_name venue, g.venue_address_city city,
      g.venue_address_state st, g.attendance att, b.med host_med, b.n host_n, g.home_score, g.away_score
      from g left join base b on b.season=g.season and b.host=g.home_location
      where g.season={season} and g.away_location='Iowa' and not g.neutral_site and g.season_type=2 order by g.game_date""").fetchdf()
r24, r26 = road(2024), road(2026)
# coordinates from Census gazetteer
gaz = {}
with open(gaz_path, encoding='latin-1') as f:
    rd = csv.reader(f, delimiter='\t'); next(rd)
    for row in rd:
        nm = re.sub(r' (city|town|village|CDP|borough|municipality)$', '', row[3].strip())
        gaz.setdefault((nm, row[0]), (float(row[10]), float(row[11].strip())))
manual = {("Piscataway","NJ"): (40.5512, -74.4600)}  # township, not a Census place: Rutgers campus approx.
def ll(city, st):
    k = (city, st)
    if k in manual: return manual[k]
    if k in gaz: return gaz[k]
    raise SystemExit(f"no coords for {k}")
stops = []
for _, a in r24.iterrows():
    b = r26[r26.opp == a.opp]
    lat, lon = ll(a.city, a.st)
    s = dict(opp=a.opp, venue=a.venue, city=a.city, st=a.st, lat=lat, lon=lon,
             d24=a.date, a24=int(a.att), m24=float(a.host_med), n24=int(a.host_n))
    if len(b):
        b = b.iloc[0]; s.update(d26=b.date, a26=int(b.att), m26=float(b.host_med), n26=int(b.host_n))
    stops.append(s)
home = ll("Iowa City", "IA")
# Iowa home average per season + Big Ten (excluding Iowa as host or visitor) median for context
ih = con.execute("""select season, round(avg(attendance)) avg, count(*) n from g where home_location='Iowa' and season_type=2 and not neutral_site
   group by 1 order by 1""").fetchall()
lift = con.execute("""with x as (select g.season, g.attendance/b.med r, g.attendance-b.med extra from g join base b on b.season=g.season and b.host=g.home_location
   where g.away_location='Iowa' and not g.neutral_site and g.season_type=2) select season, round(median(r),2), round(sum(extra)), count(*) from x group by 1 order by 1""").fetchall()
cap = con.execute(f"""select max(venue_capacity) from {G} where home_location='Iowa' and venue_full_name like 'Carver%' and venue_capacity>0""").fetchone()[0]
data = dict(home=dict(name="Iowa City", lat=home[0], lon=home[1], cap=int(cap)), stops=stops,
            homeAvg=[dict(season=s, avg=int(a), n=n) for s, a, n in ih],
            lift=[dict(season=s, median=m, extra=int(e), n=n) for s, m, e, n in lift])
json.dump(data, open(out, 'w'), indent=1)
for s in stops: print(s['opp'], s['a24'], s.get('a26'), round(s['a24']/s['m24'],2), s.get('a26') and round(s['a26']/s['m26'],2))
print(ih); print(lift); print('cap', cap)
