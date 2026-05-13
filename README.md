# DFW Multi Agent Foundry Demo with Azure Document Intelligence

## What this demo includes

This is a full end to end demo for the DFW Airport operations reporting use case.

It includes:

- FastAPI backend
- React frontend
- multi agent workflow
- Azure AI Foundry model connection
- Azure Document Intelligence OCR connection
- local fallback mode so the demo still runs without cloud credentials
- DFW sample JSON data
- sample OCR fallback text
- rules based fact extraction
- old architecture vs new architecture comparison
- Foundry style observability trace view
- structured facts panel showing exactly what the model received

## What problem this solves

The current architecture uses text summaries as the main source of truth.

Current architecture:

```text
Raw JSON
→ LLM creates hourly text summary
→ daily job reads hourly text summaries
→ chatbot answers from text summaries
```

This creates hallucination risk because the model is repeatedly interpreting narrative text.

Proposed architecture:

```text
Raw JSON + OCR documents
→ Ingestion Agent
→ Document Intelligence OCR Agent
→ Normalization Agent
→ Rules Agent
→ Traffic Passenger Incident Agents
→ Foundry Report Agent
→ Foundry Observability Trace
```

The key change is that the system computes facts before the model writes anything.

The model only receives structured facts.

## Agent workflow

### 1. Ingestion Agent

Loads the latest DFW JSON payload from local sample data. In production this maps to Azure Blob Storage.

### 2. OCR Agent using Azure Document Intelligence

This agent checks for operational documents such as:

- TSA checkpoint PDFs
- scanned incident reports
- camera derived documents
- daily operations PDFs
- images containing operational text

If Document Intelligence credentials and a PDF or image are available, it calls Azure Document Intelligence with the `prebuilt-layout` model.

If credentials or PDF/image are not available, it uses the local fallback text file so the demo still runs.

### 3. Normalization Agent

Converts raw source specific data into standard records.

Examples:

```json
{
  "segment": "E-Dep-2",
  "speed_mph": 5.65,
  "historic_time_sec": 87,
  "actual_time_sec": 165
}
```

### 4. Rules Agent

Computes facts deterministically.

Example rules:

```text
travel time > 30 percent above historic baseline = delay
service level D E F = severe congestion
jam level >= 1 = active congestion
open incident = active issue
missing current volume = missing data, do not guess
TSA wait time > 20 minutes = high wait time
```

### 5. Domain Agents

Traffic Agent, Passenger Agent, and Incident Agent each review facts for their area.

### 6. Foundry Report Agent

Sends only the selected structured facts to a Foundry or Azure OpenAI model.

If Foundry or Azure OpenAI credentials are not configured, it uses a deterministic local response so the demo works offline.

### 7. Observability

Every agent logs:

- agent name
- status
- latency
- input summary
- output summary
- number of facts produced
- warnings
- final facts used

The UI shows this as a Foundry style trace.

## Folder structure

```text
dfw_multi_agent_foundry_docintelligence_demo/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── main.py
│   │   └── models.py
│   ├── sample_data/
│   │   ├── DFW_json_data_Example.json
│   │   ├── sample_tsa_report.txt
│   │   └── README_SAMPLE_DOCS.md
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── styles/main.css
│   └── package.json
└── docs/
    └── architecture_summary.md
```

## End to end setup

### 1. Unzip project

```bash
unzip dfw_multi_agent_foundry_docintelligence_demo.zip
cd dfw_multi_agent_foundry_docintelligence_demo
```

### 2. Backend setup

```bash
cd backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Mac or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file inside `backend`.

```bash
touch .env
```

Add your values.

```env
AZURE_OPENAI_ENDPOINT=https://your-openai-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
AZURE_OPENAI_API_VERSION=2024-10-21

DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-doc-intel-resource.cognitiveservices.azure.com
DOCUMENT_INTELLIGENCE_KEY=your_key
```

Optional Foundry project style values are included for documentation and future extension:

```env
FOUNDRY_ENDPOINT=https://your-foundry-resource.services.ai.azure.com
FOUNDRY_API_KEY=your_key
FOUNDRY_MODEL_DEPLOYMENT=gpt-4.1-mini
FOUNDRY_API_VERSION=2024-10-21
```

### 4. Add a real OCR file if you want live Document Intelligence

Place a PDF or image here:

```text
backend/sample_data/sample_tsa_report.pdf
```

Supported examples:

- PDF
- JPG
- PNG
- TIFF

If the file is not present, the demo uses:

```text
backend/sample_data/sample_tsa_report.txt
```

This fallback lets you demo the OCR agent without cloud credentials.

### 5. Start backend

```bash
uvicorn app.main:app --reload
```

Backend runs at:

```text
http://127.0.0.1:8000
```

Test:

```bash
curl http://127.0.0.1:8000/health
```

Expected:

```json
{"status":"ok"}
```

### 6. Frontend setup

Open a second terminal.

```bash
cd dfw_multi_agent_foundry_docintelligence_demo/frontend
npm install
npm run dev
```

Frontend runs at:

```text
http://127.0.0.1:5173
```

## Running the demo

Open the frontend.

Use the default question:

```text
What are the biggest operational issues this hour?
```

Click:

```text
Run Multi Agent Demo
```

You will see:

- final grounded answer
- old vs new architecture comparison
- multi agent flow
- observability trace
- structured facts sent to the report agent
- OCR facts if Document Intelligence or fallback text is available

## API testing

Run full demo:

```bash
curl -X POST http://127.0.0.1:8000/demo/run \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the biggest operational issues this hour?",
    "timeframe": "hourly"
  }'
```

View latest trace:

```bash
curl http://127.0.0.1:8000/observability/traces/latest
```

View architecture:

```bash
curl http://127.0.0.1:8000/architecture
```

## What dummy data is used

### JSON data

The file below is the DFW sample JSON from the earlier conversation.

```text
backend/sample_data/DFW_json_data_Example.json
```

It includes:

- traffic live Waze data
- volume thermometer
- passenger latest
- traffic forecast
- incidents
- flights AAOD

### OCR data

The fallback OCR file is:

```text
backend/sample_data/sample_tsa_report.txt
```

It contains sample TSA wait time lines.

Example:

```text
Terminal D wait time 25 minutes
Terminal A wait time 10 minutes
```

The OCR Agent converts those lines into structured facts:

```json
{
  "type": "tsa_wait_time",
  "terminal": "D",
  "wait_minutes": 25,
  "severity": "high"
}
```

## How this proves the new architecture

Old system:

```text
Text summary drives the answer
```

New system:

```text
Structured facts drive the answer
```

This demo shows that:

- raw JSON is not sent directly to the model
- documents are extracted with Document Intelligence first
- OCR output becomes facts
- rules determine severity
- agents select evidence
- model explains facts only
- observability shows every step

## Production mapping

Local sample data maps to Azure Blob Storage.

```text
backend/sample_data/DFW_json_data_Example.json
```

Production:

```text
raw/yyyy/mm/dd/hour/source_payload.json
```

Local OCR file maps to uploaded PDFs or images.

```text
backend/sample_data/sample_tsa_report.pdf
```

Production:

```text
raw_documents/yyyy/mm/dd/document.pdf
```

Local trace maps to Foundry tracing or Application Insights.

```text
backend/app/data/traces/latest.json
```

Production:

```text
Foundry tracing
Application Insights
Azure Monitor
```

## Demo talk track

Use this:

```text
The old architecture uses text summaries as the source of truth. The new architecture uses agents to convert operational data and OCR inputs into structured facts first. The Rules Agent calculates what is important, and the Foundry Report Agent only explains those facts. Document Intelligence lets us bring in PDFs, images, TSA reports, and scanned operational documents. Foundry observability then shows each step, each agent, the latency, the facts produced, and the evidence used in the final answer.
```


## Microsoft Entra ID setup

This version includes optional Microsoft Entra ID protection for the backend API and frontend sign in.

Local demo mode is the default.

```env
ENTRA_AUTH_ENABLED=false
```

When local mode is used, the API returns a local demo user and no token is required.

### 1. Create an app registration

In the Azure portal:

1. Go to Microsoft Entra ID.
2. Open App registrations.
3. Select New registration.
4. Name it:

```text
DFW Multi Agent Demo
```

5. Supported account types:

```text
Single tenant
```

6. Redirect URI:

```text
Single page application
http://localhost:5173
```

7. Register the app.

Copy these values:

```text
Tenant ID
Application client ID
```

### 2. Expose an API scope

In the app registration:

1. Go to Expose an API.
2. Set Application ID URI:

```text
api://<client-id>
```

3. Add a scope:

```text
access_as_user
```

Recommended values:

```text
Scope name: access_as_user
Who can consent: Admins and users
Admin consent display name: Access DFW Multi Agent Demo
Admin consent description: Allows the frontend to call the protected demo API.
User consent display name: Access DFW Multi Agent Demo
User consent description: Allows the app to call the protected demo API.
State: Enabled
```

### 3. Add frontend redirect URI

In Authentication:

1. Add platform.
2. Select Single page application.
3. Add:

```text
http://localhost:5173
```

4. Enable access tokens and ID tokens if shown.

### 4. Configure backend .env

Create or update `backend/.env`.

```env
ENTRA_AUTH_ENABLED=true
ENTRA_TENANT_ID=<your-tenant-id>
ENTRA_CLIENT_ID=<your-application-client-id>
ENTRA_ALLOWED_SCOPES=access_as_user
```

Keep your Foundry and Document Intelligence settings in the same file:

```env
AZURE_OPENAI_ENDPOINT=https://your-openai-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
AZURE_OPENAI_API_VERSION=2024-10-21

DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-doc-intel-resource.cognitiveservices.azure.com
DOCUMENT_INTELLIGENCE_KEY=your_key
```

### 5. Start backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Mac or Linux:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 6. Start frontend

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

When Entra is enabled, the UI will show a Microsoft sign in panel. The Run Multi Agent Demo button obtains an access token and sends it to the FastAPI backend in the Authorization header.

### 7. Protected API flow

```text
User signs in with Microsoft Entra ID
→ Frontend gets access token
→ FastAPI validates Bearer token
→ Multi agent pipeline runs
→ Response and observability trace return to UI
```

### 8. What is protected

The following endpoints require a valid token when `ENTRA_AUTH_ENABLED=true`.

```text
POST /demo/run
GET /observability/traces/latest
GET /architecture
GET /demo/compare
```

The following endpoints remain open.

```text
GET /health
GET /auth/config
```

### 9. Troubleshooting

If sign in works but API calls fail with invalid audience, confirm the frontend scope is:

```text
api://<client-id>/access_as_user
```

If API calls fail with issuer errors, confirm the tenant ID matches the app registration tenant.

If API calls fail with missing scope, confirm `ENTRA_ALLOWED_SCOPES=access_as_user`.

If you want to demo without sign in, set:

```env
ENTRA_AUTH_ENABLED=false
```
# dfw-multi-agent-foundry-demo
