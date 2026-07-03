import httpx
import streamlit as st

import config

st.set_page_config(page_title="AI Research Paper Skeptic Agent", layout="wide")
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
