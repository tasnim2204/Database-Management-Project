import streamlit as st
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

st.set_page_config(
    page_title= "Latest Vehicle Location", 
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

st.markdown("# Latest Vehicle Location")

# BASE = "https://database-management-project.onrender.com"
BASE = "http://127.0.0.1:8000"
DEFAULT_MAP_CENTER =[18.19, -67.14]
DEFAULT_MAP_ZOOM = 12


if "latest_bbox" not in st.session_state:
    st.session_state.latest_bbox = None

if "latest_map_center" not in st.session_state:
    st.session_state.latest_map_center = DEFAULT_MAP_CENTER.copy()

if "latest_map_zoom" not in st.session_state:
    st.session_state.latest_map_zoom = DEFAULT_MAP_ZOOM

if "latest_drawn_feature" not in st.session_state:
    st.session_state.latest_drawn_feature = None

if "latest_selected_id" not in st.session_state:
    st.session_state.latest_selected_id = None

reset_col = st.columns([1,5])[0]
with reset_col:
    if st.button("Reset map", type="primary"):
        st.session_state.latest_bbox = None
        st.session_state.latest_map_center = DEFAULT_MAP_CENTER.copy()
        st.session_state.latest_map_zoom = DEFAULT_MAP_ZOOM
        st.session_state.latest_drawn_feature = None
        st.session_state.latest_selected_id = None
        st.rerun()

def get_latest_pings(bbox=None):
    params = {}
    if bbox:
        if isinstance(bbox, str):
            clean_bbox = bbox.replace("[", "").replace("]", "").replace(" ", "")
            params["bbox"] = clean_bbox #type: ignore
        else:
            params["bbox"] = ",".join(map(str, bbox)) #type: ignore

    try:
        response = requests.get(f"{BASE}/api/v1/location-pings-with-geom", params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching parking areas: {e}")
        return {"items": [], "count": 0}

def get_vehicle(vehicle_id):
    try:
        response = requests.get(f"{BASE}/api/v1/vehicles/{vehicle_id}")
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


st.subheader("Latest Location Pings")

with st.expander("Bbox filter (enter min_lon, min_lat, max_lon, max_lat)"):
    with st.form("bbox_form"):
        bbox_input = st.text_input("Bbox", value= st.session_state.latest_bbox or "",  help="Format: min_lon,min_lat,max_lon,max_lat")
        apply_col, clear_col = st.columns(2)

        with apply_col:
            bbox_apply = st.form_submit_button("Apply Bbox")
        with clear_col:
            bbox_clear = st.form_submit_button("Clear Bbox")

        if bbox_apply:
            clean_val = bbox_input.replace(" ", "").replace("[","").replace("]", "") #type: ignore
            st.session_state.latest_bbox = clean_val or None #type: ignore
        if bbox_clear:
            st.session_state.latest_bbox = None

cols = st.columns([2, 1])
map_col = cols[0]
table_col = cols[1]

with map_col:
    chosen_bbox = st.session_state.latest_bbox

    if chosen_bbox:
        st.caption(f"Active bbox: {chosen_bbox}")

    if st.session_state.latest_selected_id is not None:
        st.caption(f"Selected ping: {st.session_state.latest_selected_id}")

    data = get_latest_pings(bbox=chosen_bbox)
    data_items = data.get("items", [])

    if chosen_bbox:
        try:
            min_lon, min_lat, max_lon, max_lat = map(float, chosen_bbox.split(","))
            filtered_items = []

            for item in data_items:
                geom = item.get("geom")
                if geom and geom.get("type") == "Point":
                    coords = geom.get("coordinates")

                    if coords and len(coords) == 2:
                        lon, lat = coords
                        if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
                            filtered_items.append(item)
            data_items = filtered_items
        except ValueError:
            pass

    if st.session_state.latest_selected_id is not None:
        items = [
            item for item in data_items
            if item.get("ping_id") == st.session_state.latest_selected_id
        ]
    else:
        items = data_items

    m = folium.Map(location=st.session_state.latest_map_center, zoom_start= st.session_state.latest_map_zoom)
    draw = Draw(export=False,
                draw_options={
                    "polyline": False,
                    "circle": False,
                    "marker": False,
                    "circlemarker": False })
    draw.add_to(m)

    if st.session_state.latest_drawn_feature:
        folium.GeoJson(st.session_state.latest_drawn_feature,
                       style_function=lambda x: {
                           "color": "#df0e8b", 
                           "weight": 3,
                           "fill": False }).add_to(m)
    for it in data_items:
        geom = it.get("geom")
        if geom:
            gj = folium.GeoJson(geom,
                                style_function=lambda x: {
                                    "color": "#1a82e4",
                                    "fillColor": "#4ec9e5",
                                    "fillOpacity": 0.6,
                                    "weight": 3,}).add_to(m)

    for it in items:
        geom = it.get("geom")
        if not geom or geom.get("type") != "Point":
            continue
        lon,lat = geom.get("coordinates", [None, None])
        if lon is None or lat is None:
            continue

        kw = {"prefix": "fa", "color": "#52c22a", "icon": "car"}
        icon = folium.Icon(**kw) #type: ignore
        folium.Marker(location=[lat,lon],
                      icon=icon).add_to(m)

    st_map = st_folium(m, width=700, height=500, key="latest_vehicle_map", returned_objects=["last_active_drawing", "last_clicked_object"])

    clicked = st_map.get("last_clicked_object")
    if clicked and isinstance(clicked, dict) and "lat" in clicked and "lon" in clicked:
        clicked_lon = clicked["lon"]
        clicked_lat = clicked["lat"]

        clicked_id = None
        closest_distance = None
        best_coords = []
        for item in data_items:
            geom = item.get("geom")
            if not geom and geom.get("type") != "Point":
                continue
            lon,lat = geom.get("coordinates", [None, None])
            if lon is None or lat is None:
                continue

            distance = ((lat - clicked_lat) ** 2 + (lon - clicked_lon) ** 2) ** 0.5
            if closest_distance is None or distance < closest_distance:
                closest_distance = distance
                clicked_id = item.get("ping_id")
                best_coords = (lat, lon)
        if closest_distance is not None and closest_distance <= 1e-3 and clicked_id is not None and clicked_id != st.session_state.latest_selected_id:
            st.session_state.latest_selected_id = clicked_id
            if closest_distance:
                st.session_state.latest_map_center = [best_coords[0], best_coords[1]]
            st.rerun()

    drawn = st_map.get("last_active_drawing")
    if drawn and isinstance(drawn, dict) and drawn.get("geometry"):
        st.session_state.latest_selected_id = None
        st.session_state.latest_drawn_feature = {
            "type" : "Feature",
            "geometry": drawn["geometry"],
            "properties": drawn.get("properties", {})
        }

        coords = drawn["geometry"].get("coordinates")
        if coords:
            if isinstance(coords[0][0], list):
                pts = coords[0]
            else:
                pts = coords

            lons = [p[0] for p in pts]
            lats = [p[1] for p  in pts]
            drawn_bbox = f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"

            st.session_state.latest_map_center = [
                (min(lats) + max(lats)) / 2,
                (min(lons) + max(lons)) / 2
            ]
            if drawn_bbox != st.session_state.latest_bbox:
                st.session_state.latest_bbox = drawn_bbox
                st.rerun()

with table_col:
    st.subheader("Selected Ping Details")
    selected = None

    if st.session_state.latest_selected_id is not None:
        for item in items:
            if item.get("ping_id") == st.session_state.latest_selected_id:
                selected = item
                break
    if selected:
        vehicle_info = get_vehicle(selected.get("vehicle_id"))
        if vehicle_info:
            st.write("Vehicle info")
            for key, val in vehicle_info.items():
                st.write(f"{key}: {val}")
        else:
            st.write(f"Vehicle ID: {selected.get('vehicle_id')}")
        st.write("Ping info")
        st.write(f"Timestamp: {selected.get('ts')}")
        st.write(f"Speed (kph): {selected.get('speed_kph')}")
        st.write(f"Heading (deg): {selected.get('heading_deg')}")
    else:
        st.write("Click a ping to view details.")
    
    st.subheader("Displayed Pings")

    if data_items:
        table = [{
            "ping_id": i.get("ping_id"),
            "vehicle_id": i.get("vehicle_id"),
            "ts": i.get("ts"),
            "speed_kph": i.get("speed_kph"),
            "heading_deg" : i.get("heading_deg"),
            "geom": i.get("geom", {}).get("coordinates") if i.get("geom") else None,
        } for i in data_items]
        st.table(table)
    else:
        st.write("No locations pings to display.")