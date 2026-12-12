# Full court, empty seats

Two data stories on NCAA women's basketball attendance, made for Purdue's Boiler Up, Hammer Data Challenge (Love Data Week 2026).

- **The Last March** (`docs/last-march/`): a Minard-style flow map of Iowa's 2023–24 road crowds, Caitlin Clark's final season, against the same nine arenas in 2025–26.
- **Methods** (`docs/methods/`): data, cleaning decisions, robustness checks and limitations.
- **27 Million Empty Seats** (`docs/empty-seats/`): how full every Division I arena was in 2025–26, by conference, plus a Simpson's-paradox check on game-day scheduling.
- **After the Star** (`docs/star-power/`): what happens to a team's home and road crowds the season after its top scorer leaves, using game and player box scores.

Live site: https://woo-elliot.github.io/ncaa-wbb-viz/

## Data
NCAA Women's Basketball Data Files 2026 (ESPN game records via SportsDataverse), provided by the challenge. City coordinates: U.S. Census 2023 Gazetteer. State outlines: us-atlas.

## Reproduce
```
python3 -m venv .venv && .venv/bin/pip install duckdb pandas
.venv/bin/python -I scripts/prep_march.py raw geo/2023_Gaz_place_national.txt docs/last-march/march.json
.venv/bin/python -I scripts/prep_seats.py raw docs/empty-seats/seats.json
.venv/bin/python -I scripts/prep_decide.py raw docs/empty-seats/seats.json
.venv/bin/python -I scripts/saturday_model.py raw docs/empty-seats/seats.json
.venv/bin/python -I scripts/prep_draws.py raw docs/empty-seats/seats.json
.venv/bin/python -I scripts/prep_stars.py raw docs/star-power/stars.json
```

`scripts/explore/` holds the one-off checks I ran while looking for the stories (data profiling, Clark-era crowds, shot locations, conference mapping). They are not needed to rebuild the site.

`raw/` holds the challenge's Parquet files (not committed). The pages are static HTML + D3.js.

By Elliot Woo.
