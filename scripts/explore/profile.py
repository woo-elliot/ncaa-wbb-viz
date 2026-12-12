import duckdb, sys
raw = sys.argv[1]
con = duckdb.connect()
for t in ["games","team_box","game_box","rankings","teams","play_by_play"]:
    p = f"{raw}/{t}.parquet"
    n = con.execute(f"select count(*) from '{p}'").fetchone()[0]
    cols = con.execute(f"describe select * from '{p}'").fetchall()
    print(f"\n=== {t}: {n:,} rows, {len(cols)} cols")
    print(", ".join(f"{c[0]}:{c[1]}" for c in cols))
    if 'season' in [c[0] for c in cols]:
        print(con.execute(f"select season, count(*) from '{p}' group by 1 order by 1").fetchall())
