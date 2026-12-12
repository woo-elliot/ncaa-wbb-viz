import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
con.execute(f"""create table s as select team_id, coordinate_x_raw x, coordinate_y_raw y, scoring_play::int made,
  (type_text like '%' ) _ , text from '{r}/play_by_play.parquet'
  where season=2026 and shooting_play and coordinate_x is not null and type_text not like '%FreeThrow%'""")
con.execute("""create table z as select team_id, made,
  case when sqrt(power(x-25,2)+power(y,2))<4 then 'rim'
       when text like '%three point%' then 'three'
       when sqrt(power(x-25,2)+power(y,2))<10 then 'short' else 'mid' end zone from s""")
print(con.execute(f"""
with d as (select team_id, count(*) fga, avg((zone='mid')::int) mid_share, avg((zone in ('rim','three'))::int) smart_share from z group by 1 having count(*)>800),
w as (select team_id, avg(team_winner::int) win_pct, avg(team_score-opponent_team_score) margin from '{r}/team_box.parquet' where season=2026 group by 1)
select count(*) teams, round(corr(mid_share, win_pct),3) r_mid_win, round(corr(smart_share, win_pct),3) r_smart_win,
 round(corr(mid_share, margin),3) r_mid_margin, round(min(mid_share),3) min_mid, round(max(mid_share),3) max_mid
from d join w using(team_id)""").fetchdf().to_string(index=False))
