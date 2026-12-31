"""Page 3: comparison of products, age groups, body parts and sex."""
import plotly.graph_objects as go
import streamlit as st

from components.ui import BLUE, NAVY, RED, TEAL, bar_chart, filter_row, page_header, show_chart
from utils.data import load_cases, summary_by

page_header("Products and people", "Which products are involved, and which people get hurt?")
cases = filter_row(load_cases(), "products")

product_tab, people_tab = st.tabs(["Products", "Age, sex and body part"])

with product_tab:
    minimum = st.select_slider("Smallest number of sample cases for a product", [20, 50, 100, 300, 500, 1000, 3000], value=500,
                               help="A rate from very few cases is not reliable. CPSC uses at least 20 cases.")
    table = summary_by(cases, "product_name")
    table = table[table["sample_cases"] >= minimum]
    if table.empty:
        st.info("No product has so many cases. Choose a smaller number.")
    else:
        left, right = st.columns(2)
        with left:
            bar_chart(table["estimate"].nlargest(15), "Most frequent products", "Estimated visits", BLUE, height=560)
        with right:
            bar_chart(table["admission_rate"].nlargest(15), "Highest admission rate", "% of patients", RED, True, 560)
        st.caption("A product can be involved without being defective or being the cause. For example, a fall is coded with the floor.")
        st.dataframe(table.sort_values("estimate", ascending=False).round({"estimate": 0}).reset_index(), hide_index=True, width="stretch", height=320,
                     column_config={"group": "Product", "sample_cases": st.column_config.NumberColumn("Sample cases", format="localized"),
                                    "estimate": st.column_config.NumberColumn("National estimate", format="localized"),
                                    "admission_rate": st.column_config.NumberColumn("Admission rate %", format="%.1f")})

with people_tab:
    ages = [a for a in cases["age_group"].cat.categories if a != "Unknown"]
    left, right = st.columns(2)
    with left:
        figure = go.Figure()
        for sex, color in [("Female", TEAL), ("Male", NAVY)]:
            values = cases[cases["sex_name"] == sex].groupby("age_group", observed=False)["weight"].sum().reindex(ages)
            figure.add_bar(x=ages, y=values, name=sex, marker_color=color, hovertemplate="%{x}: %{y:,.0f}<extra>" + sex + "</extra>")
        figure.update_layout(title="Estimated visits by age and sex", barmode="group")
        show_chart(figure, 400)
    with right:
        rates = summary_by(cases, "age_group")["admission_rate"].reindex(ages).fillna(0)
        figure = go.Figure(go.Bar(x=ages, y=rates, marker_color=RED, text=[f"{v:.1f}%" for v in rates], textposition="outside",
                                  hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
        figure.update_layout(title="Admission rate by age group (%)")
        figure.update_yaxes(range=[0, max(rates.max() * 1.2, 1)])
        show_chart(figure, 400)

    # share of each body part inside each age group
    grid = cases.pivot_table(index="body_part_name", columns="age_group", values="weight", aggfunc="sum", observed=True, fill_value=0)
    grid = grid[[a for a in ages if a in grid.columns]]
    grid = grid / grid.sum() * 100
    grid = grid.loc[grid.mean(axis=1).nlargest(12).index[::-1]]
    figure = go.Figure(go.Heatmap(z=grid.values, x=list(grid.columns), y=list(grid.index), colorscale=[[0, "#F4F7FA"], [1, TEAL]], showscale=False,
                                  text=[[f"{v:.0f}%" for v in row] for row in grid.values], texttemplate="%{text}",
                                  hovertemplate="%{y}, age %{x}: %{z:.1f}%<extra></extra>"))
    figure.update_layout(title="Injured body part in each age group (share of the visits of this age group)")
    figure.update_xaxes(type="category")
    show_chart(figure, 480)
