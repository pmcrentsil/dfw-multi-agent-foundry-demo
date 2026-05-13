from __future__ import annotations

from app.agents.domain_agents import IncidentAgent, OCRReviewAgent, PassengerAgent, TrafficAgent
from app.agents.ingestion_agent import IngestionAgent
from app.agents.normalization_agent import NormalizationAgent
from app.agents.ocr_agent import OCRAgent
from app.agents.report_agent import ReportAgent
from app.agents.rules_agent import RulesAgent
from app.services.observability import ObservabilityRecorder


class MultiAgentOrchestrator:
    """Runs the proposed DFW multi agent architecture."""

    def __init__(self) -> None:
        self.ingestion_agent = IngestionAgent()
        self.ocr_agent = OCRAgent()
        self.normalization_agent = NormalizationAgent()
        self.rules_agent = RulesAgent()
        self.traffic_agent = TrafficAgent()
        self.passenger_agent = PassengerAgent()
        self.incident_agent = IncidentAgent()
        self.ocr_review_agent = OCRReviewAgent()
        self.report_agent = ReportAgent()

    def run(self, question: str, timeframe: str) -> dict:
        recorder = ObservabilityRecorder()

        raw_payload = self.ingestion_agent.run(recorder)
        ocr_facts = self.ocr_agent.run(raw_payload, recorder)
        normalized = self.normalization_agent.run(raw_payload, ocr_facts, recorder)
        facts = self.rules_agent.run(normalized, recorder)

        selected_facts = {}
        selected_facts.update(self.traffic_agent.run(facts, recorder))
        selected_facts.update(self.passenger_agent.run(facts, recorder))
        selected_facts.update(self.incident_agent.run(facts, recorder))
        selected_facts.update(self.ocr_review_agent.run(facts, recorder))
        selected_facts["forecast"] = facts.get("forecast", [])[:3]
        selected_facts["volume"] = facts.get("volume", [])[:3]

        answer = self.report_agent.run(question, selected_facts, recorder)
        recorder.save()

        return {
            "question": question,
            "timeframe": timeframe,
            "answer": answer,
            "facts": selected_facts,
            "agent_steps": recorder.to_dict()["steps"],
            "architecture_message": (
                "Raw JSON and OCR inputs are converted into structured facts first. "
                "Specialized agents review those facts. "
                "The Foundry Report Agent receives only facts, not raw text summaries."
            ),
        }
