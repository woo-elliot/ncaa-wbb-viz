import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
q = lambda s: print(con.execute(s).fetchdf().to_string(index=False))
g = f"(select * from '{r}/games.parquet' where season_type=2 and (attendance is null or attendance<60000))"
print("-- Coverage: capacity, broadcast")
q(f"""select season, count(*) n, round(avg((venue_capacity>0)::int),2) cap_cov, round(avg((broadcast_name is not null and broadcast_name<>'')::int),2) bc_cov from {g} where season>=2014 group by 1 order by 1""")
print("-- National TV games by season (ESPN/ABC/FOX/CBS/NBC/Peacock/FS1/BTN/SECN/ACCN networks)")
q(f"""select season, count(*) filter (where regexp_matches(broadcast_name, '(^|[ ,/])(ESPN|ESPN2|ABC|FOX|FS1|CBS|CBSSN|NBC|Peacock|BTN|SECN|ACCN|TNT|truTV)([ ,/]|$)')) natl_tv,
  count(*) filter (where broadcast_name like '%ESPN+%') espn_plus from {g} where season>=2014 group by 1 order by 1""")
print("-- Top broadcasters 2026")
q(f"""select broadcast_name, count(*) n from {g} where season=2026 group by 1 order by 2 desc limit 12""")
print("-- Capacity fill: share of games at >=90% capacity, by season")
q(f"""select season, count(*) n, round(median(attendance/venue_capacity),3) med_fill, sum((attendance>=0.9*venue_capacity)::int) sellouts
 from {g} where attendance>0 and venue_capacity>500 and season>=2014 group by 1 order by 1""")
print("-- Attendance by local start hour & weekday (2026)")
q(f"""select dayname(game_date_time AT TIME ZONE 'America/New_York') dow, count(*) n, round(median(attendance)) med_att
 from {g} where season=2026 and attendance>0 group by 1 order by 3 desc""")
print("-- Does national TV broadcast relate to attendance? 2026")
q(f"""select regexp_matches(broadcast_name, '(^|[ ,/])(ESPN|ESPN2|ABC|FOX|FS1|CBS|NBC)([ ,/]|$)') big_tv, count(*) n, round(median(attendance)) med_att from {g} where season=2026 and attendance>0 group by 1""")
print("-- Conference attendance 2026 (home team conference)")
q(f"""select t.conference_short_name conf, count(*) n, round(avg(attendance)) avg_att, sum(attendance)::bigint total
 from {g} g join '{r}/teams.parquet' t on g.home_id=t.team_id where season=2026 and attendance>0 group by 1 order by 3 desc limit 12""")
