import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
print(con.execute(f"""select distinct group_id, conference_id, parent_group_id, conference_short_name from '{r}/teams.parquet' order by 1 limit 50""").fetchdf().to_string(index=False))
print(con.execute(f"""select home_conference_id, count(*) n, any_value(home_location) ex from '{r}/games.parquet' where season=2026 group by 1 order by 2 desc limit 40""").fetchdf().to_string(index=False))
print(con.execute(f"""select home_location, home_conference_id from '{r}/games.parquet' where season=2026 and home_location in ('Gonzaga','Oregon State','UConn','Iowa','Texas') group by all""").fetchdf().to_string(index=False))
