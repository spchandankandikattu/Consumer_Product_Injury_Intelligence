"""Small design functions that are used on many pages."""
import plotly.graph_objects as go
import streamlit as st

NAVY, BLUE, TEAL, AMBER, RED = "#17365D", "#245B91", "#2A7F8E", "#E6A23C", "#D94B45"
TEXT, GREY, LINE = "#263238", "#667085", "#E3E9F0"


def page_header(title, text):
    """Navy title box at the top of each page."""
    st.markdown(f'<div class="page-header"><h1>{title}</h1><p>{text}</p></div>', unsafe_allow_html=True)


def number_card(column, label, value, hint="", alert=False):
    """White card with one important number."""
    style = "card alert" if alert else "card"
    column.markdown(f'<div class="{style}"><div class="label">{label}</div><div class="value">{value}</div>'
                    f'<div class="hint">{hint}</div></div>', unsafe_allow_html=True)


def show_chart(figure, height=380, key=None):
    """Use the same style for every chart."""
    figure.update_layout(height=height, margin=dict(l=10, r=25, t=48, b=10), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                         font=dict(color=TEXT, size=13, family="Source Sans Pro, Segoe UI, Arial"), title_font=dict(color=NAVY, size=16), title_x=0.02,
                         legend=dict(orientation="h", y=-0.18))
    figure.update_xaxes(gridcolor=LINE, zeroline=False, automargin=True, title_font_size=13)
    figure.update_yaxes(gridcolor=LINE, zeroline=False, automargin=True)
    st.plotly_chart(figure, width="stretch", key=key, theme=None,
                    config={"displayModeBar": False})


def bar_chart(values, title, x_title, color=BLUE, as_percent=False, height=380, key=None):
    """Horizontal bar chart from a pandas Series (index = names). The biggest value is at the top."""
    values = values.sort_values()
    names = [str(name) if len(str(name)) <= 46 else str(name)[:44] + "..." for name in values.index]
    if as_percent:
        labels = [f"{v:.1f}%" for v in values]
    elif values.max() < 20:                       # small numbers need decimals
        labels = [f"{v:.2f}" for v in values]
    else:
        labels = [f"{v / 1e6:.2f}M" if v >= 1e6 else f"{v:,.0f}" for v in values]
    figure = go.Figure(go.Bar(x=values.values, y=list(range(len(values))), orientation="h", marker_color=color, text=labels,
                              textposition="outside", cliponaxis=False, customdata=list(values.index),
                              hovertemplate="%{customdata}: %{text}<extra></extra>"))
    figure.update_layout(title=title, xaxis_title=x_title)
    figure.update_xaxes(range=[0, max(values.max() * 1.22, 0.1)])
    figure.update_yaxes(tickvals=list(range(len(values))), ticktext=names, showgrid=False, ticksuffix=" ")
    show_chart(figure, height, key)


def short_number(value):
    """1234567 -> 1.23 million, 45678 -> 45,700 (estimates must not look more exact than they are)."""
    return f"{value / 1e6:.2f} million" if value >= 1e6 else f"{round(value, -2):,.0f}" if value >= 1000 else f"{value:,.0f}"


def filter_row(cases, page):
    """Filters for year, product group, age group, sex and location. Returns the filtered cases."""
    with st.container(border=True):
        columns = st.columns([1.2, 1.4, 1, 0.9, 1.1])
        first, last = int(cases["year"].min()), int(cases["year"].max())
        years = columns[0].slider("Years", first, last, (first, last), key=page + "_years")
        choices = {}
        for column, (name, label) in zip(columns[1:], [("product_group", "Product category"), ("age_group", "Age group"),
                                                        ("sex_name", "Sex"), ("location_name", "Location")]):
            values = [v for v in cases[name].cat.categories if v != "Unknown"]
            choices[name] = column.multiselect(label, values, key=f"{page}_{name}", placeholder="All")
    selected = cases["year"].between(*years)
    for name, values in choices.items():
        if values:
            selected &= cases[name].isin(values)
    result = cases[selected]
    if result.empty:
        st.warning("No cases match these filters. Please remove one of them.")
        st.stop()
    return result


def reliability_note(cases):
    """CPSC rule: a small group gives an estimate that is not reliable."""
    if len(cases) < 20 or cases["weight"].sum() < 1200:
        st.warning("Fewer than 20 sample cases or an estimate below 1,200. CPSC does not treat such an estimate as reliable.", icon=":material/warning:")
