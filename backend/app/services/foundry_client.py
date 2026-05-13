from __future__ import annotations

from typing import Any
import json
import httpx

from app.config import (
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_DEPLOYMENT,
    AZURE_OPENAI_ENDPOINT,
)


class FoundryClient:
    """Final response client.

    The demo uses Azure OpenAI style calls for Foundry model deployments.
    If credentials are not configured, the app still runs with a local
    deterministic response generator.
    """

    def is_configured(self) -> bool:
        return bool(AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT)

    def generate(self, question: str, facts: dict[str, Any]) -> str:
        if self.is_configured():
            try:
                return self._call_azure_openai(question, facts)
            except Exception as exc:
                return self._local_answer(question, facts, warning=str(exc))
        return self._local_answer(question, facts)

    def _call_azure_openai(self, question: str, facts: dict[str, Any]) -> str:
        url = (
            f"{AZURE_OPENAI_ENDPOINT.rstrip('/')}/openai/deployments/"
            f"{AZURE_OPENAI_DEPLOYMENT}/chat/completions?api-version={AZURE_OPENAI_API_VERSION}"
        )
        headers = {
            "Content-Type": "application/json",
            "api-key": AZURE_OPENAI_API_KEY,
        }
        payload = {
            "temperature": 0.1,
            "max_tokens": 850,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an airport operations reporting assistant. "
                        "Use only the structured facts provided. "
                        "Do not guess. If data is missing, say it is unavailable. "
                        "Keep the response direct, operational, and evidence based."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\nStructured facts:\n{json.dumps(facts, indent=2)}",
                },
            ],
        }
        with httpx.Client(timeout=45.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
        return body["choices"][0]["message"]["content"].strip()

    def _local_answer(self, question: str, facts: dict[str, Any], warning: str | None = None) -> str:
        lines = [f"Question: {question}", ""]
        traffic = facts.get("traffic", [])
        passengers = facts.get("passengers", [])
        flights = facts.get("flights", [])
        incidents = facts.get("incidents", {})
        ocr = facts.get("ocr", [])
        volume = facts.get("volume", [])

        if traffic:
            top = traffic[0]
            lines.append(
                f"The top traffic issue is {top['segment']}. It showed {top.get('delay_percent')} percent delay versus historic travel time and severity {top.get('severity')}."
            )
        else:
            lines.append("No traffic segment was flagged by the rules layer.")

        if passengers:
            top = passengers[0]
            lines.append(
                f"The busiest passenger terminal signal is Terminal {top['terminal']} with {top['total_passengers']} passengers in the available data."
            )

        if flights:
            top = flights[0]
            lines.append(
                f"The busiest AAOD flight terminal signal is Terminal {top['terminal']} with {top['total_passengers']} passenger volume."
            )

        lines.append(
            f"Incidents show {incidents.get('active_count', 0)} active incidents and {incidents.get('closed_count', 0)} closed incidents."
        )

        if ocr:
            for item in ocr[:3]:
                if item.get("type") == "tsa_wait_time":
                    lines.append(
                        f"Document Intelligence OCR extracted Terminal {item.get('terminal')} wait time at {item.get('wait_minutes')} minutes with severity {item.get('severity')}."
                    )
                elif item.get("type") == "document_signal":
                    lines.append(
                        f"OCR document signal: {item.get('issue')} with severity {item.get('severity')}."
                    )

        if volume:
            for item in volume[:2]:
                lines.append(f"Volume note: {item.get('message')}")

        if warning:
            lines.append("")
            lines.append(f"Model call warning: {warning}")

        lines.append("")
        lines.append("This response was generated from structured facts, not text summaries.")
        return "\n".join(lines)
