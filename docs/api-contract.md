# OfferCheck API Contract

Base URL: `http://localhost:8000/api`

---

## General

### `GET /api`
Returns application and endpoint metadata.

**Response `200 OK`**
```json
{
  "name": "OfferCheck",
  "version": "1.0.0",
  "status": "operational",
  "docs_url": "/docs",
  "endpoints": {
    "health": "/api/health",
    "history": "/api/history",
    "analyze_job": "/api/jobs/analyze",
    "job_status": "/api/jobs/{job_id}",
    "report": "/api/reports/{report_id}",
    "chat_sessions": "/api/chat/sessions"
  }
}
```

### `GET /api/health`
Checks backend, MongoDB connectivity, and whether `YDC_API_KEY` is configured.

**Response `200 OK`**
```json
{
  "status": "healthy",
  "database": "offercheck",
  "database_connected": true,
  "you_api_configured": true,
  "timestamp": "2026-12-26T10:00:00Z"
}
```

---

## History

### `GET /api/history?limit=20&offset=0`
Returns paginated previous investigation sessions and their latest report summary.

---

## Job Analysis

### `POST /api/jobs/analyze`
Starts an asynchronous job investigation.

**Request**
```json
{
  "job_url": "https://example.com/careers/software-intern",
  "job_description": "Optional job description text",
  "company_name": "Optional company name",
  "job_title": "Optional role title",
  "recruiter_email": "Optional recruiter email",
  "session_id": "Optional chat session ID"
}
```

**Response `202 Accepted`**
```json
{
  "job_id": "job_a1b2c3d4e5f6",
  "report_id": null,
  "session_id": null,
  "status": "queued",
  "progress": 5,
  "message": "Job investigation started."
}
```

### `GET /api/jobs/{job_id}`
Polls current job status, progress percentage (`0–100`), completed steps, `report_id`, and `error` (if failed).

---

## Verification Report

### `GET /api/reports/{report_id}`
Returns the full structured `VerificationReportResponse`, including:
- `company`, `job_title`, `risk_score` (0–100), `risk_level` (`Low Risk` | `Moderate Risk` | `High Risk` | `Very High Risk`)
- `confidence` (`Low` | `Medium` | `High`), `evidence_coverage` (0–100)
- `findings` (warning signs with weights, excerpts, and source URLs)
- `positive_indicators`
- `inconclusive_notes`
- `recommendation`, `score_explanation`, and `sources`

---

## Conversational Interface

### `POST /api/chat/sessions`
Creates a new anonymous conversation session (`201 Created`).

### `GET /api/chat/sessions/{session_id}`
Retrieves the session metadata, `active_report_id`, `active_job_id`, and ordered `messages`.

### `POST /api/chat/sessions/{session_id}/messages`
Sends a user message (may include a `job_url`, `job_description`, or follow-up question). Returns `user_message`, `assistant_message`, and `job_id` / `report_id` / `investigation_status` when applicable.
