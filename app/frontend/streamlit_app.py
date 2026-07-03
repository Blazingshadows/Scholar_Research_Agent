import httpx
import streamlit as st

import config

st.set_page_config(page_title="AI Research Paper Skeptic Agent", layout="wide")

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
    }
    [data-testid="stMarkdownContainer"] tr:nth-child(even), .stMarkdown tr:nth-child(even) {
        background-color: #f7fafc;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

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
                data = response.json()

                st.markdown(data["final_report"])

                similar_papers = data.get("similar_papers", [])
                with st.expander(f"Similar Papers Found ({len(similar_papers)})"):
                    if similar_papers:
                        for paper in similar_papers:
                            st.write(f"- **{paper['title']}** (similarity: {paper['similarity_score']:.2f})")
                    else:
                        st.write("No similar papers found in long-term memory yet.")

                with st.expander("Raw Analysis Data (JSON)"):
                    st.json(data)
