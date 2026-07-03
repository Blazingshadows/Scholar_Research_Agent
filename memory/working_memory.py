from typing import Optional

from schemas.working_memory import WorkingMemory


class WorkingMemoryStore:
    """Lifecycle manager for a single analysis run's Working Memory.

    Working Memory is created at analysis start and destroyed once the
    analysis completes; it is the only channel agents use to communicate.
    """

    def __init__(self):
        self._memory: Optional[WorkingMemory] = None

    def create(self, paper_metadata: Optional[dict] = None, sections: Optional[dict] = None) -> WorkingMemory:
        self._memory = WorkingMemory(
            paper_metadata=paper_metadata or {},
            sections=sections or {},
        )
        return self._memory

    def get(self) -> WorkingMemory:
        if self._memory is None:
            raise RuntimeError("Working memory has not been created for this analysis.")
        return self._memory

    def destroy(self) -> None:
        self._memory = None
