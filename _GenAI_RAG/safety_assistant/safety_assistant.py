"""
RAG product-safety assistant.

1. understand_question : find product, age, sex, body part, injury type and year in the question
2. get_facts           : national estimates from ALL cases, calculated with the NEISS weights (pandas)
3. retrieve            : find similar case narratives (FAISS vector search) as examples
4. answer_question     : facts + example cases with case numbers + general safety tips.
                         Gemini writes the text only if an API key exists.
"""
import json
import re
from pathlib import Path

import faiss
import joblib
import numpy as np

from gemini_client import ask_gemini, gemini_available
from text_cleaning import clean_narrative

RAG_FOLDER = Path(__file__).resolve().parents[1]
SAFETY_TIPS = json.loads((RAG_FOLDER / "safety_assistant" / "safety_tips.json").read_text(encoding="utf-8"))
MIN_SIMILARITY = 0.45       # below this value the cases do not fit the question (checked in notebook 06)

# word in the question -> text to search in the official product name. Special words come before general words.
PRODUCT_WORDS = {
    r"e-?scooters?|electric scooters?": "scooters, powered|scooters / skateboards, powered", r"scooters?": "scooter",
    r"e-?bikes?|electric (bikes?|bicycles?)|mopeds?": "power-assisted", r"bicycles?|bikes?|cycling": "bicycle",
    r"hoverboards?": "hoverboard", r"skateboards?|skateboarding": "skateboard", r"atvs?|off-road": "terrain vehicle|off-road",
    r"step ?stools?": "step stool", r"ladders?": "ladder", r"stairs?|steps": "stairs or steps", r"bunk beds?": "bunk bed",
    r"cribs?": "crib", r"high ?chairs?": "high ?chair", r"strollers?": "stroller", r"beds?": "beds|bedframe", r"trampolines?": "trampoline",
    r"playgrounds?|monkey bars|slides?": "playground|monkey bars|slides or", r"swings?": "swings or", r"toilets?": "toilet",
    r"showers?|bathtubs?|baths?": "bathtubs or showers", r"wheelchairs?": "wheelchair", r"chairs?": "chair", r"sofas?|couch(es)?": "sofas",
    r"tables?": "^tables", r"knife|knives": "kni(fe|ves)", r"stoves?|ovens?|cooking": "range|oven|cooking", r"microwaves?": "microwave",
    r"lawn ?mowers?|mowers?": "mower", r"chain ?saws?": "chain saw", r"saws?": "saw", r"nail guns?": "nail gun", r"hammers?": "hammer",
    r"fireworks?": "firework", r"batter(y|ies)": "batter", r"swimming|pools?": "swim", r"basketball": "basketball", r"football": "football",
    r"soccer": "soccer", r"baseball|softball": "baseball|softball", r"volleyball": "volleyball", r"hockey": "hockey", r"skiing": "snow skiing",
    r"gymnastics": "gymnastic", r"cheerleading": "cheerleading", r"exercise|treadmills?|gym": "exercise", r"weights?": "weight lifting",
    r"horses?|horseback": "horseback", r"grills?": "grill", r"candles?": "candle", r"heaters?": "heater", r"televisions?|tvs?": "television",
    r"medicines?|drugs?|tablets|pills": "drug", r"detergents?|laundry": "detergent", r"jewelry|jewellery": "jewelry", r"coins?": "coins",
    r"rugs?|carpets?": "rug|carpet", r"floors?": "floors or", r"doors?": "door", r"windows?": "window", r"shoes?|footwear": "footwear", r"toys?": "toy"}
AGE_WORDS = {r"infants?|bab(y|ies)|toddlers?": ["0-4"], r"child(ren)?|kids?": ["0-4", "5-12"], r"teen\w*|adolescents?": ["13-19"],
             r"young adults?": ["20-34"], r"older|elderly|seniors?|old people": ["65-79", "80+"], r"adults?": ["20-34", "35-49", "50-64"]}
SEX_WORDS = {r"women|woman|females?|girls?": "Female", r"men|man|males?|boys?": "Male"}
BODY_WORDS = {r"head": ["Head"], r"faces?|facial": ["Face"], r"eyes?": ["Eyeball"], r"fingers?": ["Finger"], r"hands?": ["Hand"], r"knees?": ["Knee"],
              r"ankles?": ["Ankle"], r"wrists?": ["Wrist"], r"shoulders?": ["Shoulder"], r"neck": ["Neck"], r"foot|feet": ["Foot"], r"back|hips?": ["Lower trunk"]}
INJURY_WORDS = {r"fractures?|broken": "Fracture", r"burns?|burned": "Burn", r"cuts?|lacerations?": "Laceration", r"concussions?": "Concussion",
                r"amputations?": "Amputation", r"poison\w*": "Poisoning", r"sprains?|strains?": "Strain", r"swallow\w*|ingest\w*": "Ingestion",
                r"dislocations?": "Dislocation", r"drown\w*": "Submersion"}
# a question without a known product or injury must contain one of these words
SAFETY_WORDS = r"injur|accident|hurt|safe|hazard|danger|prevent|risk|emergency|hospital|admi(t|ssion)|fall|fell|burn|cut|product|wound"


def load_assistant():
    """Load the embedding model and the vector store."""
    info = json.loads((RAG_FOLDER / "embeddings" / "embedding_info.json").read_text())
    if info["type"] == "sentence-transformers":
        from sentence_transformers import SentenceTransformer
        embedder = SentenceTransformer(info["model"])
    else:
        embedder = joblib.load(RAG_FOLDER / "embeddings" / "lsa_embedding_model.joblib")
    index = faiss.read_index(str(RAG_FOLDER / "vector_store" / "neiss_cases.faiss"))
    return {"embedder": embedder, "index": index, "info": info}


def make_embeddings(embedder, texts):
    """Change texts into vectors of length 1, so the dot product is the cosine similarity."""
    if hasattr(embedder, "encode"):                       # sentence-transformers model
        vectors = embedder.encode(list(texts), show_progress_bar=False)
    else:                                                  # TF-IDF + SVD model
        vectors = embedder.transform(list(texts))
    vectors = np.array(vectors, dtype="float32")
    faiss.normalize_L2(vectors)
    return vectors


def first_match(words, text):
    """Return (found word, value) for the first word of the dictionary that is in the text."""
    for pattern, value in words.items():
        match = re.search(r"\b(" + pattern + r")\b", text)
        if match:
            return match.group(0), value
    return None, None


def understand_question(question):
    """Find the filters with simple word lists."""
    text = question.lower()
    filters = {}
    word, value = first_match(PRODUCT_WORDS, text)
    if value:
        filters["product"] = {"word": word, "search": value}
    for key, words in [("ages", AGE_WORDS), ("sex", SEX_WORDS), ("body_parts", BODY_WORDS), ("injury", INJURY_WORDS)]:
        word, value = first_match(words, text)
        if value:
            filters[key] = value
    year = re.search(r"\b20[12]\d\b", text)
    if year:
        filters["year"] = int(year.group())
    return filters


def filter_cases(cases, filters):
    """Keep only the cases that match every filter. The columns are categories, so the search runs on the few category names."""
    selected = np.ones(len(cases), dtype=bool)

    def names_with(column, pattern):
        names = cases[column].cat.categories
        return names[names.str.contains(pattern, case=False, regex=True)]

    if "product" in filters:
        selected &= cases["product_name"].isin(names_with("product_name", filters["product"]["search"])).values
    if "product_group" in filters:
        selected &= (cases["product_group"] == filters["product_group"]).values
    if "ages" in filters:
        selected &= cases["age_group"].isin(filters["ages"]).values
    if "sex" in filters:
        selected &= (cases["sex_name"] == filters["sex"]).values
    if "body_parts" in filters:
        selected &= cases["body_part_name"].isin(filters["body_parts"]).values
    if "injury" in filters:
        selected &= cases["diagnosis_name"].isin(names_with("diagnosis_name", "^" + filters["injury"])).values
    if "year" in filters:
        selected &= (cases["year"] == filters["year"]).values
    return cases[selected]


def describe_filters(filters):
    """Readable text of the filters, for example 'scooter, age 13-19'."""
    parts = [filters["product"]["word"]] if "product" in filters else []
    if "product_group" in filters:
        parts.append(filters["product_group"])
    if "ages" in filters:
        parts.append("age " + " and ".join(filters["ages"]))
    parts += [filters["sex"]] if "sex" in filters else []
    parts += [f"injury to: {', '.join(filters['body_parts'])}"] if "body_parts" in filters else []
    parts += [f"diagnosis: {filters['injury']}"] if "injury" in filters else []
    parts += [str(filters["year"])] if "year" in filters else []
    return ", ".join(parts) if parts else "all products"


def get_facts(selected, filters):
    """National estimates with the NEISS weights. No AI is used here."""
    years = selected["year"].max() - selected["year"].min() + 1
    known = selected[selected["admitted"].notna()]
    top = lambda column, n: {str(k): int(round(v / years, -1)) for k, v in
                             selected.groupby(column, observed=True)["weight"].sum().nlargest(n).items() if v / years >= 10}
    estimate = selected["weight"].sum()
    return {"filter": describe_filters(filters), "years": f"{selected['year'].min()}-{selected['year'].max()}",
            "sample_cases": int(len(selected)), "national_estimate_per_year": int(round(estimate / years, -1)),
            "admission_rate_percent": round(float((known["weight"] * known["admitted"]).sum() / known["weight"].sum() * 100), 1) if len(known) else None,
            # CPSC rule: small groups are not reliable
            "stable_estimate": bool(len(selected) >= 20 and estimate / years >= 1200),
            "main_product_group": str(selected["product_group"].value_counts().index[0]),
            "top_products": top("product_name", 4), "top_diagnoses": top("diagnosis_name", 5),
            "top_body_parts": top("body_part_name", 4), "top_age_groups": top("age_group", 3)}


def retrieve(question, assistant, documents, selected_numbers=None, top_k=5):
    """Return the most similar cases. selected_numbers limits the search to cases that match the filters."""
    vector = make_embeddings(assistant["embedder"], [clean_narrative(question)])
    parameters = None
    if selected_numbers is not None:
        allowed = np.flatnonzero(documents["case_number"].isin(selected_numbers).values).astype("int64")
        if len(allowed) == 0:
            return documents.head(0).assign(similarity=[])
        parameters = faiss.SearchParameters(sel=faiss.IDSelectorBatch(allowed))
    scores, positions = assistant["index"].search(vector, top_k, params=parameters)
    found = positions[0] >= 0
    return documents.iloc[positions[0][found]].assign(similarity=scores[0][found])


def write_simple_answer(facts):
    """Create an answer from the calculated facts, without a language model."""
    lines = lambda values: "\n".join(f"- {name}: about {number:,} per year" for name, number in values.items())
    text = (f"**Filter:** {facts['filter']} ({facts['years']})\n\n"
            f"**National estimate:** about **{facts['national_estimate_per_year']:,}** emergency visits per year "
            f"(from {facts['sample_cases']:,} sample cases)\n\n")
    if facts["admission_rate_percent"] is not None:
        text += f"**Admitted to hospital:** {facts['admission_rate_percent']}% (weighted)\n\n"
    if not facts["stable_estimate"]:
        text += "**Warning:** this group is small, so the estimate is not reliable.\n\n"
    text += "**Most common diagnoses**\n" + lines(facts["top_diagnoses"])
    text += "\n\n**Most injured body parts**\n" + lines(facts["top_body_parts"])
    text += "\n\n**Products in this group**\n" + lines(facts["top_products"])
    return text


def check_case_numbers(answer, evidence):
    """Case numbers in the answer that are not in the evidence (made-up numbers)."""
    cited = set(re.findall(r"\[(\d{6,12})\]", answer))
    return cited - set(evidence["case_number"].astype(str))


def answer_question(question, assistant, cases, documents, top_k=5, use_gemini=True):
    """Answer one question. Returns a dictionary that the app can show."""
    result = {"status": "ok", "answer": "", "facts": None, "tips": None, "evidence": None, "written_by": "", "note": ""}
    not_enough = {**result, "status": "insufficient",
                  "answer": "There is not enough evidence in the NEISS cases to answer this question. "
                            "Please name a consumer product, an age group or a type of injury."}
    filters = understand_question(question)
    if not ("product" in filters or "injury" in filters or re.search(SAFETY_WORDS, question.lower())):
        return not_enough
    selected = filter_cases(cases, filters)
    if selected.empty:
        return not_enough
    evidence = retrieve(question, assistant, documents, selected["case_number"] if filters else None, top_k)
    if evidence.empty and len(selected) > 0:
        result["note"] = "No example narrative is in the search index for this small group."
    elif not filters and evidence["similarity"].max() < MIN_SIMILARITY:
        return not_enough

    if not filters:
        result["note"] = "The question names no known product, so the numbers describe all products. Look at the example cases for details."
    facts = get_facts(selected, filters)
    result.update(facts=facts, evidence=evidence, tips={"group": facts["main_product_group"], "actions": SAFETY_TIPS[facts["main_product_group"]]},
                  answer=write_simple_answer(facts), written_by="Calculated from NEISS data (no language model)")

    if use_gemini and gemini_available() and len(evidence):
        case_text = "\n".join(f"[{row.case_number}] ({row.year}, {row.disposition_name}) {row.narrative[:400]}" for row in evidence.itertuples())
        prompt = (RAG_FOLDER / "prompts" / "rag_answer.txt").read_text(encoding="utf-8")
        prompt = prompt.replace("{question}", question).replace("{facts}", json.dumps(facts)).replace("{cases}", case_text)
        try:
            answer = ask_gemini(prompt)
            if answer and not check_case_numbers(answer, evidence):
                result.update(answer=answer, written_by="Written by Gemini from the facts and cases")
            else:
                result["note"] = "The Gemini answer was not used, because it was empty or had unknown case numbers."
        except Exception as error:           # for example no internet or the free limit is reached
            result["note"] = f"Gemini did not answer ({type(error).__name__}). The calculated answer is shown."
    return result


def hazard_summary(product_group, cases, documents, use_gemini=True):
    """Short hazard summary of one product group."""
    filters = {"product_group": product_group}
    selected = filter_cases(cases, filters)
    facts = get_facts(selected, filters)
    examples = documents[(documents["product_group"] == product_group) & (documents["admitted"] == 1)].sort_values("treatment_date", ascending=False).head(3)
    summary = {"facts": facts, "tips": SAFETY_TIPS[product_group], "examples": examples, "text": None, "note": ""}
    if use_gemini and gemini_available():
        prompt = (RAG_FOLDER / "prompts" / "hazard_summary.txt").read_text(encoding="utf-8")
        try:
            summary["text"] = ask_gemini(prompt.replace("{facts}", json.dumps(facts)).replace("{tips}", json.dumps(summary["tips"])))
        except Exception as error:
            summary["note"] = f"Gemini did not answer ({type(error).__name__}). The calculated summary is shown."
    return summary
