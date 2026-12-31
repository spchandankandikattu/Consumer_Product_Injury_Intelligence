"""Page 4: predict the admission risk of one patient."""
import datetime

import plotly.graph_objects as go
import streamlit as st

from components.ui import RED, TEAL, page_header, show_chart
from utils.data import load_cases
from utils.models import load_risk_model, predict_risk

page_header("Admission risk prediction", "Describe an injury. The trained XGBoost model estimates how often similar patients were admitted to hospital.")
cases = load_cases()
model = load_risk_model()
NAMES = {"age_group": "Age group", "sex_name": "Sex", "product_group": "Product category", "body_part_name": "Body part", "diagnosis_name": "Diagnosis",
         "location_name": "Location", "fire": "Fire", "alcohol": "Alcohol", "drug": "Drugs", "season": "Season", "year": "Year"}


def choices(column):
    """All values of a column, most frequent first."""
    return [v for v in cases[column].value_counts().index if v in model["choices"][column]]


with st.form("risk_form"):
    first, second, third = st.columns(3)
    age = first.number_input("Age in years (0 = baby)", 0, 115, 74)
    sex = first.selectbox("Sex", ["Female", "Male"])
    date = first.date_input("Treatment date", datetime.date(2025, 7, 15), min_value=datetime.date(2019, 1, 1), max_value=datetime.date(2025, 12, 31))
    products = choices("product_group")
    product = second.selectbox("Product category", products, index=products.index("Ladders and step stools"))
    parts = choices("body_part_name")
    body = second.selectbox("Injured body part", parts, index=parts.index("Lower trunk"), help="Lower trunk = lower back, hip and pelvis")
    diagnoses = choices("diagnosis_name")
    diagnosis = second.selectbox("Diagnosis", diagnoses, index=diagnoses.index("Fracture"))
    places = choices("location_name")
    place = third.selectbox("Location", places, index=places.index("Home"))
    alcohol = third.checkbox("Alcohol was involved")
    drug = third.checkbox("Drugs were involved")
    fire = third.checkbox("Fire or smoke was involved")
    submitted = st.form_submit_button("Predict the risk", type="primary", icon=":material/play_arrow:")

if submitted:
    limits = [(4, "0-4"), (12, "5-12"), (19, "13-19"), (34, "20-34"), (49, "35-49"), (64, "50-64"), (79, "65-79"), (200, "80+")]
    age_group = next(name for limit, name in limits if age <= limit)
    season = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer"}.get(date.month, "Fall")
    details = {"age_group": age_group, "sex_name": sex, "product_group": product, "body_part_name": body, "diagnosis_name": diagnosis, "location_name": place,
               "fire": int(fire), "alcohol": int(alcohol), "drug": int(drug), "season": season, "year": date.year}
    probability, category, effects = predict_risk(details)

    left, right = st.columns([1, 1.4])
    with left:
        st.markdown(f'<div class="result {category.lower()}">Estimated admission probability<div class="big">{probability:.0%}</div>'
                    f'{category} risk group</div>', unsafe_allow_html=True)
        similar = cases[(cases["age_group"] == age_group) & (cases["product_group"] == product) & (cases["body_part_name"] == body)
                        & (cases["diagnosis_name"] == diagnosis) & cases["admitted"].notna()]
        if len(similar) >= 20:
            st.write(f"**Compare with real data:** {len(similar):,} sample cases have the same age group ({age_group}), product, body part and diagnosis. "
                     f"**{similar['admitted'].mean():.0%}** of them were admitted.")
        else:
            st.write(f"Only {len(similar)} real cases have this combination, so read the result with care.")
    with right:
        order = sorted(effects, key=lambda name: abs(effects[name]))
        figure = go.Figure(go.Bar(x=[effects[n] for n in order], y=[NAMES[n] for n in order], orientation="h",
                                  marker_color=[RED if effects[n] > 0 else TEAL for n in order], hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
        figure.update_layout(title="Why? Effect of each input (SHAP values)", xaxis_title="Lowers the risk (teal)   |   Raises the risk (red)")
        show_chart(figure, 420)

st.warning("This is a learning tool. It must not be used for medical decisions. The model misses about half of the admitted children, "
           "so a low result for a child is not a sign of safety.", icon=":material/warning:")
st.caption(f"Risk groups: Low below {model['medium_from']:.0%}, Medium {model['medium_from']:.0%} to {model['threshold']:.0%}, High {model['threshold']:.0%} or more. "
           "The High limit is small because only about 12% of all sample cases are admitted. The model does not use race or the case text.")
