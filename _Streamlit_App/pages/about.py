"""Page 9: method, limitations and references."""
import streamlit as st

from components.ui import page_header

page_header("About and method", "How the project was made, what its limits are and where the data comes from.")

left, right = st.columns(2)
with left:
    st.subheader("Project")
    st.markdown("""
**Title:** Consumer Product Injury Intelligence: Predicting Hospital Admission from Emergency-Room Cases, Identifying Products from Narratives, and a GenAI Product-Safety Assistant

**Student:** S P Chandan KANDIKATTU

**Tools:** Python, pandas, scikit-learn, XGBoost, SHAP, TensorFlow/Keras, FAISS, MySQL, Power BI and Streamlit
""")
    st.subheader("Method")
    st.markdown("""
1. Download seven official NEISS files (2019 to 2025) and clean them.
2. Calculate national estimates with the case weights.
3. Train and compare models for hospital admission.
4. Train and compare text models that find the product group.
5. Build a search over 120,000 case texts (RAG) for the assistant.
6. Show the results in Power BI and in this app.

**Admission target:** 1 = treated and admitted, transferred for admission, or died. 0 = examined and sent home.
Patients who were held for observation are not used for the model, because their result is not clear.
""")
with right:
    st.subheader("Limitations")
    st.markdown("""
- NEISS is a **sample** of about 80 hospitals. National numbers are estimates with an error (about 16% on each side for the total of 2025).
- It contains only **emergency-room visits**. Small injuries treated at home are missing.
- A product is **involved** in the injury. The data does not prove a defect or a cause.
- There is no number of users, so the data cannot show the risk per hour of use.
- NEISS has only the type of place. There is **no state or city**.
- **2024:** the group of hospitals and the weights changed.
- **2025:** cases with the code "Floors" doubled suddenly in April. This is probably a change in coding. Without floors, the estimate grew by about 3% and not 10%.
- The admission model finds only about half of the admitted children and teenagers.
""")
st.subheader("Ethics")
st.markdown("""
- The public files have no names, and nobody may try to identify a patient.
- Race and ethnicity are in the raw file, but the models do not use them.
- The app is for learning. It must not be used for medical decisions.
""")
st.subheader("References")
st.markdown("""
- CPSC, NEISS injury data: https://www.cpsc.gov/Research--Statistics/NEISS-Injury-Data
- NEISS query and download page: https://www.cpsc.gov/cgibin/NEISSQuery/home.aspx
""")
st.info("This is a student project. It is not an official product of the U.S. Consumer Product Safety Commission.", icon=":material/info:")
