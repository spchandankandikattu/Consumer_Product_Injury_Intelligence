"""
Consumer Product Injury Intelligence - main file of the Streamlit app.
Start the app from this folder with:  streamlit run app.py
"""
from pathlib import Path
import sys

import streamlit as st

# make our own folders (components, utils) easy to import from every page
APP_FOLDER = Path(__file__).resolve().parent
if str(APP_FOLDER) not in sys.path:
    sys.path.insert(0, str(APP_FOLDER))

st.set_page_config(page_title="Consumer Product Injury Intelligence", page_icon=":material/health_and_safety:", layout="wide")

# load the design file
css = (APP_FOLDER / "assets" / "style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
st.logo(str(APP_FOLDER / "assets" / "logo.svg"), size="large")

# the menu: groups of pages. Each page is one file in the "pages" folder.
menu = st.navigation({
    "Overview": [
        st.Page("pages/home.py", title="Home", icon=":material/home:", default=True),
        st.Page("pages/dashboard.py", title="Injury dashboard", icon=":material/monitoring:"),
        st.Page("pages/product_analysis.py", title="Products and people", icon=":material/groups:")],
    "AI tools": [
        st.Page("pages/admission_risk.py", title="Admission risk", icon=":material/local_hospital:"),
        st.Page("pages/product_from_text.py", title="Product from text", icon=":material/description:"),
        st.Page("pages/safety_assistant.py", title="Safety assistant", icon=":material/chat:"),
        st.Page("pages/hazard_summary.py", title="Hazard summary", icon=":material/campaign:")],
    "Project": [
        st.Page("pages/model_performance.py", title="Model performance", icon=":material/insights:"),
        st.Page("pages/about.py", title="About and method", icon=":material/info:")]})

with st.sidebar:
    st.caption("Student project by S P Chandan KANDIKATTU. Not an official CPSC product and not medical advice.")

menu.run()
