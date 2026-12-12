import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
q = lambda s: print(con.execute(s).fetchdf().to_string(index=False))
base = f"from '{r}/play_by_play.parquet' where season=2026 and shooting_play and coordinate_x is not null and type_text not like '%FreeThrow%'"
q(f"select count(*) n, min(coordinate_x_raw) xmin, max(coordinate_x_raw) xmax, min(coordinate_y_raw) ymin, max(coordinate_y_raw) ymax, round(avg(scoring_play::int),3) fg_pct {base}")
q(f"select type_text, count(*) n, round(avg(scoring_play::int),3) fg {base} group by 1 order by 2 desc")
q(f"select coordinate_x_raw x, coordinate_y_raw y, count(*) n {base} group by 1,2 order by 3 desc limit 8")
q(f"select coordinate_x_raw x, coordinate_y_raw y, text {base} and text like '%27-foot%' limit 4")
