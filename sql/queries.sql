-- All queries are written for SQLite. Table: aqi_readings(city, timestamp, pm10, pm2_5, us_aqi)

-- 1. Data quality check: missing values per city
SELECT city,
       COUNT(*)                                         AS total_rows,
       SUM(CASE WHEN us_aqi IS NULL THEN 1 ELSE 0 END)  AS missing_aqi,
       SUM(CASE WHEN pm2_5  IS NULL THEN 1 ELSE 0 END)  AS missing_pm25
FROM aqi_readings
GROUP BY city;

-- 2. Which city is the most polluted? (average AQI, PM2.5)
SELECT city,
       ROUND(AVG(us_aqi), 1) AS avg_aqi,
       ROUND(AVG(pm2_5), 1)  AS avg_pm25,
       MAX(us_aqi)           AS peak_aqi
FROM aqi_readings
GROUP BY city
ORDER BY avg_aqi DESC;

-- 3. Which hour of the day is the worst? (per city)
SELECT city,
       CAST(strftime('%H', timestamp) AS INTEGER) AS hour_of_day,
       ROUND(AVG(us_aqi), 1)                      AS avg_aqi
FROM aqi_readings
GROUP BY city, hour_of_day
ORDER BY city, avg_aqi DESC;

-- 4. Best 'safe' outdoor hours: hours where average AQI <= 100 (Delhi example)
SELECT CAST(strftime('%H', timestamp) AS INTEGER) AS hour_of_day,
       ROUND(AVG(us_aqi), 1)                      AS avg_aqi
FROM aqi_readings
WHERE city = 'Delhi'
GROUP BY hour_of_day
HAVING avg_aqi <= 100
ORDER BY avg_aqi;

-- 5. Weekday vs weekend
SELECT city,
       CASE WHEN strftime('%w', timestamp) IN ('0','6') THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       ROUND(AVG(us_aqi), 1) AS avg_aqi
FROM aqi_readings
GROUP BY city, day_type
ORDER BY city, day_type;

-- 6. Share of hours in each AQI category, per city
SELECT city,
       CASE
           WHEN us_aqi <= 50  THEN 'Good'
           WHEN us_aqi <= 100 THEN 'Moderate'
           WHEN us_aqi <= 150 THEN 'Unhealthy for Sensitive'
           WHEN us_aqi <= 200 THEN 'Unhealthy'
           WHEN us_aqi <= 300 THEN 'Very Unhealthy'
           ELSE 'Hazardous'
       END AS category,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY city), 1) AS pct_of_hours
FROM aqi_readings
WHERE us_aqi IS NOT NULL
GROUP BY city, category
ORDER BY city, pct_of_hours DESC;

-- 7. Daily average AQI with 7-day moving average (window function)
WITH daily AS (
    SELECT city, DATE(timestamp) AS day, AVG(us_aqi) AS avg_aqi
    FROM aqi_readings
    GROUP BY city, day
)
SELECT city, day,
       ROUND(avg_aqi, 1) AS avg_aqi,
       ROUND(AVG(avg_aqi) OVER (PARTITION BY city ORDER BY day
                                ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS moving_avg_7d
FROM daily
ORDER BY city, day;
