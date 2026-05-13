from __future__ import annotations

from time import perf_counter

from app.services.observability import ObservabilityRecorder


class TrafficAgent:
    """Selects traffic evidence for the final report."""

    name = "Traffic Agent"

    def run(self, facts: dict, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        selected = facts.get("traffic", [])[:5]
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Review structured traffic facts.",
            output_summary=f"Selected {len(selected)} traffic facts.",
            facts_count=len(selected),
        )
        return {"traffic": selected}


class PassengerAgent:
    """Selects passenger and flight evidence."""

    name = "Passenger Agent"

    def run(self, facts: dict, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        passengers = facts.get("passengers", [])[:3]
        flights = facts.get("flights", [])[:3]
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Review structured passenger and flight facts.",
            output_summary="Selected top terminal volume facts.",
            facts_count=len(passengers) + len(flights),
        )
        return {"passengers": passengers, "flights": flights}


class IncidentAgent:
    """Selects incident evidence."""

    name = "Incident Agent"

    def run(self, facts: dict, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        incidents = facts.get("incidents", {})
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Review structured incident facts.",
            output_summary=f"Active incidents: {incidents.get('active_count', 0)}. Closed incidents: {incidents.get('closed_count', 0)}.",
            facts_count=1,
        )
        return {"incidents": incidents}


class OCRReviewAgent:
    """Selects OCR and Document Intelligence evidence."""

    name = "OCR Review Agent"

    def run(self, facts: dict, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        ocr = facts.get("ocr", [])
        selected = ocr[:6]
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Review OCR facts from Document Intelligence or fallback extraction.",
            output_summary=f"Selected {len(selected)} OCR facts.",
            facts_count=len(selected),
        )
        return {"ocr": selected}
