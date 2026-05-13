from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLE_JSON_PATH = BASE_DIR / "sample_data" / "DFW_json_data_Example.json"
SAMPLE_OCR_PDF_PATH = BASE_DIR / "sample_data" / "sample_tsa_report.pdf"
SAMPLE_OCR_IMAGE_PATH = BASE_DIR / "sample_data" / "sample_tsa_report.png"
SAMPLE_OCR_TEXT_PATH = BASE_DIR / "sample_data" / "sample_tsa_report.txt"
TRACE_DIR = BASE_DIR / "app" / "data" / "traces"

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")

FOUNDRY_ENDPOINT = os.getenv("FOUNDRY_ENDPOINT")
FOUNDRY_API_KEY = os.getenv("FOUNDRY_API_KEY")
FOUNDRY_MODEL_DEPLOYMENT = os.getenv("FOUNDRY_MODEL_DEPLOYMENT")
FOUNDRY_API_VERSION = os.getenv("FOUNDRY_API_VERSION", "2024-10-21")

DOCUMENT_INTELLIGENCE_ENDPOINT = os.getenv("DOCUMENT_INTELLIGENCE_ENDPOINT")
DOCUMENT_INTELLIGENCE_KEY = os.getenv("DOCUMENT_INTELLIGENCE_KEY")


# Microsoft Entra ID authentication
ENTRA_AUTH_ENABLED = os.getenv("ENTRA_AUTH_ENABLED", "false").lower() == "true"
ENTRA_TENANT_ID = os.getenv("ENTRA_TENANT_ID")
ENTRA_CLIENT_ID = os.getenv("ENTRA_CLIENT_ID")
ENTRA_ISSUER = os.getenv("ENTRA_ISSUER") or (
    f"https://login.microsoftonline.com/{ENTRA_TENANT_ID}/v2.0" if ENTRA_TENANT_ID else None
)
ENTRA_JWKS_URL = os.getenv("ENTRA_JWKS_URL") or (
    f"https://login.microsoftonline.com/{ENTRA_TENANT_ID}/discovery/v2.0/keys" if ENTRA_TENANT_ID else None
)
ENTRA_ALLOWED_SCOPES = [
    scope.strip()
    for scope in os.getenv("ENTRA_ALLOWED_SCOPES", "").split(",")
    if scope.strip()
]
