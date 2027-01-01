import sys
from pathlib import Path
from datetime import date, timedelta
import streamlit as st
import pandas as pd
import plotly.express as px

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.db import (
    init_db, BLOOD_GROUPS, COMPONENTS, get_stock, get_history, get_donations,
    get_expiring_batches, add_donation, add_request, list_banks, get_bank_name,
    get_conn
)
from utils.auth import require_login
from ml.demand_forecasting import forecast_for_bank, train_demand_model
from ml.shortage_prediction import predict_shortage, train_shortage_model

st.set_page_config(page_title="BloodBank AI", page_icon="🩸", layout="wide")
init_db()
user = require_login()
is_super = user["role"] == "super_admin"
bank_id = user["bank_id"]

with st.sidebar:
    st.title("🩸 BloodBank AI")
    st.caption("Multi-bank management")
    if is_super:
        st.success("Super Admin")
        selected_bank = st.selectbox("View blood bank", list_banks()["bank_id"].tolist(),
                                     format_func=lambda x: get_bank_name(x))
        active_bank_id = int(selected_bank)
    else:
        st.info(get_bank_name(bank_id))
        active_bank_id = int(bank_id)
    page = st.radio("Navigation", [
        "Dashboard", "Inventory", "Record Donation", "Blood Requests",
        "Demand Forecasting", "Shortage Prediction", "Blood Bank Network", "Reports"
    ])
    if st.button("Logout", use_container_width=True):
        st.session_state.pop("user", None)
        st.rerun()

def page_title(title, subtitle=None):
    st.title(title)
    if subtitle:
        st.caption(subtitle)

def bank_stock(bank=None):
    return get_stock(bank)

def current_units(bank, group, component="PRBC"):
    df = get_stock(bank)
    match = df[(df.bank_id == bank) & (df.blood_group == group) & (df.component == component)]
    return int(match.available_units.iloc[0]) if not match.empty else 0

if page == "Dashboard":
    page_title("Dashboard", "Overview of inventory and demand activity.")
    stock = bank_stock(None if is_super else bank_id)
    history = get_history(None if is_super else bank_id)
    donations = get_donations(None if is_super else bank_id)
    expiring = get_expiring_batches(None if is_super else bank_id)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Registered banks", len(list_banks()))
    c2.metric("Available units", int(stock.available_units.sum()) if not stock.empty else 0)
    c3.metric("Requests recorded", len(history))
    c4.metric("Batches expiring within 30 days", len(expiring))
    st.subheader("Inventory by blood group")
    if not stock.empty:
        chart = stock.groupby("blood_group", as_index=False)["available_units"].sum()
        st.plotly_chart(px.bar(chart, x="blood_group", y="available_units",
                               title="Recorded usable inventory"), use_container_width=True)
        st.dataframe(stock[["bank_name","blood_group","component","available_units","last_updated"]],
                     use_container_width=True, hide_index=True)
    st.subheader("Recent donations")
    st.dataframe(donations.head(10), use_container_width=True, hide_index=True)
    if not expiring.empty:
        st.warning("Some recorded batches are approaching their expiry date. Review them with authorized staff.")
        st.dataframe(expiring, use_container_width=True, hide_index=True)

elif page == "Inventory":
    page_title("Blood Inventory", "View stock recorded for the selected bank.")
    stock = get_stock(active_bank_id)
    st.dataframe(stock[["blood_group","component","available_units","last_updated"]],
                 use_container_width=True, hide_index=True)
    st.subheader("Stock by blood group")
    st.plotly_chart(px.bar(stock, x="blood_group", y="available_units", color="component"),
                    use_container_width=True)
    st.caption("Demo inventory only. Expiry and clinical release must be verified by authorized blood-bank personnel.")

elif page == "Record Donation":
    page_title("Record Donation", "Add a donation and update the bank's demo inventory.")
    with st.form("donation_form"):
        group = st.selectbox("Blood group", BLOOD_GROUPS)
        component = st.selectbox("Component", COMPONENTS)
        units = st.number_input("Units collected", min_value=1, max_value=100, value=1)
        donation_date = st.date_input("Donation date", value=date.today())
        expiry_date = st.date_input("Illustrative expiry date", value=date.today()+timedelta(days=35))
        ok = st.form_submit_button("Save donation")
    if ok:
        if expiry_date <= donation_date:
            st.error("Expiry date must be after collection date.")
        else:
            add_donation(active_bank_id, group, component, int(units),
                         donation_date.isoformat(), expiry_date.isoformat())
            st.success("Donation recorded and inventory updated.")
            st.rerun()
    st.subheader("Donation history")
    st.dataframe(get_donations(active_bank_id), use_container_width=True, hide_index=True)

elif page == "Blood Requests":
    page_title("Blood Requests", "Record a request and the quantity issued.")
    with st.form("request_form"):
        group = st.selectbox("Blood group", BLOOD_GROUPS)
        component = st.selectbox("Component", COMPONENTS)
        requested = st.number_input("Units requested", min_value=1, max_value=100, value=1)
        issued = st.number_input("Units issued", min_value=0, max_value=100, value=0)
        request_date = st.date_input("Request date", value=date.today())
        ok = st.form_submit_button("Save request")
    if ok:
        try:
            add_request(active_bank_id, group, component, int(requested), int(issued), request_date.isoformat())
            st.success("Request saved.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))
    hist = get_history(active_bank_id)
    st.subheader("Request history")
    st.dataframe(hist, use_container_width=True, hide_index=True)

elif page == "Demand Forecasting":
    page_title("Demand Forecasting", "Estimate future demand from historical records.")
    col1,col2 = st.columns(2)
    group = col1.selectbox("Blood group", BLOOD_GROUPS)
    horizon = col2.selectbox("Forecast horizon", [7,30], format_func=lambda x: f"{x} days")
    if st.button("Train / refresh demand model"):
        with st.spinner("Training model..."):
            try:
                metrics = train_demand_model()
                st.success(f"Model trained. MAE: {metrics['MAE']:.2f} | RMSE: {metrics['RMSE']:.2f}")
            except Exception as e:
                st.error(str(e))
    if st.button("Generate demand forecast", type="primary"):
        try:
            forecast = forecast_for_bank(active_bank_id, group, horizon)
            st.session_state["latest_forecast"] = forecast
            st.session_state["latest_forecast_group"] = group
            st.session_state["latest_forecast_bank"] = active_bank_id
            with get_conn() as conn:
                for _, row in forecast.iterrows():
                    conn.execute(
                        """INSERT INTO forecasts(bank_id,blood_group,component,forecast_date,
                           predicted_demand,model_version) VALUES(?,?,?,?,?,?)""",
                        (active_bank_id, group, "PRBC", row["date"], float(row["predicted_demand"]), "RF-v1")
                    )
        except Exception as e:
            st.error(str(e))
    forecast = st.session_state.get("latest_forecast")
    if forecast is not None and st.session_state.get("latest_forecast_group") == group and st.session_state.get("latest_forecast_bank") == active_bank_id:
        st.metric("Total predicted demand", f"{forecast.predicted_demand.sum():.1f} units")
        st.plotly_chart(px.line(forecast, x="date", y="predicted_demand", markers=True,
                                title=f"{group} predicted daily demand"), use_container_width=True)
        st.dataframe(forecast, use_container_width=True, hide_index=True)
        st.download_button("Download forecast CSV", forecast.to_csv(index=False),
                           file_name=f"{group}_forecast.csv", mime="text/csv")

elif page == "Shortage Prediction":
    page_title("Shortage Risk", "Compare forecast demand with recorded usable stock.")
    group = st.selectbox("Blood group", BLOOD_GROUPS)
    horizon = st.selectbox("Assessment period", [7,30], format_func=lambda x: f"{x} days")
    incoming = st.number_input("Expected incoming units (if confirmed)", min_value=0, max_value=500, value=0)
    if st.button("Assess shortage risk", type="primary"):
        try:
            fc = forecast_for_bank(active_bank_id, group, horizon)
            demand = float(fc.predicted_demand.sum())
            stock = current_units(active_bank_id, group)
            result = predict_shortage(active_bank_id, group, stock, demand, incoming)
            st.metric("Predicted demand", f"{demand:.1f} units")
            st.metric("Recorded usable stock", f"{stock} units")
            st.metric("Estimated gap", f"{result['projected_shortage']} units")
            if result["risk_level"] == "High":
                st.error(f"High shortage risk — classifier probability: {result['risk_probability']:.1%}")
            elif result["risk_level"] == "Medium":
                st.warning(f"Medium shortage risk — classifier probability: {result['risk_probability']:.1%}")
            else:
                st.success(f"Low shortage risk — classifier probability: {result['risk_probability']:.1%}")
            st.caption("Risk estimate is an educational model output, not a validated operational recommendation.")
            with get_conn() as conn:
                conn.execute(
                    """INSERT INTO shortage_alerts(bank_id,blood_group,component,predicted_shortage,
                       risk_level,alert_date,status) VALUES(?,?,?,?,?,?,?)""",
                    (active_bank_id, group, "PRBC", result["projected_shortage"],
                     result["risk_level"], date.today().isoformat(), "Open")
                )
        except Exception as e:
            st.error(str(e))
    if st.button("Train / refresh shortage classifier"):
        try:
            report = train_shortage_model()
            st.success("Classifier trained on simulated historical labels.")
            st.json(report.get("weighted avg", {}))
        except Exception as e:
            st.error(str(e))

elif page == "Blood Bank Network":
    page_title("Blood Bank Network", "View participating demo banks and create coordination requests.")
    banks = list_banks()
    stock = get_stock()
    st.dataframe(banks[["bank_name","location","contact"]], use_container_width=True, hide_index=True)
    st.subheader("Network inventory overview")
    st.dataframe(stock[["bank_name","blood_group","component","available_units"]],
                 use_container_width=True, hide_index=True)
    if not is_super:
        other_banks = banks[banks.bank_id != active_bank_id]
        with st.form("coordination_form"):
            target = st.selectbox("Request review from bank", other_banks.bank_id.tolist(),
                                  format_func=lambda x: get_bank_name(x))
            group = st.selectbox("Blood group", BLOOD_GROUPS)
            units = st.number_input("Units requested for coordination review", min_value=1, max_value=50, value=1)
            submit = st.form_submit_button("Submit coordination request")
        if submit:
            with get_conn() as conn:
                conn.execute(
                    """INSERT INTO coordination_requests(from_bank_id,to_bank_id,blood_group,
                       component,units_requested,request_date,status) VALUES(?,?,?,?,?,?,?)""",
                    (active_bank_id, int(target), group, "PRBC", int(units), date.today().isoformat(), "Pending")
                )
            st.success("Coordination request recorded for review.")
    with get_conn() as conn:
        requests = pd.read_sql_query(
            """SELECT c.*, a.bank_name AS from_bank, b.bank_name AS to_bank
               FROM coordination_requests c JOIN banks a ON a.bank_id=c.from_bank_id
               JOIN banks b ON b.bank_id=c.to_bank_id ORDER BY coordination_id DESC""", conn)
    if not is_super:
        requests = requests[(requests.from_bank_id == active_bank_id) | (requests.to_bank_id == active_bank_id)]
    st.subheader("Coordination request log")
    st.dataframe(requests, use_container_width=True, hide_index=True)

elif page == "Reports":
    page_title("Reports", "Download selected bank records for academic demonstration.")
    stock = get_stock(None if is_super else bank_id)
    history = get_history(None if is_super else bank_id)
    donations = get_donations(None if is_super else bank_id)
    st.subheader("Inventory report")
    st.dataframe(stock, use_container_width=True, hide_index=True)
    st.download_button("Download inventory CSV", stock.to_csv(index=False),
                       "blood_inventory_report.csv", "text/csv")
    st.subheader("Demand history")
    st.dataframe(history, use_container_width=True, hide_index=True)
    st.download_button("Download demand history CSV", history.to_csv(index=False),
                       "blood_demand_history.csv", "text/csv")
    st.subheader("Donation report")
    st.download_button("Download donation history CSV", donations.to_csv(index=False),
                       "blood_donation_report.csv", "text/csv")

st.divider()
st.caption("BloodBank AI is an academic prototype using simulated data. It is not for clinical or operational decision-making.")
