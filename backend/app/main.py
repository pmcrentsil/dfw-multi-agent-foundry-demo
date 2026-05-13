from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.agents.orchestrator import MultiAgentOrchestrator
from app.models import DemoRequest, DemoResponse
from app.services.observability import latest_trace
from app.services.auth import require_user
from app.config import ENTRA_AUTH_ENABLED, ENTRA_CLIENT_ID, ENTRA_TENANT_ID

app = FastAPI(title="DFW Multi Agent Foundry Document Intelligence Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = MultiAgentOrchestrator()


@app.get("/auth/config")
def auth_config() -> dict:
    """Frontend reads this to know whether to request an Entra token."""
    return {
        "entra_auth_enabled": ENTRA_AUTH_ENABLED,
        "tenant_id": ENTRA_TENANT_ID,
        "client_id": ENTRA_CLIENT_ID,
    }



@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/demo/run", response_model=DemoResponse)
def run_demo(payload: DemoRequest, user: dict = Depends(require_user)) -> DemoResponse:
    result = orchestrator.run(question=payload.question, timeframe=payload.timeframe)
    return DemoResponse(**result)


@app.get("/observability/traces/latest")
def get_latest_trace(user: dict = Depends(require_user)) -> dict:
    return latest_trace()


@app.get("/architecture")
def architecture(user: dict = Depends(require_user)) -> dict:
    return {
        "current": [
            "Raw JSON",
            "LLM hourly text summary",
            "LLM daily summary from hourly text",
            "Chatbot answers from narrative summaries",
        ],
        "proposed": [
            "Raw JSON and Document Intelligence OCR inputs",
            "Ingestion Agent",
            "OCR Agent using Azure Document Intelligence",
            "Normalization Agent",
            "Rules Agent",
            "Traffic Passenger Incident OCR Review Agents",
            "Foundry Report Agent",
            "Foundry style observability trace",
        ],
    }


@app.get("/demo/compare")
def compare(user: dict = Depends(require_user)) -> dict:
    return {
        "current_architecture": {
            "flow": "Raw JSON to LLM text summaries to chatbot answer",
            "risk": "The model interprets raw data and narrative summaries, which can create unsupported conclusions.",
        },
        "proposed_architecture": {
            "flow": "Raw JSON plus OCR documents to agents to rules to facts to Foundry answer",
            "benefit": "The model explains verified structured facts. Document Intelligence converts documents into facts before reporting.",
        },
    }
