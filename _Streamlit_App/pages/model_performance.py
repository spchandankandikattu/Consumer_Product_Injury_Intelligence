"""Page 8: results of the models on test data."""
import plotly.graph_objects as go
import streamlit as st

from components.ui import BLUE, RED, TEAL, bar_chart, number_card, page_header, show_chart
from utils.data import RESULTS, load_csv, load_json

page_header("Model performance", "All scores are measured on test cases that the models did not see during training.")


def confusion_chart(matrix, labels, title, height, as_percent=False):
    """Heatmap with the actual class in the rows and the predicted class in the columns."""
    if as_percent:
        matrix = [[value / sum(row) * 100 for value in row] for row in matrix]
    texts = [[f"{v:.0f}" if as_percent else f"{v:,}" for v in row] for row in matrix]
    figure = go.Figure(go.Heatmap(z=matrix, x=labels, y=labels, colorscale=[[0, "#F4F7FA"], [1, BLUE]], showscale=False, text=texts,
                                  texttemplate="%{text}", hovertemplate="Actual: %{y}<br>Predicted: %{x}<br>%{text}<extra></extra>"))
    figure.update_layout(title=title, xaxis_title="Predicted", yaxis_title="Actual")
    figure.update_yaxes(autorange="reversed")
    show_chart(figure, height)


risk_tab, text_tab = st.tabs(["Admission model", "Product from text"])

with risk_tab:
    metrics = load_json("03_Models/evaluation/admission_metrics.json")
    test = metrics["test"]
    columns = st.columns(5)
    for column, (name, label) in zip(columns, [("roc_auc", "ROC-AUC"), ("pr_auc", "PR-AUC"), ("recall", "Recall"), ("precision", "Precision"), ("f1", "F1 score")]):
        number_card(column, label, f"{test[name]:.3f}")
    st.caption(f"Final model: tuned XGBoost with threshold {metrics['threshold']:.2f}, tested on {metrics['test_rows']:,} cases. "
               f"5-fold cross-validation ROC-AUC: {metrics['cv_roc_auc_mean']:.3f}. "
               f"Trained on 2019-2024 and tested on 2025: ROC-AUC {metrics['time_test']['roc_auc']:.3f}.")
    left, right = st.columns([1, 1.2])
    with left:
        confusion_chart(metrics["confusion_matrix"], ["Not admitted", "Admitted"], "Confusion matrix (cases)", 420)
    with right:
        drivers = load_csv("10_Results/metrics/shap_drivers.csv").head(12)
        figure = go.Figure(go.Bar(x=drivers["Mean_SHAP_When_Present"], y=drivers["Feature_Group"].str.replace("_name", "").str.replace("_", " ") + ": " + drivers["Feature_Value"],
                                  orientation="h", marker_color=[RED if v > 0 else TEAL for v in drivers["Mean_SHAP_When_Present"]],
                                  hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
        figure.update_layout(title="12 most important SHAP drivers", xaxis_title="Lowers the risk (teal)   |   Raises the risk (red)")
        figure.update_yaxes(autorange="reversed")
        show_chart(figure, 420)
    st.subheader("Is the model fair for each group?")
    fairness = load_csv("10_Results/metrics/admission_fairness.csv")
    ages = ["0-4", "5-12", "13-19", "20-34", "35-49", "50-64", "65-79", "80+"]
    recall = fairness[fairness["group_type"] == "age_group"].set_index("group")["recall"].reindex(ages) * 100
    figure = go.Figure(go.Bar(x=ages, y=recall, marker_color=BLUE, text=[f"{v:.0f}%" for v in recall], textposition="outside"))
    figure.update_layout(title="Recall by age group: share of the admitted patients that the model finds")
    figure.update_yaxes(range=[0, 110])
    show_chart(figure, 340)
    st.write("The model misses about half of the admitted children and teenagers, because few young patients are admitted. This is an important limit.")
    st.subheader("All models")
    st.dataframe(load_csv("10_Results/metrics/admission_model_comparison.csv"), hide_index=True, width="stretch")
    with st.expander("More charts from the notebook"):
        for file in sorted((RESULTS / "figures").glob("1[0-2]_*.png")):
            st.image(str(file))

with text_tab:
    metrics = load_json("03_Models/evaluation/narrative_metrics.json")
    used = metrics["models"][0]                       # the best model is first
    columns = st.columns(3)
    number_card(columns[0], "Best model", used["model"], "Deep learning, used in this app")
    number_card(columns[1], "Accuracy", f"{used['accuracy']:.1%}", f"{metrics['test_rows']:,} test cases")
    number_card(columns[2], "Macro F1", f"{used['macro_f1']:.3f}", "Each product group has the same importance")
    st.write("")
    left, right = st.columns(2)
    with left:
        scores = load_csv("10_Results/metrics/narrative_model_comparison.csv").set_index("model")["macro_f1"]
        bar_chart(scores * 100, "Macro F1 of each model", "Macro F1 (%)", TEAL, True, 300)
        st.caption("The TF-IDF model is only a little weaker. The app uses it to show the important words.")
    with right:
        classes = load_csv("10_Results/metrics/narrative_f1_per_class.csv").set_index("product_group")
        bar_chart(classes[metrics["best_model"]] * 100, "F1 of each product group (best model)", "F1 (%)", BLUE, True, 480)
    confusion_chart(metrics["confusion_matrix_best_model"], metrics["classes"], "Confusion matrix (% of each actual group)", 720, as_percent=True)
    st.info("DistilBERT and the Gemini prompts are prepared in notebooks 04 and 05, but they were not run. So no scores are shown for them.",
            icon=":material/info:")
