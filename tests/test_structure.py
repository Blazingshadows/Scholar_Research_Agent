from pathlib import Path

ROOT = Path(__file__).parent.parent

REQUIRED_DIRS = [
    "agents",
    "orchestrator",
    "rag",
    "memory",
    "schemas",
    "parser",
    "app",
    "app/frontend",
    "app/backend",
    "tests",
]

REQUIRED_FILES = [
    "requirements.txt",
    "config.py",
    "agents/__init__.py",
    "agents/claim_agent.py",
    "agents/evidence_agent.py",
    "agents/memory_agent.py",
    "agents/skeptic_agent.py",
    "agents/report_agent.py",
    "orchestrator/__init__.py",
    "orchestrator/graph.py",
    "orchestrator/nodes.py",
    "rag/__init__.py",
    "rag/chunking.py",
    "rag/embeddings.py",
    "rag/retrieval.py",
    "memory/__init__.py",
    "memory/working_memory.py",
    "memory/long_term_memory.py",
    "schemas/__init__.py",
    "schemas/enums.py",
    "schemas/claim.py",
    "schemas/evidence.py",
    "schemas/limitation.py",
    "schemas/question.py",
    "schemas/similar_paper.py",
    "schemas/analysis_record.py",
    "schemas/working_memory.py",
    "parser/__init__.py",
    "parser/pdf_loader.py",
    "parser/section_parser.py",
    "app/__init__.py",
    "app/frontend/__init__.py",
    "app/frontend/streamlit_app.py",
    "app/backend/__init__.py",
    "app/backend/main.py",
]


def test_required_directories_exist():
    for d in REQUIRED_DIRS:
        path = ROOT / d
        assert path.is_dir(), f"Missing directory: {d}"


def test_required_files_exist():
    for f in REQUIRED_FILES:
        path = ROOT / f
        assert path.is_file(), f"Missing file: {f}"
