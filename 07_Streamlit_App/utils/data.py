"""Functions that load data. st.cache_data / st.cache_resource keep the result in memory, so each file is read only once."""
from pathlib import Path
import json

import pandas as pd
import streamlit as st

PROJECT = Path(__file__).resolve().parents[2]
RESULTS = PROJECT / "10_Results"
CLEAN_FILE = PROJECT / "01_Data" / "processed" / "neiss_clean.parquet"

COLUMNS = ["case_number", "treatment_date", "year", "month", "season", "age_group", "sex_name", "body_part_name", "diagnosis_name",
           "disposition_name", "admitted", "location_name", "fall", "product_1", "product_name", "product_group", "weight"]

AGE_ORDER = ["0-4", "5-12", "13-19", "20-34", "35-49", "50-64", "65-79", "80+", "Unknown"]


@st.cache_resource(show_spinner="Loading 2.4 million cases...")
def load_cases():
    """Read the clean data made by notebook 01. All pages share this table, so no page may change it."""
    if not CLEAN_FILE.exists():
        st.error("The file 01_Data/processed/neiss_clean.parquet is missing. Run notebook 01 first.")
        st.stop()
    cases = pd.read_parquet(CLEAN_FILE, columns=COLUMNS)
    cases["age_group"] = cases["age_group"].cat.set_categories(AGE_ORDER)      # from young to old, not in alphabetical order
    return cases


@st.cache_resource
def load_documents():
    """The 120,000 cases with text for the search."""
    return pd.read_parquet(PROJECT / "04_GenAI_RAG" / "vector_store" / "documents.parquet")


@st.cache_data
def load_csv(path):
    """Read a small result table, for example a model comparison."""
    return pd.read_csv(PROJECT / path)


@st.cache_data
def load_json(path):
    return json.loads((PROJECT / path).read_text(encoding="utf-8"))


def admission_rate(cases):
    """Weighted share of admitted patients in %. Cases without a clear outcome (held for observation) are not counted."""
    known = cases[cases["admitted"].notna()]
    return float((known["weight"] * known["admitted"]).sum() / known["weight"].sum() * 100) if len(known) else 0.0


def summary_by(cases, column):
    """One row per group: sample cases, national estimate and weighted admission rate."""
    known = cases["admitted"].notna()
    table = pd.DataFrame({"group": cases[column], "weight": cases["weight"], "known_weight": cases["weight"].where(known, 0),
                          "admitted_weight": (cases["weight"] * cases["admitted"]).fillna(0)})
    result = table.groupby("group", observed=True).agg(sample_cases=("weight", "size"), estimate=("weight", "sum"),
                                                       known=("known_weight", "sum"), admitted=("admitted_weight", "sum"))
    result["admission_rate"] = (result["admitted"] / result["known"] * 100).fillna(0)
    return result.drop(columns=["known", "admitted"])
