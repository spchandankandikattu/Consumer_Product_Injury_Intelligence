"""Page 1: project overview with real numbers from the data."""
import streamlit as st

from components.ui import number_card, page_header, short_number
from utils.data import admission_rate, load_cases, load_json

cases = load_cases()
risk = load_json("03_Models/evaluation/admission_metrics.json")
text_model = load_json("03_Models/evaluation/narrative_metrics.json")["models"][0]      # the best model is first

page_header("Consumer Product Injury Intelligence",
            "Real U.S. emergency-room cases show which everyday products are involved in injuries, and who gets hurt.")

columns = st.columns(4)
number_card(columns[0], "Sample cases", f"{len(cases):,}", "Real patients, 2019 to 2025")
number_card(columns[1], "National estimate per year", short_number(cases["weight"].sum() / 7), "All U.S. emergency rooms")
number_card(columns[2], "Admitted to hospital", f"{admission_rate(cases):.1f}%", "Weighted share of patients", alert=True)
number_card(columns[3], "Product categories", cases["product_group"].nunique(), f"From {cases['product_1'].nunique()} NEISS codes")

st.write("")
left, right = st.columns([1.15, 1])
with left:
    st.subheader("What this project does")
    st.markdown("""
About 80 hospitals in the USA send information about each injury with a consumer product to the CPSC, the U.S. product-safety agency.
This database is called **NEISS**. The project uses it to help safety teams see problems earlier.

1. **Find patterns** in products, age groups, body parts and places.
2. **Predict** if an injured patient is likely to be admitted to hospital.
3. **Identify the product** from the short emergency-room text.
4. **Answer** product-safety questions with real case numbers.
""")
with right:
    st.subheader("Open a tool")
    st.page_link("pages/dashboard.py", label="Explore the injury dashboard", icon=":material/monitoring:")
    st.page_link("pages/product_analysis.py", label="Compare products and people", icon=":material/groups:")
    st.page_link("pages/admission_risk.py", label="Predict the admission risk", icon=":material/local_hospital:")
    st.page_link("pages/product_from_text.py", label="Find the product in a text", icon=":material/description:")
    st.page_link("pages/safety_assistant.py", label="Ask the safety assistant", icon=":material/chat:")
    st.page_link("pages/hazard_summary.py", label="Create a hazard summary", icon=":material/campaign:")

st.subheader("Model results on test data")
columns = st.columns(3)
number_card(columns[0], "Admission model: ROC-AUC", f"{risk['test']['roc_auc']:.3f}", "1.0 is perfect, 0.5 is guessing")
number_card(columns[1], "Admission model: recall", f"{risk['test']['recall']:.1%}", "Share of admitted patients found")
number_card(columns[2], "Product model: macro F1", f"{text_model['macro_f1']:.3f}", f"Accuracy {text_model['accuracy']:.1%}, 16 product groups")

st.write("")
st.info("**Sample case** = one real patient in a NEISS hospital. **National estimate** = the sum of the case weights, for all U.S. emergency rooms. "
        "NEISS does not contain injuries that were treated at home or by a family doctor.", icon=":material/info:")
st.caption("Data: National Electronic Injury Surveillance System (NEISS), U.S. Consumer Product Safety Commission, "
           "https://www.cpsc.gov/Research--Statistics/NEISS-Injury-Data")
