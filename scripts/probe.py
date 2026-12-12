import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
q = lambda s: con.execute(s).fetchdf().to_string(index=False)
print("-- Attendance by season (games with attendance>0)")
print(q(f"""select season, count(*) filter (where attendance>0) n_att, round(avg(attendance) filter (where attendance>0)) avg_att,
 sum(attendance) filter (where attendance>0)::bigint total_att, max(attendance) mx from '{r}/games.parquet' group by 1 order by 1"""))
print("-- Iowa home attendance by season")
print(q(f"""select season, count(*) n, round(avg(attendance)) avg_att from '{r}/games.parquet' where home_location='Iowa' and attendance>0 group by 1 order by 1"""))
print("-- Top 10 crowds")
print(q(f"""select season, game_date, away_location||' @ '||home_location m, attendance, venue_full_name from '{r}/games.parquet' order by attendance desc nulls last limit 10"""))
print("-- 3PA share per team-game by season")
print(q(f"""select season, count(*) n, round(sum(three_point_field_goals_attempted)/sum(field_goals_attempted),3) three_rate, round(avg(team_score),1) ppg
 from '{r}/team_box.parquet' where season>=2014 group by 1 order by 1"""))
print("-- PBP shot coords coverage, spreads, wallclock")
print(q(f"""select season, count(*) filter (where shooting_play) shots, round(avg((coordinate_x is not null and shooting_play and coordinate_x>-200)::int) filter (where shooting_play),3) coord_cov,
 count(distinct game_id) filter (where game_spread_available) spread_games, round(avg((wallclock is not null)::int),3) wall_cov, count(distinct game_id) games
 from '{r}/play_by_play.parquet' group by 1 order by 1"""))
print("-- sample coords / types")
print(q(f"""select type_text, count(*) n from '{r}/play_by_play.parquet' where season=2026 group by 1 order by 2 desc limit 25"""))
print(q(f"""select coordinate_x, coordinate_y, coordinate_x_raw, coordinate_y_raw, text from '{r}/play_by_play.parquet' where season=2026 and shooting_play limit 6"""))
print("-- season types & tournament notes")
print(q(f"""select season_type, count(*) from '{r}/games.parquet' group by 1"""))
print(q(f"""select notes_headline, count(*) n from '{r}/games.parquet' where season=2026 and season_type=3 group by 1 order by 2 desc limit 10"""))
print("-- rankings snapshot")
print(q(f"""select distinct name, season_year, date, occurrence_display_value from '{r}/rankings.parquet'"""))
