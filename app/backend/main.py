import hashlib

from fastapi import FastAPI, File, HTTPException, UploadFile

from orchestrator.graph import run_pipeline
from parser.pdf_loader import extract_lines_with_style, extract_metadata
from parser.section_parser import parse_sections
from schemas.working_memory import WorkingMemory

app = FastAPI(title="AI Research Paper Skeptic Agent")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/analyze", response_model=WorkingMemory)
async def analyze_paper(file: UploadFile = File(...)) -> WorkingMemory:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        lines = extract_lines_with_style(pdf_bytes)
        metadata = extract_metadata(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read PDF: {exc}") from exc

    sections = parse_sections(lines)
    if not sections:
        raise HTTPException(status_code=422, detail="No recognizable sections found in this PDF.")

    paper_metadata = {
        **metadata,
        # Content hash (not a random id) so re-uploading the same paper
        # resolves to the same cache entry in orchestrator.run_pipeline.
        "paper_id": hashlib.sha256(pdf_bytes).hexdigest(),
        "title": metadata.get("title") or file.filename or "Untitled Paper",
    }

    try:
        return run_pipeline(paper_metadata, sections)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Analysis pipeline failed: {exc}") from exc
