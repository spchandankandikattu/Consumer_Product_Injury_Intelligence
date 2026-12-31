"""Page 6: chat with the RAG safety assistant."""
import streamlit as st

from components.ui import page_header
from utils.data import load_cases, load_documents
from utils.models import load_rag

page_header("Safety assistant", "Ask a question in English. Every answer shows national estimates and real case numbers.")
cases, documents = load_cases(), load_documents()
rag, assistant = load_rag()

if rag.gemini_available():
    st.success("A Gemini key was found. The language model writes the answers from the facts and cases.", icon=":material/check_circle:")
else:
    st.info("No Gemini API key was found. The assistant still works: it calculates the facts and searches example cases. "
            "Add a key to the .env file to get answers written by a language model.", icon=":material/info:")

QUESTIONS = ["What injuries do e-scooters cause in teenagers?",
             "What patterns appear in ladder-related injuries among older adults?",
             "What injuries are associated with bicycles among teenagers?",
             "Which burns happen with stoves?"]


def show_answer(result):
    """Show facts, tips and example cases in separate parts."""
    if result["status"] != "ok":
        st.warning(result["answer"])
        return
    st.markdown('<span class="fact-title">National estimates from all NEISS cases</span>', unsafe_allow_html=True)
    st.markdown(result["answer"])
    st.caption(" ".join([result["written_by"] + ".", result["note"]]))

    st.markdown('<span class="advice-title">General safety tips, not taken from the cases</span>', unsafe_allow_html=True)
    st.markdown("\n".join(f"- {action}" for action in result["tips"]["actions"]))
    st.caption("NEISS cases describe what happened. They do not prove that a product has a defect or caused the injury.")

    evidence = result["evidence"]
    with st.expander("Example cases: " + ", ".join(f"{row.case_number} ({row.year})" for row in evidence.itertuples())):
        st.caption("These cases are only examples. The numbers above come from all matching cases.")
        for row in evidence.itertuples():
            text = row.narrative if len(row.narrative) <= 300 else row.narrative[:300] + "..."
            st.markdown(f"**Case {row.case_number}** | {row.treatment_date:%d %b %Y} | {row.product_name} | age {row.age_group} | {row.disposition_name} | "
                        f"similarity {row.similarity:.2f}")
            st.text(text)


# the chat history is a list of question and answer pairs
if "chat" not in st.session_state:
    st.session_state["chat"] = []

selected = st.pills("Example questions", QUESTIONS, key="question_pill")
typed = st.chat_input("Ask about a product, an age group or a type of injury")
last_pill = st.session_state.get("last_pill")
question = typed or (selected if selected != last_pill else None)
st.session_state["last_pill"] = selected

if question:
    with st.spinner(f"Searching {len(cases):,} cases..."):
        st.session_state["chat"].append((question, rag.answer_question(question, assistant, cases, documents)))

for old_question, old_result in st.session_state["chat"]:
    with st.chat_message("user"):
        st.write(old_question)
    with st.chat_message("assistant"):
        show_answer(old_result)

if st.session_state["chat"] and st.button("Clear the chat", icon=":material/delete:"):
    st.session_state["chat"] = []
    st.rerun()
