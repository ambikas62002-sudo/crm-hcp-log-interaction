# AI-First CRM — HCP Module

A pharmaceutical field rep CRM system with an AI-powered interaction logging screen.
Built with **React + Redux**, **FastAPI**, **LangGraph**, and **Groq (gemma2-9b-it)**.

---

## Features

- **HCP Directory** — Browse, search, and filter Healthcare Professionals by specialty, tier, and city
- **Log Interaction Screen** — Two modes:
  - **Structured Form** — fill in visit details manually
  - **AI Chat Assistant** — describe the visit in plain English; the agent logs it automatically
- **AI Enrichment** — LLM auto-generates summaries, extracts key topics, action items, and sentiment
- **LangGraph Agent** with 5 tools (see below)
- **Interaction History** — Full timeline per HCP with AI summaries

---

## Tech Stack

| Layer     | Technology                          |
|-----------|-------------------------------------|
| Frontend  | React 18, Redux Toolkit, React Router v6 |
| Backend   | Python, FastAPI                     |
| AI Agent  | LangGraph (ReAct loop)              |
| LLM       | Groq — gemma2-9b-it / llama-3.3-70b-versatile |
| Database  | SQLite (local dev) / PostgreSQL (production) |
| Font      | Google Inter                        |

---

## LangGraph Agent — 5 Tools

| # | Tool | Description |
|---|------|-------------|
| 1 | `log_interaction` | Creates a new interaction record. Uses the LLM to auto-generate an executive summary, extract key topics, action items, and perform sentiment analysis from raw visit notes. |
| 2 | `edit_interaction` | Modifies any field of an existing logged interaction. Optionally re-runs AI analysis when notes change. |
| 3 | `summarize_notes` | Generates an AI-powered summary of raw notes before logging — useful as a preview. Supports executive, detailed, and bullet styles. |
| 4 | `search_hcp` | Searches the HCP database by name, specialty, city, institution, or tier. Returns profiles with interaction history counts. |
| 5 | `schedule_follow_up` | Schedules a follow-up task linked to an HCP or specific interaction. Supports AI-powered description generation based on prior action items. |
| + | `analyze_sentiment` | Deep sentiment analysis — finds objections, buying signals, and engagement level. |

---

## Project Structure

```
crm-hcp-module/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py        # LangGraph ReAct agent
│   │   │   └── tools.py        # All 5 LangGraph tools
│   │   ├── routers/
│   │   │   ├── hcps.py         # HCP CRUD endpoints
│   │   │   ├── interactions.py # Interaction endpoints
│   │   │   ├── agent.py        # Chat/agent endpoints
│   │   │   └── follow_ups.py   # Follow-up endpoints
│   │   ├── main.py             # FastAPI app entry point
│   │   ├── models.py           # SQLAlchemy models
│   │   ├── schemas.py          # Pydantic schemas
│   │   ├── database.py         # DB engine + session
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   └── seed.py             # Sample HCP data
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Agent/          # AgentChat component
│   │   │   ├── HCP/            # HCPCard, CreateHCPModal
│   │   │   ├── Interaction/    # InteractionForm
│   │   │   └── Layout/         # Sidebar, Topbar, Layout
│   │   ├── pages/
│   │   │   ├── DashboardPage.js
│   │   │   ├── HCPListPage.js
│   │   │   ├── HCPDetailPage.js
│   │   │   ├── LogInteractionPage.js
│   │   │   └── InteractionDetailPage.js
│   │   ├── store/
│   │   │   ├── index.js        # Redux store
│   │   │   └── slices/         # hcp, interaction, agent, ui slices
│   │   ├── services/api.js     # Axios instance
│   │   └── styles/global.css  # Global styles (Inter font)
│   ├── package.json
│   └── .env.example
└── docker-compose.yml
```

---

## How to Run Locally

### Prerequisites
- Python 3.10+
- Node.js 18+
- A free Groq API key from https://console.groq.com

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/crm-hcp-module.git
cd crm-hcp-module
```

### 2. Backend setup

```bash
cd backend

# Copy env file and add your Groq API key
cp .env.example .env
# Edit .env and set GROQ_API_KEY=your_key_here

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload --port 8000
```

Backend runs at: http://localhost:8000  
API docs at: http://localhost:8000/docs

### 3. Frontend setup

Open a new terminal:

```bash
cd frontend

# Copy env file
cp .env.example .env

# Install dependencies
npm install

# Start the app
npm start
```

Frontend runs at: http://localhost:3000

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/hcps` | List HCPs (paginated + filterable) |
| POST | `/api/v1/hcps` | Create new HCP |
| GET | `/api/v1/hcps/{id}` | Get HCP details |
| GET | `/api/v1/hcps/{id}/stats` | HCP interaction statistics |
| GET | `/api/v1/interactions` | List interactions |
| POST | `/api/v1/interactions` | Create interaction (form) |
| POST | `/api/v1/interactions/{id}/enrich` | AI-enrich existing interaction |
| POST | `/api/v1/agent/chat` | Send message to LangGraph agent |
| GET | `/api/v1/agent/history/{session_id}` | Get chat history |

---

## Environment Variables

### Backend `.env`
```
DATABASE_URL=sqlite:///./crm_hcp.db
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL_PRIMARY=gemma2-9b-it
GROQ_MODEL_LARGE=llama-3.3-70b-versatile
SECRET_KEY=your_secret_key
ALLOWED_ORIGINS=http://localhost:3000
```

### Frontend `.env`
```
REACT_APP_API_URL=http://localhost:8000
```

---

## Sample Agent Chat Commands

```
Search for cardiologists in New York
Log a visit with Dr. Sarah Mitchell today about CardioMax 20mg — she was very receptive to the new trial data
Summarize these notes: Doctor asked about side effects, requested 10 samples
Schedule a follow-up with Dr. Kim next Monday to send clinical data
Analyze sentiment: The HCP seemed hesitant but showed interest in the pricing model
```
