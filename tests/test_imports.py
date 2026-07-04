import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_import_config():
    import config


def test_import_schemas_package():
    import schemas


def test_import_agents_package():
    import agents


def test_import_agents_claim():
    from agents.claim_agent import ClaimAgent


def test_import_agents_evidence():
    from agents.evidence_agent import EvidenceAgent


def test_import_agents_memory():
    from agents.memory_agent import MemoryAgent


def test_import_agents_skeptic():
    from agents.skeptic_agent import SkepticAgent


def test_import_agents_report():
    from agents.report_agent import ReportAgent


def test_import_orchestrator_package():
    import orchestrator


def test_import_orchestrator_graph():
    import orchestrator.graph


def test_import_orchestrator_nodes():
    import orchestrator.nodes


def test_import_rag_package():
    import rag


def test_import_rag_chunking():
    import rag.chunking


def test_import_rag_embeddings():
    import rag.embeddings


def test_import_rag_retrieval():
    import rag.retrieval


def test_import_memory_package():
    import memory


def test_import_memory_working():
    import memory.working_memory


def test_import_memory_longterm():
    import memory.long_term_memory


def test_import_parser_package():
    import parser


def test_import_parser_loader():
    import parser.pdf_loader


def test_import_parser_section():
    import parser.section_parser


def test_import_schemas_modules():
    import schemas.analysis_record
    import schemas.claim
    import schemas.enums
    import schemas.evidence
    import schemas.limitation
    import schemas.question
    import schemas.similar_paper
    import schemas.working_memory
