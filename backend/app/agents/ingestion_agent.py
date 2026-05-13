from __future__ import annotations

from time import perf_counter
import json

from app.config import SAMPLE_JSON_PATH
from app.services.observability import ObservabilityRecorder


class IngestionAgent:
    """Loads the latest DFW JSON payload."""

    name = "Ingestion Agent"

    def run(self, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        payload = json.loads(SAMPLE_JSON_PATH.read_text(encoding="utf-8"))
        services = payload.get("services", {})
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Load latest raw DFW JSON payload.",
            output_summary=f"Loaded payload with {len(services)} service groups.",
            facts_count=len(services),
        )
        return payload
