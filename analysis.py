import pandas as pd
import numpy as np
from multiprocessing.dummy import Pool
import time


def get_season(month):
    if month == 12 or month == 1 or month == 2:
        return "winter"
    elif month >= 3 and month <= 5:
        return "spring"
    elif month >= 6 and month <= 8:
        return "summer"
    else:
        return "autumn"


def compute_season_stats(df):
    stats = (
        df.groupby(["city", "season"])["temperature"].agg(["mean", "std"]).reset_index()
    )
    stats.columns = ["city", "season", "season_mean", "season_std"]
    return stats


def analyze_city_data(df, city, window_days=30):
    df_city = df[df["city"] == city].copy()

    df_city["rolling_mean"] = df_city["temperature"].rolling(window=window_days).mean()
    df_city["rolling_std"] = df_city["temperature"].rolling(window=window_days).std()

    df_city["lower_bound"] = df_city["rolling_mean"] - 2 * df_city["rolling_std"]
    df_city["upper_bound"] = df_city["rolling_mean"] + 2 * df_city["rolling_std"]

    df_city["is_anomaly"] = (df_city["temperature"] < df_city["lower_bound"]) | (
        df_city["temperature"] > df_city["upper_bound"]
    )

    return df_city


def get_trend(df_city):
    dates = (df_city["timestamp"] - df_city["timestamp"].min()).dt.days
    temps = df_city["temperature"]

    mask = ~np.isnan(temps)
    if mask.sum() < 2:
        return None, None

    k, b = np.polyfit(dates[mask], temps[mask], 1)
    trend_line = k * dates + b

    return trend_line, k


def process_city_wrapper(args):
    df, city = args
    return analyze_city_data(df, city)


def stress_test_parallel(df):
    """
    Выводы по использованию параллельности:
    1. На небольших объемах данных последовательная обработка часто оказывается быстрее параллельной.
       Это связано с накладными расходами на создание потоков.
    2. Параллельность дает выигрыш на больших данных,
       где время вычислений значительно превышает время на создание потоков.
    3. В данном коде используются dummy.Pool для совместимости с Windows,
       что также влияет на производительность.
       ВЫВОД: по факту мною не было замечено выигрыша от использования параллельности,
       всегда быстрее последовательная обработка. Параллельность хуже, нужен больший объем данных.
    """
    cities = df["city"].unique()

    start = time.time()
    for city in cities:
        analyze_city_data(df, city)
    serial_time = time.time() - start
    args_list = [(df, city) for city in cities]

    start = time.time()
    with Pool() as pool:
        pool.map(process_city_wrapper, args_list)
    parallel_time = time.time() - start

    return serial_time, parallel_time
