"""Functions that load the trained models and make predictions."""
from pathlib import Path
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
import streamlit as st
import xgboost as xgb

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")      # hide TensorFlow start-up messages
PROJECT = Path(__file__).resolve().parents[2]
sys.path.append(str(PROJECT / "04_GenAI_RAG" / "safety_assistant"))
from text_cleaning import clean_narrative


# ---------- 1. admission risk ----------
@st.cache_resource
def load_risk_model():
    return joblib.load(PROJECT / "03_Models" / "admission_model" / "admission_model.joblib")


def predict_risk(details):
    """
    details: dictionary with the values of the form.
    Returns the probability, the risk category and the effect of each input.
    """
    saved = load_risk_model()
    row = pd.DataFrame([details])[saved["features"]].astype(str)
    probability = float(saved["pipeline"].predict_proba(row)[0, 1])
    if probability >= saved["threshold"]:
        category = "High"
    elif probability >= saved["medium_from"]:
        category = "Medium"
    else:
        category = "Low"

    # XGBoost can calculate SHAP values itself (pred_contribs=True). The last value is the base value.
    encoded = saved["pipeline"].named_steps["encoder"].transform(row)
    booster = saved["pipeline"].named_steps["model"].get_booster()
    contributions = booster.predict(xgb.DMatrix(encoded), pred_contribs=True)[0][:-1]

    # one input has many 0/1 columns, so we add their effects together
    effects = {}
    for feature in saved["features"]:
        columns = [i for i, name in enumerate(saved["feature_names"]) if name.startswith(feature + "_")]
        effects[feature] = float(contributions[columns].sum())
    return probability, category, effects


# ---------- 2. product from narrative ----------
@st.cache_resource(show_spinner="Loading the text models...")
def load_narrative_models():
    """The TF-IDF model is always loaded. The deep learning model needs the package tensorflow."""
    folder = PROJECT / "03_Models" / "narrative_model"
    saved = joblib.load(folder / "narrative_tfidf_model.joblib")
    try:
        from tensorflow import keras
        network = keras.models.load_model(folder / "narrative_bigru.keras")
        words = json.loads((folder / "vocabulary.json").read_text())
        word_numbers = {word: number for number, word in enumerate(words)}
    except ImportError:
        network, word_numbers = None, {}
    return saved, network, word_numbers


def predict_with_network(text, network, word_numbers):
    """Change the words into 45 numbers (as in notebook 04) and ask the Bidirectional GRU. 0 = empty place, 1 = unknown word."""
    numbers = [word_numbers.get(word, 1) for word in text.split()][:45]
    numbers += [0] * (45 - len(numbers))
    return network.predict(np.array([numbers]), verbose=0)[0]


def find_product(text):
    """Returns the probability of each product group, the most important words, the number of known words and the name of the model."""
    saved, network, word_numbers = load_narrative_models()
    text = clean_narrative(text)
    tfidf = saved["pipeline"].named_steps["tfidf"]
    model = saved["pipeline"].named_steps["model"]
    vector = tfidf.transform([text])
    if network is not None:
        probabilities, model_name = predict_with_network(text, network, word_numbers), "Bidirectional GRU"
    else:
        probabilities, model_name = model.predict_proba(vector)[0], "TF-IDF + Logistic Regression"
    result = pd.DataFrame({"Product group": saved["classes"], "Probability": probabilities})
    result = result.sort_values("Probability", ascending=False).reset_index(drop=True)

    # word effect from the TF-IDF model = TF-IDF value x model weight of the predicted class
    effects = vector.multiply(model.coef_[probabilities.argmax()]).tocoo()
    words = pd.DataFrame({"Word": tfidf.get_feature_names_out()[effects.col], "Effect": effects.data})
    words = words[words["Effect"] > 0].sort_values("Effect", ascending=False).head(8)
    return result, words, vector.nnz, model_name


# ---------- 3. RAG assistant ----------
@st.cache_resource(show_spinner="Loading the safety assistant...")
def load_rag():
    import safety_assistant as rag
    return rag, rag.load_assistant()
