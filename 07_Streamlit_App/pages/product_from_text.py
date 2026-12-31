"""Page 5: find the product group in a free text."""
import streamlit as st

from components.ui import BLUE, TEAL, bar_chart, page_header
from utils.data import load_json
from utils.models import find_product

page_header("Product from text", "Write what happened in English. The model predicts which of 16 product groups was involved.")

LOW_CONFIDENCE = 0.60       # below this value about half of the predictions are wrong (see notebook 04)
EXAMPLES = {
    "E-scooter": "14YOM FELL OFF HIS E-SCOOTER AND HIT HIS HEAD, NO HELMET. DX: CHI",
    "Shower": "72YOF slipped in the shower at home and has hip pain. DX: hip fracture",
    "Knife": "35 year old man cut his finger while chopping onions with a kitchen knife",
    "Ladder": "61YOM fell off a ladder while cleaning gutters, DX: rib fracture",
    "No product named": "45YOM fell at home, DX: hip fracture",
    "Two products": "80YOF tripped on a rug and hit her head on the table"}

# st.session_state remembers the text when the page runs again
if "narrative" not in st.session_state:
    st.session_state["narrative"] = EXAMPLES["E-scooter"]


def use_example():
    if st.session_state["example"]:
        st.session_state["narrative"] = EXAMPLES[st.session_state["example"]]


st.pills("Try an example", list(EXAMPLES), key="example", on_change=use_example)
text = st.text_area("Emergency-room note", key="narrative", height=110, max_chars=2000)

if st.button("Find the product", type="primary", icon=":material/play_arrow:"):
    if len(text.split()) < 4:
        st.error("Please write at least 4 words, so that the model has enough information.")
        st.stop()
    result, words, known_words, model_name = find_product(text)
    if known_words < 3:
        st.error("The model does not know these words. Please describe the accident in English.")
        st.stop()

    best = result.iloc[0]
    left, right = st.columns(2)
    with left:
        sure = best["Probability"] >= LOW_CONFIDENCE
        st.markdown(f'<div class="result {"info" if sure else "medium"}">{"Predicted product group" if sure else "Not sure. Best guess"}'
                    f'<div class="big">{best["Product group"]}</div>Model probability {best["Probability"]:.0%}</div>', unsafe_allow_html=True)
        if not sure:
            st.warning(f"**Low confidence.** The second choice is: {result.iloc[1]['Product group']}. A person should check this case.")
        bar_chart(result.head(6).set_index("Product group")["Probability"] * 100, "The six most likely groups", "%", TEAL, True, 330)
    with right:
        bar_chart(words.set_index("Word")["Effect"], "Words that point to this group", "Effect in the TF-IDF model", BLUE, False, 460)
    score = next(m for m in load_json("03_Models/evaluation/narrative_metrics.json")["models"] if m["model"] == model_name)
    st.caption(f"Model for the prediction: {model_name}, accuracy {score['accuracy']:.1%} on the test cases. The word chart comes from the TF-IDF model.")

st.caption("The model always chooses one of its 16 groups, also when the text names no product, and it can be sure and still wrong. "
           "If TensorFlow is not installed, the app uses the TF-IDF model in place of the deep learning model.")
