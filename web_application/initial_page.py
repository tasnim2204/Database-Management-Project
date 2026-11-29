import streamlit as st

st.set_page_config(
    page_title="Database Management Project",
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

st.title("CIIC4060 - Car Tracking Term Project", text_alignment="center")
st.subheader("Welcome to the Fall term Car Tracking Project - Phase III!")

st.markdown(
    """
    Please login or sign up to continue.


    Project done by:
     - *Tasnim Said Khader*
    """
)

col1, col2 = st.columns(2)
with col1:
    if st.button("Sign-Up", use_container_width=True, type="primary"):
        st.switch_page("pages/1sign_up_page.py")
with col2:
    if st.button("Log-In", use_container_width=True, type="primary"):
        st.switch_page("pages/2login_page.py")

if st.session_state.user_id is None:
    st.stop()
with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()