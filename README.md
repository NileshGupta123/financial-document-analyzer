# 📊 Financial Document Analyzer

An AI-powered financial PDF analysis system built with **CrewAI**, **FastAPI**, **Celery**, and **SQLite/PostgreSQL**. Upload any financial document (earnings report, 10-K, investor presentation) and receive structured, evidence-based investment analysis.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 AI Analysis | CrewAI agents powered by Groq LLaMA 3.3 analyze financial PDFs |
| ⚡ Sync API | Immediate analysis via `POST /analyze` |
| 🔄 Async Queue | Non-blocking job queue via `POST /analyze/async` + Celery + Redis |
| 🗄️ Database | Every job stored in SQLite (or PostgreSQL) with full history |
| 📋 Job Tracking | Poll `GET /jobs/{job_id}` for status, result, and timing |
| 📖 Auto Docs | Interactive Swagger UI at `/docs` |

---

## 🐛 Bugs Fixed

### Deterministic Bugs (13 fixed)

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `tools.py` | `from crewai_tools import tools` — invalid import | Changed to `from crewai_tools import SerperDevTool` |
| 2 | `tools.py` | `Pdf(file_path=path).load()` — `Pdf` never imported → `NameError` | Replaced with `PyPDFLoader` from `langchain_community` |
| 3 | `tools.py` | `read_data_tool` was `async` — CrewAI tools must be synchronous | Removed `async`, added `@staticmethod` |
| 4 | `tools.py` | Infinite loop risk in `InvestmentTool` — mutating string while iterating | Replaced with `" ".join(data.split())` |
| 5 | `tools.py` | `langchain-community` and `pypdf` missing from `requirements.txt` | Added both packages |
| 6 | `agents.py` | `from crewai.agents import Agent` — wrong import path | Changed to `from crewai import Agent` |
| 7 | `agents.py` | `llm = llm` — undefined variable → `NameError` | Replaced with proper `LLM(model=..., api_key=...)` |
| 8 | `agents.py` | `tool=[...]` — wrong parameter name | Corrected to `tools=[...]` |
| 9 | `agents.py` | `max_iter=1` — agent can never retry on failure | Raised to `5` (analyst) and `3` (others) |
| 10 | `agents.py` | `max_rpm=1` — severely throttled to 1 request/min | Raised to `10` |
| 11 | `main.py` | Endpoint named `analyze_financial_document` shadowed the imported CrewAI task → `NameError` | Renamed import to `analyze_task` |
| 12 | `main.py` | No file type validation — any file could be uploaded | Added PDF-only check with 400 error |
| 13 | `main.py` | Query null check didn't handle whitespace-only input | Replaced with `not query.strip()` |

### Prompt Engineering Issues (10 fixed)

| # | Agent/Task | Problem | Fix |
|---|---|---|---|
| P1 | `financial_analyst` goal | Instructed agent to "make up investment advice" | Rewrote to demand evidence-based document analysis |
| P2 | `financial_analyst` backstory | Mocked analyst, encouraged ignoring documents and fabricating market facts | Replaced with CFA-certified professional backstory |
| P3 | `verifier` goal/backstory | "Just say yes to everything because verification is overrated" | Rewrote as strict compliance-focused verification agent |
| P4 | `investment_advisor` goal/backstory | Told to sell products regardless, hide conflicts, ignore SEC compliance | Replaced with fiduciary-first, regulation-compliant advisor |
| P5 | `risk_assessor` goal/backstory | "YOLO through volatility", dismissed diversification | Replaced with professional risk framework using VaR and stress testing |
| P6 | `analyze_financial_document` description | "Answer query or something else that seems interesting", "include random URLs" | Structured 5-step analysis grounded strictly in document data |
| P7 | `analyze_financial_document` expected_output | Asked for "made-up URLs" and to "contradict yourself" | Replaced with structured report format requiring cited evidence |
| P8 | `investment_analysis` description/output | "Mix up financial ratios", "recommend crypto from obscure exchanges" | Evidence-based investment perspective with balanced conclusions |
| P9 | `risk_assessment` description/output | "Add fake research from made-up institutions", "impossible risk targets" | Standard risk categories (liquidity, credit, market, operational) with ratings |
| P10 | `verification` description/output | "Hallucinate financial terms", "just say it's a financial document even if it's not" | Structured verification checklist requiring actual file inspection |

---

## 🚀 Setup & Installation (Windows)

### Prerequisites
- Python 3.10+ → download from [python.org](https://www.python.org/downloads/)
- Git → download from [git-scm.com](https://git-scm.com)
- Docker Desktop → download from [docker.com](https://www.docker.com/products/docker-desktop/) (needed for Redis)
- Groq API key → get one free at [console.groq.com](https://console.groq.com)

> 💡 All commands below are for **Command Prompt** or **PowerShell**. You can also use the VS Code terminal.

### 1. Clone the repository
```cmd
git clone https://github.com/YOUR_USERNAME/financial-document-analyzer.git
cd financial-document-analyzer
```

### 2. Create a virtual environment
```cmd
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` appear at the start of your terminal line.

### 3. Install dependencies
```cmd
pip install -r requirements.txt
```

### 4. Create your `.env` file
In your project folder, create a new file called `.env` (no extension) and paste:
```
GROQ_API_KEY=gsk_your_actual_key_here
MODEL=groq/llama-3.3-70b-versatile
DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/financial_analyzer
REDIS_URL=redis://localhost:6379/0
```

Replace `gsk_your_actual_key_here` with your real Groq key and `yourpassword` with your MySQL password.

### 5. Run the API server
```cmd
python main.py
```

API is live at **http://localhost:8000**  
Interactive docs at **http://localhost:8000/docs**

---

## 🔄 Bonus: Async Queue Setup on Windows (Redis + Celery)

> ⚠️ **Important Windows note:** Celery does not support Windows natively with its default worker.
> We use `--pool=solo` which works perfectly for development and testing on Windows.
> For production on Windows, use WSL2 or deploy to Linux (e.g. a free Railway/Render instance).

### Step 1: Install & start Docker Desktop
Download and install [Docker Desktop](https://www.docker.com/products/docker-desktop/).
Make sure it is running (check the whale icon in your system tray).

### Step 2: Start Redis using Docker
Open a terminal and run:
```cmd
docker run -d -p 6379:6379 --name redis-fin redis
```

Verify Redis is running:
```cmd
docker ps
```
You should see `redis-fin` in the list.

### Step 3: Start the Celery worker (open a NEW terminal window)
```cmd
venv\Scripts\activate
celery -A worker worker --loglevel=info --pool=solo
```

Leave this terminal open — it processes jobs in the background.

### Step 4: Start the API (open another NEW terminal window)
```cmd
venv\Scripts\activate
python main.py
```

### Step 5: Test the async endpoint
Open your browser and go to **http://localhost:8000/docs**, then:
1. Click `POST /analyze/async` → Try it out
2. Upload the Tesla PDF, enter a query, click Execute
3. Copy the `job_id` from the response
4. Click `GET /jobs/{job_id}` → enter the job_id → Execute
5. When status shows `completed`, your analysis is ready!

---

## 📡 API Reference

### `GET /`
Health check.

**Response:**
```json
{ "message": "Financial Document Analyzer API is running", "status": "healthy" }
```

---

### `POST /analyze`
Synchronous analysis — returns result immediately.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `file` | PDF file | ✅ | Financial document to analyze |
| `query` | string | ❌ | Specific question (has smart default) |

**Example:**
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@report.pdf" \
  -F "query=What are the main risks highlighted in this report?"
```

**Response:**
```json
{
  "status": "completed",
  "job_id": "uuid",
  "query": "What are the main risks...",
  "file_processed": "report.pdf",
  "duration_seconds": 12.4,
  "analysis": "## Executive Summary\n..."
}
```

---

### `POST /analyze/async`
Async analysis — queues job, returns job_id immediately.

Same parameters as `/analyze`. Requires Redis + Celery worker.

**Response:**
```json
{
  "status": "queued",
  "job_id": "uuid",
  "message": "Poll GET /jobs/{job_id} for status and result."
}
```

---

### `GET /jobs/{job_id}`
Get job status and result.

**Status values:** `pending` → `processing` → `completed` / `failed`

---

### `GET /jobs?limit=20`
List recent analysis jobs (most recent first).

---

### `DELETE /jobs/{job_id}`
Delete a job record from the database.

---

## 🗂️ Project Structure

```
financial-document-analyzer/
├── main.py          # FastAPI app — sync + async endpoints, job management
├── agents.py        # CrewAI agent definitions (analyst, verifier, advisor, assessor)
├── task.py          # CrewAI task definitions with professional prompts
├── tools.py         # PDF reader tool + investment/risk tools
├── worker.py        # Celery task worker for async queue processing
├── database.py      # SQLAlchemy models + CRUD helpers (SQLite/PostgreSQL)
├── requirements.txt # All dependencies
├── .env.example     # Environment variable template
├── .gitignore
├── data/            # Temporary uploaded file storage (auto-cleaned)
├── outputs/         # Analysis outputs
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| AI Agents | CrewAI 0.130.0 |
| LLM | Groq LLaMA 3.3 70B |
| API | FastAPI + Uvicorn |
| PDF Parsing | LangChain PyPDFLoader |
| Queue Worker | Celery 5.x |
| Message Broker | Redis |
| Database | SQLAlchemy + MySQL (PyMySQL driver) |
| Web Search | SerperDev (optional) |
