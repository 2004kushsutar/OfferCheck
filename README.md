<<<<<<< HEAD
# OfferCheck
=======
# OfferCheck — AI-Powered Job & Internship Verification Agent

OfferCheck is a ChatGPT-style conversational web application that helps students and job seekers investigate job listings, internships, companies, and recruiter outreach using live **You.com Search, Extract, and Research APIs** and **MongoDB** persistence.

## Tech Stack

- **Frontend:** React.js, Tailwind CSS, JavaScript, React Router
- **Backend:** Python, FastAPI, Pydantic, HTTPX
- **Database:** MongoDB (Motor async driver)
- **External AI Research:** You.com Web Search API (`POST https://ydc-index.io/v1/search`), Extract API (`POST https://ydc-index.io/v1/extract`), Research API (`POST https://api.you.com/v1/research`)

---

## Prerequisites (Windows)

1. **Python 3.11+** (`python --version`)
2. **Node.js 18+ & npm** (`node --version`, `npm --version`)
3. **MongoDB** (local MongoDB Community Server on `mongodb://localhost:27017` or a MongoDB Atlas connection string)
4. **You.com API Key (`YDC_API_KEY`)** from [you.com/platform](https://you.com/platform)

---

## Setup Instructions (Windows PowerShell)

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env` and set your credentials:
- `YDC_API_KEY=<your-you-com-api-key>`
- `MONGODB_URI=mongodb://localhost:27017` (or your MongoDB Atlas URI)

Start the FastAPI server:
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

FastAPI Swagger docs will be available at `http://localhost:8000/docs`.

### 2. Frontend Setup

Open a second PowerShell terminal:
```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Running Tests

### Backend Tests
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v
```

### Frontend Production Build Check
```powershell
cd frontend
npm run build
```

---

## Sample API Requests

### Create a Chat Session
```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/chat/sessions"
```

### Analyze a Job Listing
```powershell
$body = @{
  job_url = "https://example.com/careers/intern"
  job_description = "Remote Software Intern. No registration fee. Standard technical interview."
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/jobs/analyze" -ContentType "application/json" -Body $body
```

### Check Health
```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/api/health"
```
>>>>>>> c1b87a8 (Phase 1)
