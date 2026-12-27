# 🌫️ India Live AQI Tracker & Insights Dashboard

An end-to-end data analytics project: **collect → store → clean → SQL analysis → dashboard → insights**
using real hourly air-quality data for 6 major Indian cities.

🔗 **Live dashboard:** _add your Streamlit link here_

![Dashboard](images/dashboard.png)

## Problem statement
Air pollution affects daily decisions (when to exercise, commute, open windows). This project answers:
1. Which city has the worst air, and by how much?
2. At what time of day is AQI worst / best?
3. Is there a weekday vs weekend difference?
4. What share of hours are in each AQI category (Good → Hazardous)?

## Tech stack
Python (pandas, requests) · SQLite · SQL (window functions, CTEs) · Streamlit + Plotly · GitHub Actions (automatic daily refresh)

## Project structure
```
aqi-tracker/
├── data/aqi.db              # SQLite database
├── src/fetch_data.py        # API -> SQLite pipeline
├── src/app.py               # Streamlit dashboard
├── sql/queries.sql          # analysis queries
├── notebooks/               # (optional) EDA notebook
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
_Fill these after running the analysis, with real numbers. Examples of the format:_
- Delhi's average AQI is **X% higher** than Bengaluru's over the last 30 days.
- AQI peaks around **HH:00** and is lowest around **HH:00**.
- Weekend AQI is **X%** lower/higher than weekdays in <city>.

## Data cleaning steps
- Dropped rows with missing AQI; checked missing values per city (`sql/queries.sql`, query 1)
- Removed future (forecast) hours from the API response
- Used `INSERT OR REPLACE` with a (city, timestamp) primary key to avoid duplicates

## Future improvements
- Add ground-station data (CPCB/OpenAQ) and compare with model data
- Diwali / festival impact analysis
- Simple AQI forecasting model

## Author
Shubham · [LinkedIn](#) · [GitHub](#)
