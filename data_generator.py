import numpy as np
import pandas as pd

from constants import MONTH_TO_SEASON, SEASONAL_TEMPERATURES


def generate_temperature_data(
    cities: list[str],
    start: pd.Timestamp | str = "2010-01-01",
    num_years: int = 10,
    variance: float = 5.0,
):
    start_ts = pd.Timestamp(start)
    end_ts = start_ts + pd.DateOffset(years=num_years)
    dates = pd.date_range(start_ts, end_ts - pd.Timedelta(days=1), freq="D")
    data = []

    for city in cities:
        for date in dates:
            season = MONTH_TO_SEASON[date.month]
            mean_temp = SEASONAL_TEMPERATURES[city][season]
            temperature = np.random.normal(loc=mean_temp, scale=variance)
            data.append({"city": city, "timestamp": date, "temperature": temperature})

    df = pd.DataFrame(data)
    df["season"] = df["timestamp"].dt.month.map(lambda x: MONTH_TO_SEASON[x])
    return df
