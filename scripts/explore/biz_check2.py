import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
q = lambda s: print(con.execute(s).fetchdf().to_string(index=False))
g = f"(select * from '{r}/games.parquet' where season_type=2 and attendance>0 and attendance<60000 and not neutral_site)"
print("-- Same home team: attendance vs that team's own season median, by weekday (2023-2026)")
q(f"""with b as (select *, dayname(game_date_time AT TIME ZONE 'America/New_York') dow, median(attendance) over (partition by season, home_id) tm from {g} where season>=2023)
select dow, count(*) n, round(median(attendance/tm),2) rel_to_team_median from b where tm>0 group by 1 order by 3 desc""")
print("-- Arena fill 2024-26 using each venue's last known capacity")
q(f"""with cap as (select venue_id, max(venue_capacity) cap from '{r}/games.parquet' where venue_capacity>500 group by 1)
select season, count(*) n, round(median(attendance/cap),3) med_fill, round(avg((attendance>=0.9*cap)::int),3) pct_90plus, sum(cap-attendance)::bigint empty_seats
from {g} join cap using(venue_id) where season>=2022 group by 1 order by 1""")
print("-- Fullest and emptiest big arenas 2026 (venues w/ 10+ games, cap>=8000)")
q(f"""with cap as (select venue_id, max(venue_capacity) cap from '{r}/games.parquet' where venue_capacity>500 group by 1)
select any_value(home_location) team, any_value(venue_full_name) venue, cap, count(*) n, round(avg(attendance/cap),2) fill
from {g} join cap using(venue_id) where season=2026 and cap>=8000 group by venue_id, cap having count(*)>=10 order by fill desc limit 8""")
