# OfferCheck Architecture

## Overview

OfferCheck is an evidence-based job and internship verification assistant built with a strict separation between the React frontend, FastAPI backend, You.com research services, verification engine, and MongoDB persistence layer.

## System Components

```
[React + Tailwind + React Router]
               |
         HTTP/JSON (/api)
               |
     [FastAPI Application]
       ├── Routes (health, history, jobs, reports, chat)
       ├── Services
       │     ├── chat_service.py         (Conversation routing & report follow-ups)
       │     ├── investigation_runner.py (5-step async job orchestrator)
       │     ├── you_search.py           (POST https://ydc-index.io/v1/search)
       │     ├── you_extract.py          (POST https://ydc-index.io/v1/extract)
       │     ├── you_research.py         (POST https://api.you.com/v1/research)
       │     └── verification.py         (Rule + evidence-weighted risk engine)
       └── Database (Motor AsyncIOMotorClient)
             ├── chat_sessions
             ├── chat_messages
             ├── jobs
             ├── verification_reports
             └── evidence_sources
```

## Team Module Boundaries

1. **Frontend (`frontend/src/`)**: ChatGPT-style UI, sidebar history, job submission, polling progress, and tabbed verification report panel.
2. **Backend & You.com APIs (`backend/app/routes/`, `backend/app/services/you_*.py`, `investigation_runner.py`)**: FastAPI endpoints, async job execution, retries, timeouts, and You.com API normalization into `NormalizedEvidence`.
3. **Verification & Database (`backend/app/services/verification.py`, `backend/app/database/`)**: Deduplicated indicator matching, transparent weighted risk scoring (0–100), evidence-coverage confidence, and MongoDB repositories.

## Security & Reliability

- **SSRF Protection**: `validate_public_http_url` blocks private/loopback/link-local IPs, embedded credentials, non-HTTP schemes, and internal hostnames before calling You.com Extract.
- **Untrusted Content**: Extracted webpage markdown and job descriptions are sanitized and treated strictly as data—never executed as instructions.
- **Secrets**: `YDC_API_KEY` and `MONGODB_URI` are read solely from environment variables on the backend and never exposed to the React client.
- **No Fabricated Responses**: Missing API keys or failed You.com requests surface explicit errors and warnings rather than mock data.
