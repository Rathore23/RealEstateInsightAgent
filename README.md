# PropPie Real Estate Insight Agent

A full-stack AI-powered chat application that answers natural-language questions about a commercial real estate portfolio using LangChain's SQL Agent, FastAPI, and React.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        Browser (React)                       │
│                     localhost:3000 / nginx                   │
│  ┌───────────┐  ┌─────────────┐  ┌────────────────────────┐ │
│  │  App.tsx  │  │ ChatWindow  │  │  InputBar / MessageBubble│ │
│  └─────┬─────┘  └──────┬──────┘  └───────────┬────────────┘ │
│        └───────────────┴──────────────────────┘             │
│                        queryApi.ts                           │
└──────────────────────────┬───────────────────────────────────┘
                           │  POST /api/query
                           │  X-API-Key header
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                    FastAPI Backend :8000                      │
│  ┌──────────┐  ┌─────────────┐  ┌──────────────────────┐   │
│  │  auth.py │  │rate_limiter │  │      main.py         │   │
│  │(API key) │  │(5 req/min)  │  │  (routes, CORS)      │   │
│  └──────────┘  └─────────────┘  └──────────┬───────────┘   │
│                                             │               │
│                                    ┌────────▼────────┐      │
│                                    │    agent.py      │      │
│                                    │ LangChain SQL    │      │
│                                    │ Agent + GPT-4o   │      │
│                                    └────────┬─────────┘      │
│                                             │               │
│                                    ┌────────▼─────────┐     │
│                                    │  SQLite           │     │
│                                    │  properties.db    │     │
│                                    │  (25 properties)  │     │
│                                    └──────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

- **Docker & Docker Compose** (recommended) — or:
- Python 3.11+
- Node.js 18+
- An [OpenAI API key](https://platform.openai.com/api-keys)

---

## Setup

### 1. Clone and configure

```bash
git clone <repo-url>
cd RealEstateInsightAgent

cp .env.example .env
# Edit .env — fill in OPENAI_API_KEY and API_KEY
```

### 2a. Run with Docker (recommended)

Create and edit **`.env`** in the project root first (`cp .env.example .env`). You need at least `OPENAI_API_KEY`, `API_KEY`, and **`VITE_API_KEY`** matching `API_KEY`. The frontend image **bakes** `VITE_API_URL` and `VITE_API_KEY` in at build time, so those values must be set **before** `docker compose up --build`.

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Health check: http://localhost:8000/health

### 2b. Run without Docker

**Backend:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ingest.py               # load CSV → SQLite
uvicorn main:app --reload --port 8000
```

**Frontend** (new terminal):

```bash
cd frontend
npm install
cp ../.env.example .env        # or create frontend/.env manually
# set VITE_API_URL=http://localhost:8000
# set VITE_API_KEY=<same value as API_KEY in backend .env>
npm run dev
```

Visit http://localhost:5173

---

## Example Queries

| Question | Expected behaviour |
|---|---|
| Which properties in Mumbai have a yield higher than 10%? | Lists matching Mumbai properties |
| What is the average ESG score of data centers? | Calculates average across Data Center assets |
| List all properties with occupancy rate above 90% | Returns filtered list |
| Which tenant has the highest ESG score? | Returns top tenant |
| What is the weather today? | Declined — off-topic |
| Tell me a joke | Declined — off-topic |

---

## API Documentation

### `GET /health`

Returns backend health status.

```json
{ "status": "ok", "db_connected": true, "model": "gpt-4o-mini" }
```

---

### `POST /api/query`

Ask a natural-language question about the property dataset.

**Headers:**

| Header | Required | Description |
|---|---|---|
| `X-API-Key` | Yes | Must match `API_KEY` env var |
| `Content-Type` | Yes | `application/json` |

**Request body:**

```json
{ "question": "Which properties in Bangalore have an ESG score above 85?" }
```

**Success response (200):**

```json
{
  "answer": "The properties in Bangalore with an ESG score above 85 are...",
  "query_time_ms": 1423.5
}
```

**Error responses:**

| Status | Body | Reason |
|---|---|---|
| 400 | `{"error": "Question must not be empty."}` | Empty question |
| 401 | `{"error": "Invalid or missing API key"}` | Bad/missing `X-API-Key` |
| 429 | `{"error": "Rate limit exceeded. Max 5 requests per minute."}` | Too many requests |

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI API key | — (required) |
| `API_KEY` | Backend auth key | — (required) |
| `MODEL_NAME` | OpenAI model to use | `gpt-4o-mini` |
| `DB_PATH` | SQLite file path | `./properties.db` |
| `CSV_PATH` | Dataset CSV path | `./data/properties.csv` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | `*` |
| `RATE_LIMIT_REQUESTS` | Max requests per window | `5` |
| `RATE_LIMIT_WINDOW` | Window size in seconds | `60` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `VITE_API_URL` | Backend URL for frontend | `http://localhost:8000` |
| `VITE_API_KEY` | API key for frontend | — (required) |

---

## Dataset

25 commercial properties across 6 Indian cities:

- **Locations:** Mumbai, Pune, Bangalore, Delhi, Hyderabad, Chennai
- **Asset types:** Office, Retail, Warehouse, Data Center, Hotel
- **Fields:** property_id, location, asset_type, expected_yield (6–15%), occupancy_rate (60–100%), tenant_name, esg_score (40–95)

---

## Project Structure

```
RealEstateInsightAgent/
├── backend/
│   ├── main.py           # FastAPI app & routes
│   ├── agent.py          # LangChain SQL agent + guardrails
│   ├── ingest.py         # CSV → SQLite loader
│   ├── auth.py           # API key middleware
│   ├── rate_limiter.py   # Per-IP rate limiting
│   ├── config.py         # Environment variable loading
│   ├── requirements.txt
│   ├── Dockerfile
│   └── data/
│       └── properties.csv
├── frontend/
│   ├── src/
│   │   ├── vite-env.d.ts   # Vite client types (import.meta.env)
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── index.css
│   │   ├── api/
│   │   │   └── queryApi.ts
│   │   ├── components/
│   │   │   ├── ChatWindow.tsx
│   │   │   ├── InputBar.tsx
│   │   │   └── MessageBubble.tsx
│   │   └── types/
│   │       └── index.ts
│   ├── nginx.conf
│   ├── Dockerfile
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## Assumptions & decisions

- **SQL over pure RAG:** Questions are answered with a **LangChain SQL agent** on SQLite so numeric aggregations and filters stay faithful to the dataset, with prompt-level guardrails for off-topic or injection-style queries.
- **API key:** A single shared secret (`API_KEY` / `VITE_API_KEY`) protects the HTTP API; OpenAI credentials never reach the browser.
- **Docker frontend env:** Vite embeds `VITE_*` variables at **image build** time; the compose file passes them from the root `.env` so reviewers who clone the repo only need a configured `.env` and `docker compose up --build`.
