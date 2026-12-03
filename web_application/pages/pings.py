import streamlit as st
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import pandas as pd

st.set_page_config(
    page_title= "Parking Areas", 
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if st.session_state.user_id is None:
    st.warning("Please log in or sign up to view this page.")
    st.page_link("pages/2login_page.py", label="Log In")
    st.page_link("pages/1sign_up_page.py", label="Sign Up")
    st.stop()

with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()

st.markdown("# Daily Ping Counter")

BASE = "https://database-management-project.onrender.com"
# BASE = "http://127.0.0.1:8000"

if "ping_counts" not in st.session_state:
    st.session_state.ping_counts = []

with st.form("ping_counts_form"):
    from_date = st.date_input("From date", value=None)
    to_date = st.date_input("To date", value=None)
    submit = st.form_submit_button("Load")

    if submit:
        params = {}
        if from_date is not None:
            params["from_ts"] = f"{from_date.isoformat()}T00:00:00"
        if to_date is not None:
            params["to_ts"] = f"{to_date.isoformat()}T23:59:59"
        try:
            response = requests.get(f"{BASE}/api/v1/location-pings-daily-counts", params= params)
            response.raise_for_status()
            data = response.json()
            st.session_state.ping_counts = data.get("items", [])
            st.rerun()
        except requests.ReadTimeout:
            st.error("Request timed out while fetching ping counts.")
        except Exception as e:
            st.error(f"Error fetching ping counts: {e}")

items = st.session_state.ping_counts

if not items:
    st.info("Choose a date range and click 'Load' button.")
else:
    df = pd.DataFrame(items)
    if "day" in df.columns:
        df["day"] = pd.to_datetime(df["day"]).dt.strftime('%y-%m-%d')

    total = int(df["count"].sum()) if "count" in df.columns else 0
    st.metric("Total pings: ", total)

    chart_df = df[["day", "count"]].copy()
    chart_df = chart_df.set_index("day")
    st.bar_chart(chart_df, height=400, width='stretch')