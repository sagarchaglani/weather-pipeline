# Pakistan weather pipeline

A Python and PostgreSQL project that turns hourly Open-Meteo data for Karachi, Lahore, and Islamabad into daily weather summaries. It runs manually on a Mac with Docker Desktop. The source includes forecast values, so a full set of hourly values for today can include future hours.

## How it works

1. `fetch_weather.py` requests seven previous days plus the current day in the Asia/Karachi time zone and saves a timestamped JSON file for each city in `data/raw/`.
2. `load_weather.py` reads those files and writes hourly values to `raw_weather`. Its primary key is the city and timestamp. On a repeat load, a matching row is updated. The original downloads remain available in JSON.
3. `transform.sql` creates the `stg_weather` view, filters out rows missing temperature, and rebuilds `daily_weather`. Each row summarizes one city on one date with temperature, humidity, precipitation, and the number of included hours.

## First-time setup on a fresh machine

From the project directory with Python 3 and Docker installed, run the following once. The credentials match the local development settings in the loader.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install requests "psycopg[binary]"
docker run --name weather-db -e POSTGRES_DB=weather -e POSTGRES_PASSWORD=postgres -p 127.0.0.1:5432:5432 -v weather_pgdata:/var/lib/postgresql/data -d postgres:16
```

## Run the existing project

Open Docker Desktop. From the project directory, start the existing container and check that PostgreSQL reports “accepting connections” before running the pipeline.

```bash
docker start weather-db
docker exec weather-db pg_isready -U postgres -d weather
```

```bash
.venv/bin/python fetch_weather.py &&
.venv/bin/python load_weather.py &&
docker exec -i weather-db psql -v ON_ERROR_STOP=1 -U postgres -d weather < transform.sql
```

Look for one new “Saved” message per city. The fetcher logs failed requests and continues, so a successful exit alone cannot confirm all three cities refreshed. The loader reads older JSON files as well as the latest ones.

## Query the result

This example from the first run lists the hottest city first. Change the date to explore a different day.

```bash
docker exec weather-db psql -U postgres -d weather -c "
SELECT city, max_temp_c, hours_recorded
FROM daily_weather
WHERE observed_date = DATE '2026-11-30'
ORDER BY max_temp_c DESC;"
```

## Verified first run

The November 24–December 1, 2026 data covered three cities and eight dates. Each city had 24 hourly temperature values per date, giving 576 hourly records and 24 daily summaries. Reloading the same three files left the count at 576.

To repeat the duplicate check with your own data, compare the counts before and after loading the same files.

```bash
docker exec weather-db psql -U postgres -d weather -c 'SELECT COUNT(*) FROM raw_weather;'
.venv/bin/python load_weather.py &&
docker exec weather-db psql -U postgres -d weather -c 'SELECT COUNT(*) FROM raw_weather;'
```

## Stop for the day

Once the shell prompt returns, the pipeline run has finished. Stop PostgreSQL with the command below. Docker keeps the database in the weather_pgdata volume for the next session.

```bash
docker stop weather-db
```
