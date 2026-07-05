from typing import List

from agents import llm_client
from agents.report_agent import SECTION_SEPARATOR
from rag import retrieval
from schemas.chat import ChatAnswer, ChatMessage

OVERALL_ASSESSMENT_HEADING = "## Overall Assessment"

CHAT_PROMPT_TEMPLATE = """You are answering a reader's follow-up question about a research paper that has \
already been analyzed by a reviewer-style skepticism pipeline.

Ground your answer only in the material below - do not invent facts, claims, or evidence that are not present here.

Relevant excerpts retrieved from the paper:
{chunks_block}

The report's overall critical assessment of this paper (the actual skepticism critique):
{overall_assessment}

Conversation so far:
{history_block}

Question: {question}

Answer concisely and directly, citing specifics from the excerpts or assessment above where relevant.
"""


class ChatbotAgent:
    """Answers follow-up questions about an already-analyzed paper.

    Not part of the LangGraph pipeline - a standalone, on-demand agent
    invoked directly by the API layer, same as pipeline agents relate to
    orchestrator/nodes.py, just without a graph edge.
    """

    def answer_question(
        self, paper_id: str, question: str, final_report: str, chat_history: List[ChatMessage]
    ) -> ChatAnswer:
        chunks = retrieval.retrieve_relevant_chunks(paper_id, question)
        overall_assessment = self._extract_overall_assessment(final_report)

        prompt = CHAT_PROMPT_TEMPLATE.format(
            chunks_block=self._chunks_block(chunks),
            overall_assessment=overall_assessment,
            history_block=self._history_block(chat_history),
            question=question,
        )
        answer = llm_client.generate(prompt).strip()
        return ChatAnswer(answer=answer, sources=[c["text"] for c in chunks])

    @staticmethod
    def _extract_overall_assessment(final_report: str) -> str:
        # Match on the heading rather than assuming it's positionally last,
        # so this stays robust if report_agent's section order ever changes.
        for section in final_report.split(SECTION_SEPARATOR):
            if section.strip().startswith(OVERALL_ASSESSMENT_HEADING):
                return section.strip()
        return "No overall assessment available."

    @staticmethod
    def _chunks_block(chunks: List[dict]) -> str:
        if not chunks:
            return "None retrieved."
        return "\n".join(f"- ({c['section']}): {c['text']}" for c in chunks)

    @staticmethod
    def _history_block(chat_history: List[ChatMessage]) -> str:
        if not chat_history:
            return "(no prior messages)"
        return "\n".join(f"{m.role}: {m.content}" for m in chat_history)
