import streamlit as st
import requests
import bcrypt

st.set_page_config(
    page_title= "Sign Up", 
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

st.markdown("# Log In")

username = st.text_input("Username")
password = st.text_input("Password", type="password")

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if st.button("Log In"):
    if not username.strip() or not password.strip():
        st.toast("Username and password are required.")
    else:
        try:
            # response = requests.get(f"http://127.0.0.1:8000/api/v1/users/{username}", json={"username": username, "password": password})
            response = requests.get("https://database-management-project.onrender.com/api/v1/users/{username}", json={"username": username, "password": password})
            if response.status_code == 200:
                user = response.json()
                stored_password = user.get("password")

                if stored_password and bcrypt.checkpw(password.encode("utf-8"), stored_password.encode("utf-8")):
                    st.session_state.user_id = user.get("user_id")
                    st.toast("Login successful. Welcome back!")
                elif response.status_code == 404:
                    st.toast("Invalid username or password")
            else:
                st.toast(f"Log in failed! — {response.text}")
        except requests.RequestException:
            st.toast("Could not reach the server.")

st.page_link("pages/1sign_up_page.py", label="Don't have an account yet? Sign up instead!")

if st.session_state.user_id is None:
    st.stop()
with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()