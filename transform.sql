-- Clean layer: tidy column names, drop rows with no temperature
CREATE OR REPLACE VIEW stg_weather AS
SELECT
    city,
    observed_at,
    observed_at::date AS observed_date,
    temperature_c,
    humidity_pct,
    precipitation_mm
FROM raw_weather
WHERE temperature_c IS NOT NULL;

-- Summary layer: one row per city per day
DROP TABLE IF EXISTS daily_weather;
CREATE TABLE daily_weather AS
SELECT
    city,
    observed_date,
    ROUND(AVG(temperature_c)::numeric, 1) AS avg_temp_c,
    MIN(temperature_c) AS min_temp_c,
    MAX(temperature_c) AS max_temp_c,
    ROUND(AVG(humidity_pct)::numeric, 1) AS avg_humidity_pct,
    ROUND(SUM(precipitation_mm)::numeric, 1) AS total_precip_mm,
    COUNT(*) AS hours_recorded
FROM stg_weather
GROUP BY city, observed_date;
