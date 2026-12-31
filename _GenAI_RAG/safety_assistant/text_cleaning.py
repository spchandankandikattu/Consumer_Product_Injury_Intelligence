"""Cleans a NEISS narrative. The notebooks and the app use this same file, so training and prediction use the same rules."""
import csv
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
with open(PROJECT / "01_Data" / "data_dictionary" / "abbreviations.csv", encoding="utf-8") as file:
    ABBREVIATIONS = {row["abbreviation"]: row["meaning"] for row in csv.DictReader(file)}


def clean_narrative(text):
    """Small letters, no age prefix, no numbers and no punctuation. Abbreviations become words (see notebook 01)."""
    text = str(text).upper().replace("C/O", " CO ").replace("S/P", " SP ").replace("W/", " W ")
    text = re.sub(r"\b\d+\s*(Y|YR|M|MO|DAY|D|WK)?\s*O?\s*[MF]?\b", " ", text)
    text = re.sub(r"[^A-Z\s]", " ", text)
    words = [ABBREVIATIONS.get(word, word.lower()) for word in text.split()]
    words = [word for word in words if word not in ("yom", "yof", "yo", "mom", "mof")]
    return " ".join(words)
