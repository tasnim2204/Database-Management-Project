import streamlit as st

st.set_page_config(
    page_title="Database Management Project",
    layout="wide"
)

if "user_id" not in st.session_state:
    st.session_state.user_id = None

st.title("CIIC4060 - Car Tracking Term Project")

st.markdown(
    """
    Welcome to the Fall term Car Tracking Project - Phase III!
    
    Project done by:
     - *Tasnim Said Khader*
    """
)

if st.session_state.user_id is None:
    st.stop()
with st.sidebar:
    if st.button("Logout"):
        st.session_state.user_id = None
        st.rerun()