import streamlit as st
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

st.set_page_config(
    page_title= "Road Segments", 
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

st.markdown("# Road Segments")

# BASE = "https://database-management-project.onrender.com"
BASE = "http://127.0.0.1:8000"
DEFAULT_ROAD_MAP_CENTER =[18.19, -67.14]
DEFAULT_ROAD_MAP_ZOOM = 12

if "road_bbox" not in st.session_state:
    st.session_state.road_bbox = None

if "road_map_center" not in st.session_state:
    st.session_state.road_map_center = DEFAULT_ROAD_MAP_CENTER.copy()

if "road_map_zoom" not in st.session_state:
    st.session_state.road_map_zoom = DEFAULT_ROAD_MAP_ZOOM

if "road_drawn_feature" not in st.session_state:
    st.session_state.road_drawn_feature = None

if "road_selected_id" not in st.session_state:
    st.session_state.road_selected_id = None

reset_col = st.columns([1,5])[0]
with reset_col:
    if st.button("Reset map", type="primary"):
        st.session_state.road_bbox = None
        st.session_state.road_map_center = DEFAULT_ROAD_MAP_CENTER.copy()
        st.session_state.road_map_zoom = DEFAULT_ROAD_MAP_ZOOM
        st.session_state.road_drawn_feature = None
        st.session_state.road_selected_id = None
        st.rerun()

def point_to_segment_distance(point_lon, point_lat, seg_start_lon, seg_start_lat, seg_end_lon, seg_end_lat):
    seg_vec_x = seg_end_lon - seg_start_lon
    seg_vec_y = seg_end_lat - seg_start_lat
    point_vec_x = point_lon - seg_start_lon
    point_vec_y = point_lat - seg_start_lat
    dot_proj = seg_vec_x * point_vec_x + seg_vec_y * point_vec_y

    if dot_proj <= 0: #closest to the start point
        delta_lon = point_lon - seg_start_lon
        delta_lat = point_lat - seg_start_lat
        return delta_lon * delta_lon + delta_lat * delta_lat

    seg_len_sq = seg_vec_x * seg_vec_x + seg_vec_y * seg_vec_y

    if seg_len_sq <= dot_proj: #closest to the end point
        delta_lon = point_lon - seg_end_lon
        delta_lat = point_lat - seg_end_lat
        return delta_lon * delta_lon + delta_lat * delta_lat

    proj_scalar = dot_proj / seg_len_sq #perpendicular to the middle
    proj_lon = seg_start_lon + proj_scalar * seg_vec_x
    proj_lat = seg_start_lat + proj_scalar * seg_vec_y
    delta_lon = point_lon - proj_lon
    delta_lat = point_lon - proj_lat

    return delta_lon * delta_lon + delta_lat * delta_lat

def point_near_linestring(lon, lat, coords, tol_deg=0.0005):
    if not coords:
        return False
    if isinstance(coords[0][0], list):
        pts = coords[0]
    else:
        pts = coords

    min_sq = float("inf")

    for i  in range(len(pts) - 1):
        x1, y1 = pts[i][0], pts[i][1]
        x2, y2 = pts[i + 1][0], pts[i + 1][1]

        d2 = point_to_segment_distance(lon, lat, x1, y1, x2, x2)
        if d2 < min_sq:
            min_sq = d2

    return min_sq <= tol_deg * tol_deg

def get_road_segments(limit=500, offset=0, name=None, bbox=None):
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
        response = requests.get(f"{BASE}/api/v1/road-segments-with-geom", params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching parking areas: {e}")
        return {"items": [], "count": 0}

st.subheader("Road Segment Information")

with st.expander("Bbox filter (enter min_lon, min_lat, max_lon, max_lat)"):
    with st.form("bbox_form"):
        bbox_input = st.text_input("Bbox", value= st.session_state.road_bbox or "",  help="Format: min_lon,min_lat,max_lon,max_lat")
        apply_col, clear_col = st.columns(2)

        with apply_col:
            bbox_apply = st.form_submit_button("Apply Bbox")
        with clear_col:
            bbox_clear = st.form_submit_button("Clear Bbox")

        if bbox_apply:
            clean_val = bbox_input.replace(" ", "").replace("[","").replace("]", "") #type: ignore
            st.session_state.road_bbox = clean_val or None #type: ignore
        if bbox_clear:
            st.session_state.road_bbox = None

cols = st.columns([2, 1])
map_col = cols[0]
table_col = cols[1]

with map_col:
    chosen_bbox = st.session_state.road_bbox

    if chosen_bbox:
        st.caption(f"Active bbox: {chosen_bbox}")

    if st.session_state.road_selected_id is not None:
        st.caption(f"Selected road segment: {st.session_state.road_selected_id}")

    data = get_road_segments(limit=500, offset=0, bbox=chosen_bbox)
    items = data.get("items", [])

    if st.session_state.road_selected_id is not None:
        items = [
            item for item in items
            if item.get("road_id") == st.session_state.road_selected_id
        ]
        st.caption("Parking area shown: 1")

    m = folium.Map(location=st.session_state.road_map_center, zoom_start= st.session_state.road_map_zoom)
    draw = Draw(export=False,
                draw_options={
                    "polyline": False,
                    "circle": False,
                    "marker": False,
                    "circlemarker": False })
    draw.add_to(m)

    if st.session_state.road_drawn_feature:
        folium.GeoJson(st.session_state.road_drawn_feature,
                       style_function=lambda x: {
                           "color": "#df0e8b", 
                           "weight": 3,
                           "fill": False }).add_to(m)
    for it in items:
        geom = it.get("geom")
        if geom:
            gj = folium.GeoJson(geom,
                                style_function=lambda x: {
                                    "color": "#1a82e4",
                                    "fillColor": "#4ec9e5",
                                    "fillOpacity": 0.6,
                                    "weight": 3,}).add_to(m)
    st_map = st_folium(m, width=700, height=500, key="road_map", returned_objects=["last_active_drawing", "last_clicked_object"])

    clicked = st_map.get("last_clicked_object")
    if clicked and isinstance(clicked, dict) and "lat" in clicked and "lon" in clicked:
        clicked_lon = clicked["lon"]
        clicked_lat = clicked["lat"]

        clicked_id = None
        for item in data.get("items", []):
            geom = item.get("geom")
            if geom and point_near_linestring(clicked_lon, clicked_lat, geom.get("coordinates")):
                clicked_id = item.get("road_id")
                break

        if clicked_id is not None and clicked_id != st.session_state.road_selected_id:
            st.session_state.road_selected_id = clicked_id
            st.rerun()

    drawn = st_map.get("last_active_drawing")
    if drawn and isinstance(drawn, dict) and drawn.get("geometry"):
        st.session_state.road_selected_id = None
        st.session_state.road_drawn_feature = {
            "type" : "Feature",
            "geometry": drawn["geometry"],
            "properties": drawn.get("properties", {})
        }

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

            st.session_state.road_bbox = drawn_bbox
            st.rerun()

with table_col:
    st.subheader("Displayed Road Segments")
    if items:
        table = [{
            "road_id": i.get("road_id"),
            "name": i.get("name"),
            "speed_limit_kph": i.get("speed_limit_kph"),
        } for i in items]
        st.table(table)
    else:
        st.write("No road segments to display.")