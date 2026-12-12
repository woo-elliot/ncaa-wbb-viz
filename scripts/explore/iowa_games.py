import duckdb, sys
r = sys.argv[1]; con = duckdb.connect()
df = con.execute(f"""select season, season_type st, game_date, case when home_location='Iowa' then 'H' when neutral_site then 'N' else 'A' end ha,
 case when home_location='Iowa' then away_location else home_location end opp, attendance att, venue_full_name venue, venue_address_city city, venue_address_state state, venue_capacity cap
 from '{r}/games.parquet' where (home_location='Iowa' or away_location='Iowa') and season between 2020 and 2026 order by game_date""").fetchdf()
import pandas as pd; pd.set_option('display.width',250); pd.set_option('display.max_rows',400)
print(df.groupby(['season','ha']).agg(n=('att','size'), with_att=('att', lambda s:(s>0).sum()), avg=('att','mean')).round(0))
print(df[(df.season>=2023)&(df.ha!='H')].to_string(index=False))
print(df[['city','state']].drop_duplicates().shape)
