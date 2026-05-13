from typing import Any, Literal
from pydantic import BaseModel, Field


class DemoRequest(BaseModel):
    question: str = Field(default="What are the biggest operational issues this hour?")
    timeframe: Literal["hourly", "daily"] = "hourly"


class AgentStep(BaseModel):
    agent: str
    status: str
    latency_ms: float
    input_summary: str
    output_summary: str
    facts_count: int = 0
    warnings: list[str] = []


class DemoResponse(BaseModel):
    question: str
    timeframe: str
    answer: str
    facts: dict[str, Any]
    agent_steps: list[AgentStep]
    architecture_message: str
