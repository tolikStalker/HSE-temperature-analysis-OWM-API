import time
import asyncio
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from weather import get_current_temp, get_current_temp_async
from analysis import (
    compute_season_stats,
    analyze_city_data,
    get_trend,
    get_season,
    stress_test_parallel,
)
from constants import SEASONAL_TEMPERATURES, SEASON_ORDER
from data_generator import generate_temperature_data

st.set_page_config(page_title="Temperature analysis", layout="wide")

st.sidebar.header("Данные")
mode = st.sidebar.radio("Источник данных", ["Загрузить CSV", "Сгенерировать данные"])

df = None

if mode == "Загрузить CSV":
    file = st.sidebar.file_uploader("temperature_data.csv", type=["csv"])
    if file is not None:
        df = pd.read_csv(file)
else:
    years = st.sidebar.slider("Сколько лет сгенерировать", 1, 30, 10)
    if st.sidebar.button("Сгенерировать"):
        st.session_state["df_generated"] = generate_temperature_data(
            cities=list(SEASONAL_TEMPERATURES.keys()),
            num_years=years,
        )
        st.session_state["df_generated"].to_csv("temperature_data.csv", index=False)
        st.sidebar.success("Создан temperature_data.csv в папке проекта")

    df = st.session_state.get("df_generated")

if df is None:
    st.info("Выберите источник данных")
    st.stop()

df["timestamp"] = pd.to_datetime(df["timestamp"])
season_stats_all = compute_season_stats(df)

st.sidebar.header("Параметры анализа")
window_days = st.sidebar.slider("Скользящее окно (дней)", 7, 90, 30, 1)

st.sidebar.header("OpenWeatherMap")
api_key = st.sidebar.text_input("API key", type="password", placeholder="вставьте ключ")
req_type = st.sidebar.radio("Тип запроса", ["Sync", "Async"])

cities = sorted(df["city"].dropna().unique())
city = st.selectbox("Город", cities)

df_city = analyze_city_data(df, city, window_days)
trend_line, slope = get_trend(df_city)

st.subheader("Статистика по данным")
st.dataframe(df_city["temperature"].describe())

st.subheader("Сезонная статистика")
season_stats_city = season_stats_all[season_stats_all["city"] == city].copy()
st.dataframe(season_stats_city)

fig_season = go.Figure()
fig_season.add_trace(
    go.Bar(
        x=season_stats_city["season"],
        y=season_stats_city["season_mean"],
        error_y=dict(type="data", array=season_stats_city["season_std"], visible=True),
        name="season mean",
    )
)
fig_season.update_layout(height=360, xaxis_title="Сезон", yaxis_title="°C")
st.plotly_chart(fig_season, width="stretch")

st.subheader("Временной ряд температур")
fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=df_city["timestamp"],
        y=df_city["temperature"],
        mode="lines",
        name="Температура",
    )
)

fig.add_trace(
    go.Scatter(
        x=df_city["timestamp"],
        y=df_city["rolling_mean"],
        mode="lines",
        name=f"Среднее ({window_days} дней)",
    )
)

anomalies = df_city[df_city["is_anomaly"]]
fig.add_trace(
    go.Scatter(
        x=anomalies["timestamp"],
        y=anomalies["temperature"],
        mode="markers",
        marker=dict(color="red", size=8),
        name="Аномалии",
    )
)

if trend_line is not None:
    fig.add_trace(
        go.Scatter(
            x=df_city["timestamp"],
            y=trend_line,
            mode="lines",
            line=dict(dash="dash", color="green"),
            name="Тренд",
        )
    )
    st.caption(f"Тренд: {slope * 365:.2f} °C в год")

fig.update_layout(height=500, xaxis_title="Дата", yaxis_title="Температура")
st.plotly_chart(fig, width="stretch")


st.divider()
st.subheader("Текущая температура (данные с OpenWeatherMap)")

current_month = datetime.now().month
current_season = get_season(current_month)
st.write(f"Текущий сезон: **{current_season}**")


@st.cache_data(ttl=600)
def get_weather_cached(city, api_key, req_type):
    if req_type == "Sync":
        return get_current_temp(city, api_key)
    else:
        return asyncio.run(get_current_temp_async(city, api_key))


if not api_key:
    st.info("Введите API ключ")
else:
    result = get_weather_cached(city, api_key, req_type)

    if not result["success"]:
        if result.get("code") == "401":
            st.error(
                {
                    "cod": 401,
                    "message": "Invalid API key. Please see https://openweathermap.org/faq#error401 for more info.",
                }
            )
        else:
            st.error(f"Ошибка API: {result['error']}")
    else:
        temp = result["temp"]
        st.metric("Текущая температура", f"{temp} °C")

        season_data = season_stats_city[season_stats_city["season"] == current_season]

        if not season_data.empty:
            mean = season_data["season_mean"].iloc[0]
            std = season_data["season_std"].iloc[0]
            lower = mean - 2 * std
            upper = mean + 2 * std

            st.write(f"Норма для сезона: от {lower:.2f} до {upper:.2f} °C")

            if lower <= temp <= upper:
                st.success("Температура в норме")
            else:
                # Аномалии были выявлены в Сиднее и Москве
                st.warning("Температура аномальна!")
        else:
            st.warning("Нет исторических данных для этого сезона")

st.divider()
if st.button("Сравнить скорость обработки данных"):
    if df is not None:
        serial, parallel = stress_test_parallel(df)
        st.write(f"Время (последовательно): {serial:.4f} сек")
        st.write(f"Время (параллельно): {parallel:.4f} сек")

        if parallel < serial:
            st.info("Параллельно быстрее!")
        else:
            st.info("Параллельно медленнее!")
