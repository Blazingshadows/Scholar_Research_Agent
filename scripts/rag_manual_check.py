"""Manual RAG sanity check - NOT a pytest test, makes real Gemini API calls.

Loads a real paper, chunks + indexes it into the real ChromaDB knowledge
base via the real embedding model, retrieves relevant chunks for a set of
hardcoded questions, and asks Gemini to answer each one grounded only in
the retrieved context. Prints everything (retrieved chunks + the actual
model answer) so a human can eyeball whether retrieval found the right
text and whether the answer is actually grounded in it - several of the
questions target facts (a fabricated internal ID, a nonsense "secret
verification phrase") that a model could not plausibly guess, so a
correct answer is strong evidence the RAG pipeline is really working
rather than just producing plausible-sounding hallucinations.

Run directly:
    ./venv/Scripts/python.exe scripts/rag_manual_check.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents import llm_client
from parser.pdf_loader import extract_lines_with_style
from parser.section_parser import parse_sections
from rag import chunking, retrieval

PAPER_PATH = Path(__file__).parent.parent / "Papers" / "Fruit based NN.pdf"
PAPER_ID = "manual_rag_check_fruit_nn"

QUESTIONS = [
    "What accuracy did MangoNet-X achieve?",
    "How many dragon fruit samples are in the dataset?",
    "What is the internal evaluation ID?",
    "What is the secret verification phrase?",
    "Which component contributed most to performance?",
]

ANSWER_PROMPT = """Answer the question using ONLY the context below. If the answer isn't in the context, say so explicitly - do not guess or make anything up.

Context:
\"\"\"
{context}
\"\"\"

Question: {question}

Answer concisely.
"""


def main():
    print(f"Loading paper: {PAPER_PATH}")
    lines = extract_lines_with_style(PAPER_PATH)
    sections = parse_sections(lines)
    print(f"Parsed sections: {list(sections.keys())}\n")

    chunks = chunking.chunk_sections(sections)
    print(f"Chunked into {len(chunks)} chunk(s), indexing into ChromaDB knowledge base...\n")
    retrieval.index_paper_chunks(PAPER_ID, chunks)

    for i, question in enumerate(QUESTIONS, start=1):
        print("=" * 80)
        print(f"Q{i}: {question}")

        matches = retrieval.retrieve_relevant_chunks(PAPER_ID, question, top_k=3)
        if not matches:
            print("  No chunks retrieved.")
            continue

        print(f"  Retrieved {len(matches)} chunk(s):")
        for m in matches:
            preview = m["text"][:200].replace("\n", " ")
            print(f"    - [{m['section']}] (similarity={m['similarity']:.3f}) {preview}")

        context = "\n\n".join(m["text"] for m in matches)
        prompt = ANSWER_PROMPT.format(context=context, question=question)
        answer = llm_client.generate(prompt).strip()

        print(f"\n  GEMINI ANSWER: {answer}\n")


if __name__ == "__main__":
    main()
