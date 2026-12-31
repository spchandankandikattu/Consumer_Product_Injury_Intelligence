# Consumer Product Injury Intelligence

Predicting hospital admission from emergency-room cases, identifying products from case narratives, and a GenAI product-safety assistant.

**S P Chandan Kandikattu** | Capstone Project 2 | PG Program in Data Science and Analytics with GenAI, Imarticus Learning, Hyderabad

## Results

| Metric | Value |
|---|---|
| Sample cases | 2,391,632 (2019 to 2025) |
| National estimate | 91.4 million emergency visits, 13.1 million per year |
| Admission rate (weighted) | 13.1% |
| Admission model (XGBoost, test data) | ROC-AUC 0.883, recall 80.9%, precision 35.3% |
| Product from text (Bidirectional GRU, test data) | Accuracy 93.6%, macro F1 0.936, 16 groups |

The hospital sample changed in 2024, and "Floors" cases doubled suddenly in April 2025, probably because of a coding change. Without floors, visits grew by 3.3% in 2025, not 9.6%.

## Folders

| Folder | Contents |
|---|---|
| `01_Data` | Cleaned data, sample and data dictionary |
| `02_Notebooks` | Cleaning, EDA, SQL, models, prompts and RAG |
| `03_Models` | Saved models and metrics |
| `04_GenAI_RAG` | Safety assistant and vector store |
| `05_SQL` | Schema, loading and analysis queries |
| `07_Streamlit_App` | Web app |
| `10_Results` | Figures, metrics and screenshots |

## Run the app (Windows, Python 3.12)

```
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r 07_Streamlit_App\requirements.txt
cd 07_Streamlit_App
streamlit run app.py
```

## Not run yet

Gemini prompts (need an API key) and DistilBERT (needs a GPU). No scores are reported for them.

## Data source

U.S. Consumer Product Safety Commission, [NEISS](https://www.cpsc.gov/Research--Statistics/NEISS-Injury-Data), 2019 to 2025. Raw files are not included; see `01_Data/raw/README.md`.

NEISS is a sample of emergency-room visits. It does not contain every injury and does not prove that a product is defective. This is a student project, not medical advice.
