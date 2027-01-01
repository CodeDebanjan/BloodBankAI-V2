from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from ml.dataset import build_demand_frame

BASE = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE / "models" / "demand_model.pkl"
FEATURES = ["bank_id","group_code","weekday","month","day_of_year","lag_1","lag_7","rolling_7","rolling_30"]

def encode_groups(df):
    out = df.copy()
    out["group_code"] = out["blood_group"].map({g:i for i,g in enumerate(["A+","A-","B+","B-","AB+","AB-","O+","O-"])})
    return out

def train_demand_model():
    df = encode_groups(build_demand_frame()).dropna(subset=FEATURES+["units_requested"])
    if len(df) < 30:
        raise ValueError("Not enough historical rows to train the demand model.")
    # Chronological holdout: last 20% of dates are reserved for evaluation.
    cutoff = df["request_date"].quantile(0.8)
    train = df[df["request_date"] <= cutoff]
    test = df[df["request_date"] > cutoff]
    model = RandomForestRegressor(n_estimators=180, random_state=42, min_samples_leaf=2)
    model.fit(train[FEATURES], train["units_requested"])
    metrics = {"MAE": float(mean_absolute_error(test["units_requested"], model.predict(test[FEATURES]))),
               "RMSE": float(np.sqrt(mean_squared_error(test["units_requested"], model.predict(test[FEATURES]))))}
    model.fit(df[FEATURES], df["units_requested"])
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    return metrics

def load_model():
    if not MODEL_PATH.exists():
        train_demand_model()
    return joblib.load(MODEL_PATH)

def forecast_for_bank(bank_id, blood_group, days=7):
    model = load_model()
    df = encode_groups(build_demand_frame())
    subset = df[(df.bank_id == bank_id) & (df.blood_group == blood_group)].sort_values("request_date")
    if subset.empty:
        raise ValueError("No historical demand is available for this bank and blood group.")
    recent = subset.tail(30)["units_requested"].astype(float).tolist()
    last_date = pd.to_datetime(subset["request_date"].max())
    rows, predictions = [], []
    for step in range(1, days+1):
        future = last_date + pd.Timedelta(days=step)
        lag1 = recent[-1]
        lag7 = recent[-7] if len(recent) >= 7 else float(np.mean(recent))
        r7 = float(np.mean(recent[-7:]))
        r30 = float(np.mean(recent[-30:]))
        row = {
    "bank_id": bank_id,
    "group_code": {
        "A+": 0, "A-": 1,
        "B+": 2, "B-": 3,
        "AB+": 4, "AB-": 5,
        "O+": 6, "O-": 7
    }[blood_group],
    "weekday": future.weekday(),
    "month": future.month,
    "day_of_year": future.dayofyear,
    "lag_1": lag1,
    "lag_7": lag7,
    "rolling_7": r7,
    "rolling_30": r30
}
        pred = max(0.0, float(model.predict(pd.DataFrame([row])[FEATURES])[0]))
        predictions.append({"date": future.date().isoformat(), "predicted_demand": round(pred, 2)})
        recent.append(pred)
    return pd.DataFrame(predictions)
