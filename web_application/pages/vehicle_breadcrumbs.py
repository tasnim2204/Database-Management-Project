import streamlit as st
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

st.set_page_config(
    page_title= "Vehicle Breadcrumb", 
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

st.markdown("# Vehicle Breadcrumb")

BASE = "https://database-management-project.onrender.com"
# BASE = "http://127.0.0.1:8000"
DEFAULT_MAP_CENTER = [18.19, -67.14]
DEFAULT_MAP_ZOOM = 12

if "vehicle_map_center" not in st.session_state:
    st.session_state.vehicle_map_center = DEFAULT_MAP_CENTER.copy()
if "vehicle_map_zoom" not in st.session_state:
    st.session_state.vehicle_map_zoom = DEFAULT_MAP_ZOOM
if "veh_geo" not in st.session_state:
    st.session_state.veh_geo = None
if "vehicle_items" not in st.session_state:
    st.session_state.vehicle_items = []
if "trip_id" not in st.session_state:
    st.session_state.trip_id = None

with st.form("vehicle_form"):
        vehicle_id = st.number_input("Vehicle ID", min_value=1, value=1, step=1)
        from_ts = st.text_input("From: ", value="")
        to_ts = st.text_input("To: ", value="")
        submit = st.form_submit_button("Load breadcrumb")
        if submit:
            params = {}
            if from_ts.strip() == "" or to_ts.strip() == "":
                st.warning("Please provide valid both From and To timestamps.")
                st.stop()
            if from_ts.strip() != "":
                params["from_ts"] = from_ts.strip()
            if to_ts.strip() != "":
                params["to_ts"] = to_ts.strip()

            try:
                resp = requests.get(f"{BASE}/api/v1/vehicles/{vehicle_id}/breadcrumbs", params=params)
                resp.raise_for_status()
                data = resp.json()
                st.session_state.veh_geo = data.get("geom")
                st.session_state.vehicle_items = data.get("items", [])
                st.session_state.trip_id = data.get("trip_id")
 
                if st.session_state.vehicle_items:
                    first_geom = st.session_state.vehicle_items[0].get("geom")
                    if first_geom and first_geom.get("coordinates"):
                        lon, lat = first_geom["coordinates"]
                        st.session_state.vehicle_map_center = [lat, lon]
            except requests.ReadTimeout:
                st.error("Request timed out while fetching breadcrumb.")
            except Exception as e:
                st.error(f"Error fetching breadcrumb: {e}")

cols = st.columns([3, 1])
map_col = cols[0]
info_col = cols[1]

with info_col:
    st.subheader("Breadcrumb Info")
    st.write("Vehicle ID:", vehicle_id)
    st.write("From:", from_ts or "(none)")
    st.write("To:", to_ts or "(none)")
    st.write("Trip ID:", st.session_state.trip_id)

    if st.button("Reset map"):
        st.session_state.vehicle_map_center = DEFAULT_MAP_CENTER.copy()
        st.session_state.vehicle_map_zoom = DEFAULT_MAP_ZOOM
        st.session_state.veh_geo = None
        st.session_state.vehicle_items = []
        st.session_state.trip_id = None

with map_col:
    m = folium.Map(location=st.session_state.vehicle_map_center, zoom_start=st.session_state.vehicle_map_zoom)

    if st.session_state.veh_geo:
        folium.GeoJson(st.session_state.veh_geo,
                       style_function=lambda x: {
                           "color": "#1a82e4", 
                           "weight": 4},).add_to(m)

    if st.session_state.veh_geo and isinstance(st.session_state.veh_geo, dict):
        coords = st.session_state.veh_geo.get("coordinates")
        if coords:
            pts = None
            if isinstance(coords[0][0], list):
                pts = coords[0]
            else:
                pts = coords

            folium.GeoJson(st.session_state.veh_geo,
                           style_function=lambda x: {
                               "color": "#1a82e4", 
                               "weight": 4},).add_to(m)

            if len(pts) >= 1:
                s_lon, s_lat = pts[0][0], pts[0][1]
                folium.CircleMarker(location=[s_lat, s_lon], radius=6, 
                                    color="#df0e8b", 
                                    fill=True, 
                                    fill_color="#df0e8b", 
                                    popup="start").add_to(m)

            if len(pts) >= 2:
                e_lon, e_lat = pts[-1][0], pts[-1][1]
                folium.CircleMarker(location=[e_lat, e_lon], radius=6, 
                                    color="#df0e8b", 
                                    fill=True, 
                                    fill_color="#df0e8b", 
                                    popup="end").add_to(m)

    st_map = st_folium(m, width=900, height=600, key="vehicle_map")