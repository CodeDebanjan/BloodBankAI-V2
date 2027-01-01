import streamlit as st
from database.db import authenticate

def login_box():
    st.title("BloodBank AI")
    st.caption("Multi-Blood-Bank Demand Forecasting & Shortage Prediction")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", use_container_width=True)
    if submitted:
        user = authenticate(username.strip(), password)
        if user:
            st.session_state["user"] = user
            st.rerun()
        else:
            st.error("Invalid username or password.")

def require_login():
    if "user" not in st.session_state:
        login_box()
        st.stop()
    return st.session_state["user"]
