import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
print(con.execute(f"""with cap as (select venue_id, max(venue_capacity) cap from '{r}/games.parquet' where venue_capacity>0 group by 1)
select home_location, attendance, cap, round(attendance/cap,3) fill from '{r}/games.parquet' g left join cap using(venue_id)
where season=2024 and away_location='Iowa' and not neutral_site and season_type=2 order by fill""").fetchdf().to_string(index=False))
print(con.execute(f"""select season, min(attendance) mn, max(attendance) mx, count(*) n, sum((attendance>=14998)::int) n_full from '{r}/games.parquet'
where home_location='Iowa' and season_type=2 and not neutral_site and season>=2024 and attendance>0 group by 1 order by 1""").fetchdf().to_string(index=False))
