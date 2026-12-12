import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
print(con.execute(f"""select season, count(*) shots,
 round(avg((regexp_extract(text,'(\\d+)-foot',1)<>'')::int),3) has_dist,
 round(avg(try_cast(nullif(regexp_extract(text,'(\\d+)-foot',1),'') as int)),1) avg_ft
 from '{r}/play_by_play.parquet' where shooting_play and type_text not like '%FreeThrow%' group by 1 order by 1""").fetchdf().to_string(index=False))
print(con.execute(f"""select text from '{r}/play_by_play.parquet' where season=2012 and shooting_play and type_text not like '%FreeThrow%' using sample 6 rows""").fetchdf().to_string(index=False))
