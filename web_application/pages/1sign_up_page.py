import streamlit as st
import requests

st.set_page_config(
    page_title= "Sign Up", 
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

st.markdown("# Sign Up")

username = st.text_input("Username")
password = st.text_input("Password", type="password")

if st.button("Sign Up"):
    if not username.strip() or not password.strip():
        st.toast("Username and password are required.")
    else:
        try:
            # response = requests.post("http://127.0.0.1:8000/api/v1/users", json={"username": username, "password": password})
            resp = requests.post("https://database-management-project.onrender.com/api/v1/users", json={"username": username, "password": password})
            if resp.status_code in [201, 200]:
                st.toast("Sign up successful. Welcome!")
            else:
                st.toast(f"Sign up failed! — {resp.text}")
        except requests.RequestException:
            st.toast("Could not reach the server.")

st.page_link("pages/2login_page.py", label="Already have an account? Login instead!")

if st.session_state.user_id is None:
    st.stop()
with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()