import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
print(con.execute(f"""
with g as (select season, home_location h, away_location a, attendance att, neutral_site ns from '{r}/games.parquet'
           where attendance>0 and attendance<60000 and season between 2022 and 2026 and season_type=2),
base as (select season, h, median(att) med from g where a<>'Iowa' and not ns group by 1,2)
select g.season, count(*) n_road_games, round(median(g.att/base.med),2) median_lift, round(max(g.att/base.med),1) max_lift,
       sum(g.att - base.med)::int extra_fans
from g join base using(season,h) where g.a='Iowa' and not g.ns group by 1 order by 1""").fetchdf().to_string(index=False))
