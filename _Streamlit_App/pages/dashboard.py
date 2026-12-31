"""Page 2: injury dashboard with filters."""
import plotly.graph_objects as go
import streamlit as st

from components.ui import AMBER, BLUE, NAVY, RED, TEAL, bar_chart, filter_row, number_card, page_header, reliability_note, short_number, show_chart
from utils.data import admission_rate, load_cases, summary_by

page_header("Injury dashboard", "Choose filters to see the trend, the products and the injuries. All charts show national estimates.")
cases = filter_row(load_cases(), "dashboard")
reliability_note(cases)
number_of_years = cases["year"].nunique()

columns = st.columns(4)
number_card(columns[0], "Sample cases", f"{len(cases):,}", "Real patients in the sample")
number_card(columns[1], "National estimate", short_number(cases["weight"].sum()), f"{number_of_years} year(s) together")
number_card(columns[2], "Estimate per year", short_number(cases["weight"].sum() / number_of_years), "Average of the selected years")
number_card(columns[3], "Admission rate", f"{admission_rate(cases):.1f}%", "Weighted", alert=True)
st.write("")

left, right = st.columns(2)
yearly = summary_by(cases, "year")
with left:
    figure = go.Figure(go.Bar(x=yearly.index, y=yearly["estimate"], marker_color=BLUE, hovertemplate="%{x}: %{y:,.0f}<extra></extra>"))
    figure.update_layout(title="Estimated emergency visits per year")
    figure.update_xaxes(dtick=1)
    show_chart(figure)
with right:
    figure = go.Figure(go.Scatter(x=yearly.index, y=yearly["admission_rate"], mode="lines+markers+text", line=dict(color=RED, width=3),
                                  text=[f"{v:.1f}%" for v in yearly["admission_rate"]], textposition="top center", hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    figure.update_layout(title="Admission rate per year (%)")
    figure.update_xaxes(dtick=1)
    figure.update_yaxes(range=[0, max(yearly["admission_rate"].max() * 1.25, 1)])
    show_chart(figure)
if yearly.index.max() >= 2024:
    st.caption("Read 2024 and 2025 with care: the group of hospitals changed in 2024, and cases with the code 'Floors' doubled suddenly in April 2025, "
               "probably because of a change in coding. See About and method.")

left, right = st.columns(2)
with left:
    bar_chart(cases.groupby("product_group", observed=True)["weight"].sum().nlargest(10), "Product categories (top 10)", "Estimated visits", TEAL, height=430)
with right:
    months = cases.groupby("month")["weight"].sum()
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    figure = go.Figure(go.Bar(x=[names[m - 1] for m in months.index], y=months.values, hovertemplate="%{x}: %{y:,.0f}<extra></extra>",
                              marker_color=[AMBER if v == months.max() else BLUE for v in months]))
    figure.update_layout(title="Estimated visits per month (highest month in amber)")
    show_chart(figure, 430)

left, right = st.columns(2)
with left:
    bar_chart(cases.groupby("diagnosis_name", observed=True)["weight"].sum().nlargest(10), "Diagnoses (top 10)", "Estimated visits", NAVY)
with right:
    places = cases.groupby("location_name", observed=True)["weight"].sum()
    bar_chart(places[places > 0], "Where did it happen?", "Estimated visits", TEAL)
    st.caption("NEISS records only the type of place. It has no state or city.")

table = summary_by(cases, "product_name").sort_values("estimate", ascending=False).round(1).reset_index().rename(columns={"group": "product"})
st.download_button("Download the product table (CSV)", table.to_csv(index=False), "neiss_products_filtered.csv", "text/csv", icon=":material/download:")
