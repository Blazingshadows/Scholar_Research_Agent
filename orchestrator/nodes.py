import re

from agents.claim_agent import ClaimAgent
from agents.evidence_agent import EvidenceAgent
from agents.memory_agent import MemoryAgent
from agents.report_agent import ReportAgent
from agents.skeptic_agent import SkepticAgent
from schemas.analysis_record import AnalysisRecord
from schemas.working_memory import WorkingMemory


def claim_agent_node(state: WorkingMemory) -> dict:
    claims = ClaimAgent().extract_claims(state.sections)
    return {"claims": claims}


def evidence_agent_node(state: WorkingMemory) -> dict:
    paper_id = state.paper_metadata.get("paper_id", "unknown_paper")
    evidence = EvidenceAgent().map_evidence(paper_id, state.sections, state.claims)
    return {"evidence": evidence}


def memory_read_node(state: WorkingMemory) -> dict:
    """Retrieves similar papers for Skeptic Agent context.

    This runs before limitations/questions exist (Memory Agent sits before
    Skeptic Agent in the pipeline), so it only uses paper_metadata and claims.
    """
    similar_papers = MemoryAgent().retrieve_similar_papers(state.paper_metadata, state.claims)
    return {"similar_papers": similar_papers}


def skeptic_agent_node(state: WorkingMemory) -> dict:
    limitations, questions = SkepticAgent().analyze(state.claims, state.evidence, state.similar_papers)
    return {"limitations": limitations, "questions": questions}


def report_agent_node(state: WorkingMemory) -> dict:
    report = ReportAgent().generate_report(
        state.paper_metadata,
        state.claims,
        state.evidence,
        state.limitations,
        state.questions,
        state.similar_papers,
    )
    return {"final_report": report}


def memory_write_node(state: WorkingMemory) -> dict:
    """Persists the completed analysis to long-term memory.

    Runs after Report Agent, once limitations/questions/summary all exist -
    this is the other half of Memory Agent's responsibilities that can't
    run at the earlier memory_read_node point in the pipeline.
    """
    paper_id = state.paper_metadata.get("paper_id", "unknown_paper")
    title = state.paper_metadata.get("title", "Untitled Paper")
    record = AnalysisRecord(
        paper_id=paper_id,
        title=title,
        summary=_extract_executive_summary(state.final_report),
        claims=state.claims,
        limitations=state.limitations,
        questions=state.questions,
    )
    MemoryAgent().store_analysis(record)
    return {}


def _extract_executive_summary(report: str) -> str:
    match = re.search(r"## Executive Summary\n\n(.*?)(?=\n\n---\n\n|\Z)", report, re.DOTALL)
    return match.group(1).strip() if match else ""
