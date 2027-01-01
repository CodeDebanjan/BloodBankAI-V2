from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from database.db import get_shortage_examples

BASE = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE / "models" / "shortage_model.pkl"
FEATURES = ["bank_id","group_code","month","weekday","current_stock","forecast_demand","incoming"]

def train_shortage_model():
    df = get_shortage_examples()
    if df.empty:
        raise ValueError("No historical examples are available.")
    df["group_code"] = df["blood_group"].map({g:i for i,g in enumerate(["A+","A-","B+","B-","AB+","AB-","O+","O-"])})
    df["forecast_demand"] = df["rolling_7"].fillna(df["units_requested"])
    df["current_stock"] = df["current_stock"].fillna(0)
    df["incoming"] = df["incoming"].fillna(0)
    # A simple chronological split for demonstration.
    df = df.sort_values("request_date")
    split = int(len(df)*0.8)
    train, test = df.iloc[:split], df.iloc[split:]
    model = RandomForestClassifier(n_estimators=150, random_state=42, class_weight="balanced")
    model.fit(train[FEATURES], train["shortage"])
    report = classification_report(test["shortage"], model.predict(test[FEATURES]),
                                   output_dict=True, zero_division=0)
    model.fit(df[FEATURES], df["shortage"])
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    return report

def load_model():
    if not MODEL_PATH.exists():
        train_shortage_model()
    return joblib.load(MODEL_PATH)

def predict_shortage(bank_id, blood_group, current_stock, forecast_demand, incoming=0, month=None, weekday=None):
    model = load_model()
    from datetime import date
    today = date.today()
    group_code = {"A+":0,"A-":1,"B+":2,"B-":3,"AB+":4,"AB-":5,"O+":6,"O-":7}[blood_group]
    features = pd.DataFrame([{
        "bank_id": bank_id, "group_code": group_code,
        "month": month or today.month, "weekday": weekday if weekday is not None else today.weekday(),
        "current_stock": current_stock, "forecast_demand": forecast_demand, "incoming": incoming
    }])[FEATURES]
    risk_probability = float(model.predict_proba(features)[0][1])
    projected_gap = max(0, int(round(forecast_demand - current_stock - incoming)))
    if projected_gap > 0 or risk_probability >= 0.65:
        level = "High"
    elif risk_probability >= 0.35:
        level = "Medium"
    else:
        level = "Low"
    return {"risk_probability": risk_probability, "projected_shortage": projected_gap, "risk_level": level}
