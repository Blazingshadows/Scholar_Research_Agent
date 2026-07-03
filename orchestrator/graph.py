from langgraph.graph import END, START, StateGraph

from memory import report_cache
from orchestrator.nodes import (
    claim_agent_node,
    evidence_agent_node,
    memory_read_node,
    memory_write_node,
    report_agent_node,
    skeptic_agent_node,
)
from schemas.working_memory import WorkingMemory


def build_graph():
    graph = StateGraph(WorkingMemory)

    graph.add_node("claim_agent", claim_agent_node)
    graph.add_node("evidence_agent", evidence_agent_node)
    graph.add_node("memory_read", memory_read_node)
    graph.add_node("skeptic_agent", skeptic_agent_node)
    graph.add_node("report_agent", report_agent_node)
    graph.add_node("memory_write", memory_write_node)

    graph.add_edge(START, "claim_agent")
    graph.add_edge("claim_agent", "evidence_agent")
    graph.add_edge("evidence_agent", "memory_read")
    graph.add_edge("memory_read", "skeptic_agent")
    graph.add_edge("skeptic_agent", "report_agent")
    graph.add_edge("report_agent", "memory_write")
    graph.add_edge("memory_write", END)

    return graph.compile()


def run_pipeline(paper_metadata: dict, sections: dict) -> WorkingMemory:
    """Runs the full Claim -> Evidence -> Memory -> Skeptic -> Report pipeline.

    Skips the pipeline entirely and returns a cached result if paper_id has
    already been fully analyzed - paper_id should be a content hash so
    re-uploads of the same paper resolve to the same cache entry.
    """
    paper_id = paper_metadata.get("paper_id")
    if paper_id:
        cached = report_cache.get_cached_result(paper_id)
        if cached is not None:
            return cached

    compiled = build_graph()
    initial_state = WorkingMemory(paper_metadata=paper_metadata, sections=sections)
    result = compiled.invoke(initial_state)
    working_memory = WorkingMemory(**result)

    if paper_id:
        report_cache.store_result(paper_id, working_memory)

    return working_memory
