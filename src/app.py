"""Streamlit dashboard. Run with:  streamlit run src/app.py"""
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "aqi.db"

st.set_page_config(page_title="India AQI Tracker", page_icon="🌫️", layout="wide")


def category(aqi: float) -> str:
    if pd.isna(aqi):
        return "Unknown"
    for limit, name in [(50, "Good"), (100, "Moderate"), (150, "Unhealthy for Sensitive"),
                        (200, "Unhealthy"), (300, "Very Unhealthy")]:
        if aqi <= limit:
            return name
    return "Hazardous"


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM aqi_readings", conn, parse_dates=["timestamp"])
    conn.close()
    df = df.dropna(subset=["us_aqi"])
    df["hour"] = df["timestamp"].dt.hour
    df["date"] = df["timestamp"].dt.date
    df["day_type"] = df["timestamp"].dt.dayofweek.map(lambda d: "Weekend" if d >= 5 else "Weekday")
    df["category"] = df["us_aqi"].map(category)
    return df


st.title("🌫️ India Live AQI Tracker & Insights")
st.caption("Hourly PM2.5 / PM10 / US AQI for major Indian cities. Source: Open-Meteo Air Quality API (CAMS model).")

if not DB_PATH.exists():
    st.error("Database not found. Run `python src/fetch_data.py --days 30` first.")
    st.stop()

df = load_data()

# ---- Sidebar filters
cities = sorted(df["city"].unique())
sel_cities = st.sidebar.multiselect("Cities", cities, default=cities)
min_d, max_d = df["date"].min(), df["date"].max()
date_range = st.sidebar.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
if isinstance(date_range, tuple) and len(date_range) == 2:
    df = df[(df["date"] >= date_range[0]) & (df["date"] <= date_range[1])]
df = df[df["city"].isin(sel_cities)]

if df.empty:
    st.warning("No data for this selection.")
    st.stop()

# ---- KPIs
city_avg = df.groupby("city")["us_aqi"].mean().sort_values(ascending=False)
hour_avg = df.groupby("hour")["us_aqi"].mean()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Most polluted city", city_avg.index[0], f"AQI {city_avg.iloc[0]:.0f}")
c2.metric("Cleanest city", city_avg.index[-1], f"AQI {city_avg.iloc[-1]:.0f}")
c3.metric("Worst hour (avg)", f"{hour_avg.idxmax():02d}:00", f"AQI {hour_avg.max():.0f}")
c4.metric("Best hour (avg)", f"{hour_avg.idxmin():02d}:00", f"AQI {hour_avg.min():.0f}")

# ---- Charts
left, right = st.columns(2)
with left:
    fig = px.bar(city_avg.reset_index(), x="city", y="us_aqi", color="us_aqi",
                 color_continuous_scale="RdYlGn_r", title="Average AQI by city",
                 labels={"us_aqi": "Avg AQI"})
    st.plotly_chart(fig, width="stretch")
with right:
    hourly = df.groupby(["hour", "city"], as_index=False)["us_aqi"].mean()
    fig = px.line(hourly, x="hour", y="us_aqi", color="city", title="Average AQI by hour of day",
                  labels={"us_aqi": "Avg AQI", "hour": "Hour (IST)"})
    st.plotly_chart(fig, width="stretch")

heat = df.pivot_table(index="city", columns="hour", values="us_aqi", aggfunc="mean")
st.plotly_chart(px.imshow(heat, aspect="auto", color_continuous_scale="RdYlGn_r",
                          title="Heatmap: city vs hour of day (avg AQI)"), width="stretch")

left, right = st.columns(2)
with left:
    wk = df.groupby(["city", "day_type"], as_index=False)["us_aqi"].mean()
    st.plotly_chart(px.bar(wk, x="city", y="us_aqi", color="day_type", barmode="group",
                           title="Weekday vs weekend AQI"), width="stretch")
with right:
    daily = df.groupby(["date", "city"], as_index=False)["us_aqi"].mean()
    st.plotly_chart(px.line(daily, x="date", y="us_aqi", color="city", title="Daily average AQI trend"),
                    width="stretch")

order = ["Good", "Moderate", "Unhealthy for Sensitive", "Unhealthy", "Very Unhealthy", "Hazardous"]
share = (df.groupby(["city", "category"]).size() / df.groupby("city").size() * 100).reset_index(name="pct")
st.plotly_chart(px.bar(share, x="city", y="pct", color="category", category_orders={"category": order},
                       title="% of hours in each AQI category", labels={"pct": "% of hours"}),
                width="stretch")

# ---- Per-city insights
st.subheader("🔎 Key insights")

city_hour = df.groupby(["city", "hour"], as_index=False)["us_aqi"].mean()
rows = []
for city, g in city_hour.groupby("city"):
    worst = g.loc[g["us_aqi"].idxmax()]
    best = g.loc[g["us_aqi"].idxmin()]
    city_df = df[df["city"] == city]
    rows.append({
        "City": city,
        "Avg AQI": round(city_df["us_aqi"].mean()),
        "Category": category(city_df["us_aqi"].mean()),
        "Worst hour": f"{int(worst['hour']):02d}:00",
        "Worst-hour AQI": round(worst["us_aqi"]),
        "Best hour": f"{int(best['hour']):02d}:00",
        "Best-hour AQI": round(best["us_aqi"]),
        "Hourly swing": round(worst["us_aqi"] - best["us_aqi"]),
        "% hours AQI <= 100": round((city_df["us_aqi"] <= 100).mean() * 100),
    })
summary = pd.DataFrame(rows).sort_values("Avg AQI", ascending=False).reset_index(drop=True)
st.dataframe(summary, hide_index=True)

top, bottom = summary.iloc[0], summary.iloc[-1]
lines = []
if len(summary) > 1:
    ratio = top["Avg AQI"] / bottom["Avg AQI"]
    lines.append(
        f"**{top['City']}** has the worst air (avg AQI {top['Avg AQI']}, {top['Category']}), "
        f"about **{ratio:.1f}x** {bottom['City']} (avg AQI {bottom['Avg AQI']}, {bottom['Category']})."
    )
    swing = summary.loc[summary["Hourly swing"].idxmax()]
    lines.append(
        f"Time of day matters most in **{swing['City']}**: AQI averages {swing['Worst-hour AQI']} around "
        f"{swing['Worst hour']} but only {swing['Best-hour AQI']} around {swing['Best hour']} "
        f"(a swing of {swing['Hourly swing']} points)."
    )
    flat = summary[summary["Hourly swing"] < 0.10 * summary["Avg AQI"]]["City"].tolist()
    if flat:
        lines.append(
            f"In **{', '.join(flat)}** the hourly swing is under 10% of the average, "
            "so the city matters far more than the time of day."
        )
    most_ok, least_ok = summary.loc[summary["% hours AQI <= 100"].idxmax()], summary.loc[summary["% hours AQI <= 100"].idxmin()]
    lines.append(
        f"**{most_ok['City']}** had acceptable air (AQI <= 100) in {most_ok['% hours AQI <= 100']}% of hours; "
        f"**{least_ok['City']}** in only {least_ok['% hours AQI <= 100']}%."
    )
else:
    r = summary.iloc[0]
    lines.append(
        f"**{r['City']}**: avg AQI {r['Avg AQI']} ({r['Category']}). Worst around {r['Worst hour']} "
        f"(AQI {r['Worst-hour AQI']}), best around {r['Best hour']} (AQI {r['Best-hour AQI']}). "
        f"Acceptable air (AQI <= 100) in {r['% hours AQI <= 100']}% of hours."
    )
st.markdown("\n".join(f"- {l}" for l in lines))
st.caption("Hours are IST. AQI is the US AQI scale from model data (CAMS), not ground sensors.")
