import hashlib

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

import config
from agents.chatbot_agent import ChatbotAgent
from agents.llm_client import LLMError
from app.backend.report_pdf import markdown_to_pdf_bytes
from memory import chat_session
from memory.report_cache import get_cached_result
from orchestrator.graph import run_pipeline
from parser.pdf_loader import extract_lines_with_style, extract_metadata
from parser.section_parser import parse_sections
from schemas.chat import ChatAnswer, ChatMessage, ChatRequest
from schemas.working_memory import WorkingMemory

app = FastAPI(title="AI Research Paper Skeptic Agent")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)
chatbot_agent = ChatbotAgent()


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


@app.post("/chat", response_model=ChatAnswer)
def chat(request: ChatRequest) -> ChatAnswer:
    cached = get_cached_result(request.paper_id)
    if cached is None:
        raise HTTPException(status_code=404, detail="Paper not yet analyzed.")

    history = chat_session.get_history(request.paper_id)
    try:
        answer = chatbot_agent.answer_question(request.paper_id, request.question, cached.final_report, history)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=f"Chat failed: {exc}") from exc

    chat_session.append_message(request.paper_id, ChatMessage(role="user", content=request.question))
    chat_session.append_message(request.paper_id, ChatMessage(role="assistant", content=answer.answer))
    return answer


@app.get("/report/{paper_id}/pdf")
def report_pdf(paper_id: str) -> Response:
    cached = get_cached_result(paper_id)
    if cached is None:
        raise HTTPException(status_code=404, detail="Paper not yet analyzed.")

    title = cached.paper_metadata.get("title") or "Skepticism Report"
    pdf_bytes = markdown_to_pdf_bytes(cached.final_report, title=title)
    return Response(content=pdf_bytes, media_type="application/pdf")
