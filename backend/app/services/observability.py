from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from time import perf_counter
from typing import Any
import json
import uuid

from app.config import TRACE_DIR


@dataclass
class TraceStep:
    agent: str
    status: str
    latency_ms: float
    input_summary: str
    output_summary: str
    facts_count: int
    warnings: list[str]


class ObservabilityRecorder:
    """Records each agent step for local Foundry style observability."""

    def __init__(self) -> None:
        self.run_id = str(uuid.uuid4())
        self.steps: list[TraceStep] = []

    def record(
        self,
        agent: str,
        start_time: float,
        input_summary: str,
        output_summary: str,
        facts_count: int = 0,
        warnings: list[str] | None = None,
        status: str = "success",
    ) -> None:
        self.steps.append(
            TraceStep(
                agent=agent,
                status=status,
                latency_ms=round((perf_counter() - start_time) * 1000, 2),
                input_summary=input_summary,
                output_summary=output_summary,
                facts_count=facts_count,
                warnings=warnings or [],
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "steps": [asdict(step) for step in self.steps],
        }

    def save(self) -> Path:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        path = TRACE_DIR / f"{self.run_id}.json"
        payload = self.to_dict()
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        (TRACE_DIR / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path


def latest_trace() -> dict[str, Any]:
    path = TRACE_DIR / "latest.json"
    if not path.exists():
        return {"message": "No trace recorded yet."}
    return json.loads(path.read_text(encoding="utf-8"))
