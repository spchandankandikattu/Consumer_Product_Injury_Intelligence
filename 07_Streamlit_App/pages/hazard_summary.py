"""Page 7: hazard summary for one product category."""
import pandas as pd
import streamlit as st

from components.ui import TEAL, bar_chart, number_card, page_header, short_number
from utils.data import load_cases, load_documents
from utils.models import load_rag

page_header("Hazard summary", "Choose a product category to create a one-page summary for product-safety teams.")
cases, documents = load_cases(), load_documents()
rag, _ = load_rag()

group = st.selectbox("Product category", list(rag.SAFETY_TIPS), index=list(rag.SAFETY_TIPS).index("Scooters, e-bikes and off-road vehicles"))
if st.button("Create the summary", type="primary", icon=":material/campaign:"):
    with st.spinner("Creating the summary..."):
        # saved in the session, so that the summary stays after the download button is used
        st.session_state["summary"] = (group, rag.hazard_summary(group, cases, documents))

if "summary" in st.session_state:
    name, summary = st.session_state["summary"]
    facts = summary["facts"]
    st.subheader(name)
    columns = st.columns(3)
    number_card(columns[0], "National estimate per year", short_number(facts["national_estimate_per_year"]), facts["years"])
    number_card(columns[1], "Sample cases", f"{facts['sample_cases']:,}")
    number_card(columns[2], "Admission rate", f"{facts['admission_rate_percent']}%", "Weighted", alert=True)
    st.write("")
    if summary["text"]:
        st.markdown(summary["text"])
        st.caption("Written by Gemini from the facts below. Check it before you use it.")
    if summary["note"]:
        st.info(summary["note"])

    left, right = st.columns([1.3, 1])
    with left:
        bar_chart(pd.Series(facts["top_products"]), "Main products", "Estimated visits per year", TEAL, height=270)
        bar_chart(pd.Series(facts["top_diagnoses"]), "Main diagnoses", "Estimated visits per year", height=300)
    with right:
        st.markdown('<span class="advice-title">General safety tips, not taken from the cases</span>', unsafe_allow_html=True)
        st.markdown("\n".join(f"{number}. {tip}" for number, tip in enumerate(summary["tips"], 1)))
        st.markdown('<span class="fact-title">Three recent admitted cases</span>', unsafe_allow_html=True)
        for row in summary["examples"].itertuples():
            st.markdown(f"**Case {row.case_number}** ({row.treatment_date:%d %b %Y}, {row.product_name})")
            st.text(row.narrative[:220])

    lines = [f"HAZARD SUMMARY: {name}", "", f"National estimate per year: {facts['national_estimate_per_year']:,} ({facts['years']})",
             f"Sample cases: {facts['sample_cases']:,}", f"Admission rate: {facts['admission_rate_percent']}% (weighted)",
             "Main products: " + "; ".join(facts["top_products"]), "Main diagnoses: " + "; ".join(facts["top_diagnoses"]), "",
             "General safety tips:", *[f"- {tip}" for tip in summary["tips"]], "",
             "Example cases: " + ", ".join(summary["examples"]["case_number"].astype(str)),
             "Data: CPSC NEISS. The cases do not prove a product defect. Student project, not an official CPSC document."]
    st.download_button("Download the summary (text file)", "\n".join(lines), "hazard_summary.txt", icon=":material/download:")
