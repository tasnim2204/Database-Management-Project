import streamlit as st
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

st.set_page_config(
    page_title= "Parking Areas", 
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if st.session_state.user_id is None:
    st.warning("Please log in or sign up to view this page.")
    st.page_link("pages/2login_in_page.py", label="Log In")
    st.page_link("pages/1sign_up_page.py", label="Sign Up")
    st.stop()

with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()

st.markdown("# Parking Areas")

# BASE = "https://database-management-project.onrender.com"
BASE = "http://127.0.0.1:8000"
DEFAULT_PARKING_MAP_CENTER =[18.19, -67.14]
DEFAULT_PARKING_MAP_ZOOM = 12

if "parking_bbox" not in st.session_state:
    st.session_state.parking_bbox = None

if "parking_map_center" not in st.session_state:
    st.session_state.parking_map_center = DEFAULT_PARKING_MAP_CENTER.copy()

if "parking_map_zoom" not in st.session_state:
    st.session_state.parking_map_zoom = DEFAULT_PARKING_MAP_ZOOM

if "parking_drawn_feature" not in st.session_state:
    st.session_state.parking_drawn_feature = None

if "parking_selected_id" not in st.session_state:
    st.session_state.parking_selected_id = None

reset_col = st.columns([1,5])[0]
with reset_col:
    if st.button("Reset map", type="primary"):
        st.session_state.parking_bbox = None
        st.session_state.parking_map_center = DEFAULT_PARKING_MAP_CENTER.copy()
        st.session_state.parking_map_zoom = DEFAULT_PARKING_MAP_ZOOM
        st.session_state.parking_drawn_feature = None
        st.session_state.parking_selected_id = None
        st.rerun()

def point_in_polygon(lon, lat, coords):
    if not coords:
        return False

    if isinstance(coords[0][0], list):
        ring = coords[0]
    else:
        ring = coords

    inside = False
    vertices = len(ring)
    if vertices < 3:
        return False

    j = vertices - 1
    for i  in range(vertices):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]

        intersects = ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / 
            ((yj - yi) if (yj - yi) != 0 else 1e12) + xi)

        if intersects:
            inside = not inside
        j = i
    return inside

def get_parking_areas(limit=500, offset=0, name=None, bbox=None):
    params = {"limit": limit, "offset": offset}

    if name:
        params["name"] = name
    if bbox:
        if isinstance(bbox, str):
            clean_bbox = bbox.replace("[", "").replace("]", "").replace(" ", "")
            params["bbox"] = clean_bbox #type: ignore
        else:
            params["bbox"] = ",".join(map(str, bbox)) #type: ignore

    try:
        response = requests.get(f"{BASE}/api/v1/parking-areas-by-geom", params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching parking areas: {e}")
        return {"items": [], "count": 0}

st.subheader("Parking Area Information")

with st.expander("Bbox filter (enter min_lon, min_lat, max_lon, max_lat)"):
    with st.form("bbox_form"):
        bbox_input = st.text_input("Bbox", value= st.session_state.parking_bbox or "",  help="Format: min_lon,min_lat,max_lon,max_lat")
        apply_col, clear_col = st.columns(2)

        with apply_col:
            bbox_apply = st.form_submit_button("Apply Bbox")
        with clear_col:
            bbox_clear = st.form_submit_button("Clear Bbox")

        if bbox_apply:
            clean_val = bbox_input.replace(" ", "").replace("[","").replace("]", "") #type: ignore
            st.session_state.parking_bbox = clean_val or None #type: ignore
        if bbox_clear:
            st.session_state.parking_bbox = None

cols = st.columns([2, 1])
map_col = cols[0]
table_col = cols[1]

with map_col:
    chosen_bbox = st.session_state.parking_bbox

    if chosen_bbox:
        st.caption(f"Active bbox: {chosen_bbox}")

    if st.session_state.parking_selected_id is not None:
        st.caption(f"Selected parking area: {st.session_state.parking_selected_id}")

    data = get_parking_areas(limit=500, offset=0, bbox=chosen_bbox)
    items = data.get("items", [])

    if st.session_state.parking_selected_id is None:
        st.caption(f"Parking Area shown: {len(items)}")

    if st.session_state.parking_selected_id is not None:
        items = [
            item for item in items
            if item.get("parking_area_id") == st.session_state.parking_selected_id
        ]
        st.caption("Parking area shown: 1")

    m = folium.Map(location=st.session_state.parking_map_center, zoom_start= st.session_state.parking_map_zoom)
    draw = Draw(export=False,
                draw_options={
                    "polyline": False,
                    "circle": False,
                    "marker": False,
                    "circlemaker": False })
    draw.add_to(m)

    if st.session_state.parking_drawn_feature:
        folium.GeoJson(st.session_state.parking_drawn_feature,
                       style_function=lambda x: {
                           "color": "#df0e8b", 
                           "weight": 3,
                           "fill": False }).add_to(m)
    for it in items:
        geom = it.get("geom")
        if geom:
            feature = {
                "type": "Feature",
                "geometry": geom,
                "properties": {
                    "parking_area_id" : it.get("parking_area_id"),
                    "capacity": it.get("capacity")
                }
            }
            gj = folium.GeoJson(feature,
                                style_function=lambda x: {
                                    "color": "#1a82e4",
                                    "fillColor": "#4ec9e5",
                                    "fillOpacity": 0.6,
                                    "weight": 3,}).add_to(m)
    st_map = st_folium(m, width=700, height=500, key="parking_map", returned_objects=["last_active_drawing", "last_clicked_object"])

    clicked = st_map.get("last_clicked_object")
    if clicked and isinstance(clicked, dict) and "lat" in clicked and "lon" in clicked:
        clicked_lon = clicked["lon"]
        clicked_lat = clicked["lat"]

        clicked_id = None
        for item in data.get("items", []):
            geom = item.get("geom")
            if geom and point_in_polygon(clicked_lon, clicked_lat, geom.get("coordinates")):
                clicked_id = item.get("parking_area_id")
                break

        if clicked_id is not None and clicked_id != st.session_state.parking_selected_id:
            st.session_state.parking_selected_id = clicked_id
            st.rerun()

    drawn = st_map.get("last_active_drawing")
    if drawn and isinstance(drawn, dict) and drawn.get("geometry"):
        if st.session_state.parking_drawn_feature != drawn:
            st.session_state.parking_selected_id = None
        st.session_state.parking_drawn_feature = drawn

        coords = drawn["geometry"].get("coordinates")
        if coords:
            geom_type = drawn["geometry"].get("type")
            if isinstance(coords[0][0], list):
                pts = coords[0]
            else:
                pts = coords

            lons = [p[0] for p in pts]
            lats = [p[1] for p  in pts]
            drawn_bbox = f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"

            st.session_state.parking_map_center = [
                (min(lats) + max(lats)) / 2,
                (min(lons) + max(lons)) / 2
            ]

            st.session_state.parking_bbox = drawn_bbox
            st.rerun()

with table_col:
    st.subheader("Displayed Parking Areas")
    if items:
        table = [{
            "parking_area_id": i.get("parking_area_id"),
            "name": i.get("name"),
            "capacity": i.get("capacity"),
            "created_at": i.get("created_at")
        } for i in items]
        st.table(table)
    else:
        st.write("No parking areas to display.")