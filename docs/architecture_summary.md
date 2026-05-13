# DFW Architecture Summary

## Current

Raw JSON
→ LLM text summary
→ daily summary from text
→ chatbot response from text

## Proposed

Raw JSON and documents
→ Azure Document Intelligence OCR Agent
→ Normalization Agent
→ Rules Agent
→ Domain Agents
→ Foundry Report Agent
→ Observability Trace

## Main implementation change

Text summaries are no longer the source of truth. Structured facts are the source of truth.

## Document Intelligence role

Document Intelligence extracts text, lines, and tables from PDFs and images. The OCR Agent converts those outputs into operational facts such as TSA wait time, incident note, or delay signal.


## Entra ID security layer

The frontend signs users in with Microsoft Entra ID using MSAL. The backend validates the Bearer token before allowing access to demo execution and observability endpoints.

Auth flow:

```text
Frontend sign in
→ access token for api://client-id/access_as_user
→ FastAPI validates token signature, issuer, audience, and scope
→ secured multi agent run
```
