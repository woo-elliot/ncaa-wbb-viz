import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
q = lambda s: print(con.execute(s).fetchdf().to_string(index=False))
print("-- Transfers: players whose main team changed from one season to the next")
q(f"""with p as (select athlete_id, season, arg_max(team_id, minutes) team, sum(minutes) mins from '{r}/game_box.parquet'
   where season>=2017 and minutes>0 group by 1,2),
 t as (select a.season, a.athlete_id, a.team<>b.team moved from p a join p b on a.athlete_id=b.athlete_id and a.season=b.season+1)
select season, count(*) returning_players, sum(moved::int) transfers, round(avg(moved::int),3) rate from t group by 1 order by 1""")
print("-- Busiest single days of 2026 (for a real-time replay)")
q(f"""select game_date, count(*) games from '{r}/games.parquet' where season=2026 group by 1 order by 2 desc limit 3""")
print("-- Most dramatic 2026 games: lead changes from play-by-play")
q(f"""with s as (select game_id, home_team_name h, away_team_name a, sign(home_score-away_score) sg,
   lag(sign(home_score-away_score)) over (partition by game_id order by game_play_number) psg from '{r}/play_by_play.parquet' where season=2026)
select game_id, any_value(a)||' @ '||any_value(h) m, sum((sg<>0 and psg<>0 and sg<>psg)::int) lead_changes from s group by 1 order by 3 desc limit 5""")
print("-- 2026 shots with coordinates; top scorer")
q(f"""select count(*) shots from '{r}/play_by_play.parquet' where season=2026 and shooting_play and coordinate_x is not null""")
q(f"""select athlete_display_name, team_location, sum(points) pts, count(*) gp from '{r}/game_box.parquet' where season=2026 group by 1,2 order by 3 desc limit 3""")
