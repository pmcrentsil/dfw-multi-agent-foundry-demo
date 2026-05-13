from __future__ import annotations

from time import perf_counter

from app.services.foundry_client import FoundryClient
from app.services.observability import ObservabilityRecorder


class ReportAgent:
    """Creates the final answer from selected facts only."""

    name = "Foundry Report Agent"

    def __init__(self) -> None:
        self.client = FoundryClient()

    def run(self, question: str, selected_facts: dict, recorder: ObservabilityRecorder) -> str:
        start = perf_counter()
        answer = self.client.generate(question=question, facts=selected_facts)
        warnings = []
        if not self.client.is_configured():
            warnings.append("Foundry or Azure OpenAI credentials are not configured. Used local grounded response composer.")
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Send selected structured facts only to the response layer.",
            output_summary="Generated grounded operational answer.",
            facts_count=sum(len(v) for v in selected_facts.values() if isinstance(v, list)),
            warnings=warnings,
        )
        return answer
