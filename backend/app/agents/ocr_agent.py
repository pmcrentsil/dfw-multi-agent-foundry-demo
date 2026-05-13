from __future__ import annotations

from pathlib import Path
from time import perf_counter
import re

from app.config import SAMPLE_OCR_IMAGE_PATH, SAMPLE_OCR_PDF_PATH, SAMPLE_OCR_TEXT_PATH
from app.services.doc_intelligence import DocumentIntelligenceService
from app.services.observability import ObservabilityRecorder


class OCRAgent:
    """Runs Azure Document Intelligence and converts extracted text into facts.

    If Document Intelligence is not configured or a PDF/image is not present,
    the agent uses a local text fallback so the demo can still show the OCR flow.
    """

    name = "OCR Agent"

    def __init__(self) -> None:
        self.doc_service = DocumentIntelligenceService()

    def run(self, raw_payload: dict, recorder: ObservabilityRecorder) -> list[dict]:
        start = perf_counter()
        warnings: list[str] = []
        facts: list[dict] = []

        document_path = self._select_document_path()

        if document_path and self.doc_service.is_configured:
            try:
                extracted = self.doc_service.analyze_document(document_path)
                facts = self._extract_operational_facts(extracted["text"], source="document_intelligence")
                facts.append(
                    {
                        "type": "ocr_metadata",
                        "source": "document_intelligence",
                        "pages": extracted["pages"],
                        "lines_extracted": len(extracted["lines"]),
                        "tables_extracted": len(extracted["tables"]),
                    }
                )
                recorder.record(
                    agent=self.name,
                    start_time=start,
                    input_summary=f"Analyze {document_path.name} with Azure Document Intelligence prebuilt-layout.",
                    output_summary=f"Extracted {len(facts)} OCR facts from document.",
                    facts_count=len(facts),
                    warnings=warnings,
                )
                return facts
            except Exception as exc:
                warnings.append(f"Document Intelligence call failed: {exc}")

        if SAMPLE_OCR_TEXT_PATH.exists():
            text = SAMPLE_OCR_TEXT_PATH.read_text(encoding="utf-8")
            facts = self._extract_operational_facts(text, source="local_fallback_text")
            facts.append(
                {
                    "type": "ocr_metadata",
                    "source": "local_fallback_text",
                    "pages": 0,
                    "lines_extracted": len(text.splitlines()),
                    "tables_extracted": 0,
                }
            )
            if not self.doc_service.is_configured:
                warnings.append("Document Intelligence not configured. Used local fallback OCR text.")
            elif not document_path:
                warnings.append("No PDF or image found. Used local fallback OCR text.")

            recorder.record(
                agent=self.name,
                start_time=start,
                input_summary="Run OCR stage using Document Intelligence when available.",
                output_summary=f"Created {len(facts)} OCR facts from fallback text.",
                facts_count=len(facts),
                warnings=warnings,
            )
            return facts

        warnings.append("No OCR document or fallback text found.")
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Run OCR stage.",
            output_summary="No OCR facts created.",
            facts_count=0,
            warnings=warnings,
        )
        return []

    def _select_document_path(self) -> Path | None:
        if SAMPLE_OCR_PDF_PATH.exists():
            return SAMPLE_OCR_PDF_PATH
        if SAMPLE_OCR_IMAGE_PATH.exists():
            return SAMPLE_OCR_IMAGE_PATH
        return None

    def _extract_operational_facts(self, text: str, source: str) -> list[dict]:
        facts: list[dict] = []
        text_lines = [line.strip() for line in text.splitlines() if line.strip()]

        wait_pattern = re.compile(r"terminal\s+([A-E])\s+wait\s+time\s+(\d+)\s+minutes", re.IGNORECASE)

        for line in text_lines:
            wait_match = wait_pattern.search(line)
            if wait_match:
                terminal = wait_match.group(1).upper()
                wait_minutes = int(wait_match.group(2))
                facts.append(
                    {
                        "type": "tsa_wait_time",
                        "source": source,
                        "terminal": terminal,
                        "wait_minutes": wait_minutes,
                        "severity": "high" if wait_minutes >= 20 else "moderate",
                        "evidence": line,
                    }
                )

            lower_line = line.lower()
            if "incident" in lower_line or "delay" in lower_line:
                facts.append(
                    {
                        "type": "document_signal",
                        "source": source,
                        "issue": "operational delay or incident mentioned in OCR text",
                        "severity": "moderate",
                        "evidence": line,
                    }
                )

        return facts
