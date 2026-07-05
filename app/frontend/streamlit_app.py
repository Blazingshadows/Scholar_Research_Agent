import httpx
import streamlit as st

import config
from agents.report_agent import SECTION_SEPARATOR
from app.frontend.report_pdf import markdown_to_pdf_bytes

st.set_page_config(page_title="AI Research Paper Skeptic Agent", layout="wide")

# Table/heading colors are defined for both light and dark mode explicitly -
# relying on inherited text color broke badly in dark mode: the light-mode
# zebra-stripe background (#f7fafc, near-white) combined with Streamlit dark
# theme's default white text produced invisible white-on-white table rows.
st.markdown(
    """
    <style>
    [data-testid="stMarkdownContainer"], .stMarkdown {
        font-family: Georgia, "Source Serif Pro", "Times New Roman", serif;
        font-size: 1.05rem;
        line-height: 1.7;
    }
    [data-testid="stMarkdownContainer"] h2, .stMarkdown h2 {
        margin-top: 2.5rem;
        padding: 0.5rem 1rem;
        background-color: #eef2f7;
        border-left: 6px solid #2b6cb0;
        border-radius: 4px;
        color: #1a365d;
    }
    [data-testid="stMarkdownContainer"] h3, .stMarkdown h3 {
        margin-top: 1.5rem;
        color: #2b6cb0;
        border-bottom: 2px solid #cbd5e0;
        padding-bottom: 0.25rem;
    }
    [data-testid="stMarkdownContainer"] hr, .stMarkdown hr {
        border: none;
        border-top: 2px solid #e2e8f0;
        margin: 2rem 0;
    }
    [data-testid="stMarkdownContainer"] table, .stMarkdown table {
        border-collapse: collapse;
        width: 100%;
        margin: 1rem 0;
    }
    [data-testid="stMarkdownContainer"] th, .stMarkdown th {
        background-color: #2b6cb0;
        color: white;
        padding: 0.5rem 0.75rem;
        text-align: left;
    }
    [data-testid="stMarkdownContainer"] td, .stMarkdown td {
        padding: 0.5rem 0.75rem;
        border-bottom: 1px solid #e2e8f0;
        color: #1a202c;
    }
    [data-testid="stMarkdownContainer"] tr:nth-child(even) td, .stMarkdown tr:nth-child(even) td {
        background-color: #f7fafc;
    }

    @media (prefers-color-scheme: dark) {
        [data-testid="stMarkdownContainer"] h2, .stMarkdown h2 {
            background-color: #1a365d;
            color: #eef2f7;
            border-left-color: #63b3ed;
        }
        [data-testid="stMarkdownContainer"] h3, .stMarkdown h3 {
            color: #63b3ed;
            border-bottom-color: #4a5568;
        }
        [data-testid="stMarkdownContainer"] hr, .stMarkdown hr {
            border-top-color: #4a5568;
        }
        [data-testid="stMarkdownContainer"] th, .stMarkdown th {
            background-color: #1a365d;
        }
        [data-testid="stMarkdownContainer"] td, .stMarkdown td {
            color: #e2e8f0;
            border-bottom-color: #4a5568;
        }
        [data-testid="stMarkdownContainer"] tr:nth-child(even) td, .stMarkdown tr:nth-child(even) td {
            background-color: #2d3748;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _section_title(section_markdown: str) -> str:
    first_line = section_markdown.strip().splitlines()[0] if section_markdown.strip() else ""
    return first_line.lstrip("#").strip() or "Report Section"


st.title("AI Research Paper Skeptic Agent")
st.caption("Upload a research paper PDF to get a reviewer-style skepticism report.")

uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

if uploaded_file is not None and st.button("Analyze Paper"):
    with st.spinner("Analyzing paper - this may take a minute..."):
        try:
            response = httpx.post(
                f"{config.BACKEND_URL}/analyze",
                files={"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")},
                timeout=300,
            )
        except httpx.RequestError as exc:
            st.error(f"Could not reach the backend: {exc}")
        else:
            if response.status_code != 200:
                try:
                    detail = response.json().get("detail", response.text)
                except ValueError:
                    detail = response.text
                st.error(f"Analysis failed ({response.status_code}): {detail}")
            else:
                # Stashed in session_state (not just a local variable) so the
                # report and chat thread below still render after a rerun
                # triggered by the chat form, when this button is no longer
                # the thing that was clicked.
                st.session_state.analysis_result = response.json()

if "analysis_result" in st.session_state:
    data = st.session_state.analysis_result
    report = data["final_report"]
    paper_id = data["paper_metadata"]["paper_id"]
    paper_title = data["paper_metadata"].get("title", "Skepticism Report")

    st.download_button(
        "Download Full Report as PDF",
        data=markdown_to_pdf_bytes(report, title=paper_title),
        file_name="skepticism_report.pdf",
        mime="application/pdf",
    )

    # Split into per-section expanders (collapsed by default, except
    # Executive Summary) rather than one long wall of text, since the full
    # report can run to several thousand words - the PDF download above has
    # the complete linear version for readers who want to go through it end
    # to end.
    for section_markdown in report.split(SECTION_SEPARATOR):
        title = _section_title(section_markdown)
        with st.expander(title, expanded=(title == "Executive Summary")):
            st.markdown(section_markdown)

    similar_papers = data.get("similar_papers", [])
    with st.expander(f"Similar Papers Found ({len(similar_papers)})"):
        if similar_papers:
            for paper in similar_papers:
                st.write(f"- **{paper['title']}** (similarity: {paper['similarity_score']:.2f})")
        else:
            st.write("No similar papers found in long-term memory yet.")

    with st.expander("Raw Analysis Data (JSON)"):
        st.json(data)

    if "chat_threads" not in st.session_state:
        st.session_state.chat_threads = {}
    thread = st.session_state.chat_threads.setdefault(paper_id, [])

    with st.expander("Ask about this paper"):
        for message in thread:
            st.markdown(f"**{message['role'].title()}:** {message['content']}")

        question = st.text_input("Your question", key=f"chat_question_{paper_id}")
        if st.button("Ask", key=f"chat_submit_{paper_id}") and question:
            try:
                chat_response = httpx.post(
                    f"{config.BACKEND_URL}/chat",
                    json={"paper_id": paper_id, "question": question},
                    timeout=120,
                )
            except httpx.RequestError as exc:
                st.error(f"Could not reach the backend: {exc}")
            else:
                if chat_response.status_code != 200:
                    try:
                        detail = chat_response.json().get("detail", chat_response.text)
                    except ValueError:
                        detail = chat_response.text
                    st.error(f"Chat failed ({chat_response.status_code}): {detail}")
                else:
                    answer = chat_response.json()["answer"]
                    thread.append({"role": "user", "content": question})
                    thread.append({"role": "assistant", "content": answer})
                    st.rerun()
