import pandas as pd
import numpy as np
from database.db import get_history

def build_demand_frame():
    df = get_history()
    if df.empty:
        return df
    df["request_date"] = pd.to_datetime(df["request_date"])
    df = df.sort_values(["bank_id","blood_group","request_date"])
    df["weekday"] = df["request_date"].dt.weekday
    df["month"] = df["request_date"].dt.month
    df["day_of_year"] = df["request_date"].dt.dayofyear
    grouped = df.groupby(["bank_id","blood_group"])["units_requested"]
    df["lag_1"] = grouped.shift(1)
    df["lag_7"] = grouped.shift(7)
    df["rolling_7"] = grouped.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    df["rolling_30"] = grouped.transform(lambda s: s.shift(1).rolling(30, min_periods=1).mean())
    df["lag_1"] = df["lag_1"].fillna(df["units_requested"].mean())
    df["lag_7"] = df["lag_7"].fillna(df["units_requested"].mean())
    df["rolling_7"] = df["rolling_7"].fillna(df["units_requested"].mean())
    df["rolling_30"] = df["rolling_30"].fillna(df["units_requested"].mean())
    return df
