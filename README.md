# 🌫️ India Live AQI Tracker & Insights Dashboard

An end-to-end data analytics project: **collect → store → clean → SQL analysis → dashboard → insights**
using real hourly air-quality data for 6 major Indian cities.

🔗 **Live dashboard:** [india-aqi-tracker.streamlit.app](https://india-aqi-tracker.streamlit.app)

## Problem statement
Air pollution affects daily decisions (when to exercise, commute, open windows). This project answers:
1. Which city has the worst air, and by how much?
2. At what time of day is AQI worst / best?
3. Is there a weekday vs weekend difference?
4. What share of hours are in each AQI category (Good → Hazardous)?

## Tech stack
Python (pandas, requests) · SQLite · SQL (window functions, CTEs) · Streamlit + Plotly · GitHub Actions (daily data refresh workflow)

## Project structure
```
aqi-tracker/
├── data/aqi.db              # SQLite database
├── src/fetch_data.py        # API -> SQLite pipeline
├── src/app.py               # Streamlit dashboard
├── sql/queries.sql          # analysis queries
├── .github/workflows/       # daily auto-fetch
└── requirements.txt
```

## How to run
```bash
pip install -r requirements.txt
python src/fetch_data.py --days 30     # backfill last 30 days
streamlit run src/app.py
```

## Data source & limitations
Data comes from the [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) (CAMS atmospheric model),
**not** ground sensors, so values can differ from CPCB station readings. AQI is the **US AQI** scale.

## Key insights
Data: hourly US AQI for 6 Indian cities, 27 Nov to 27 Dec 2026 (31 days).

- Delhi's average AQI was 214 (Very Unhealthy), about 2.5x Bengaluru's 84 (Moderate).
- Delhi had acceptable air (AQI <= 100) in 0% of hours; Bengaluru in 90%.
- Time of day matters most in Mumbai: AQI averaged 187 around 19:00 vs 144 around 12:00 (a 43-point swing).
- In Delhi, Kolkata, Pune, Chennai and Bengaluru the hourly swing is under 10% of the average, so the city matters far more than the time of day.

## Data cleaning steps
- Dropped rows with missing AQI; checked missing values per city (`sql/queries.sql`, query 1)
- Removed future (forecast) hours from the API response
- Used `INSERT OR REPLACE` with a (city, timestamp) primary key to avoid duplicates

## Future improvements
- Add ground-station data (CPCB/OpenAQ) and compare with model data
- Diwali / festival impact analysis
- Simple AQI forecasting model

## Author
Shubham · [LinkedIn](https://www.linkedin.com/in/shubhamvst/) · [GitHub](https://github.com/shubhampvt)
