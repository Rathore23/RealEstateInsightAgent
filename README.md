# PropIQ — Real Estate Insight Agent

**A full-stack GenAI application that turns natural-language questions into live SQL queries against a real database** — not a canned demo, not RAG-over-a-PDF. Ask "which properties in Mumbai have yield above 10%?" in plain English and get back a real, verifiable answer computed by a LangChain SQL agent reasoning over an actual SQLite database.

[![CI](https://github.com/Rathore23/RealEstateInsightAgent/actions/workflows/ci.yml/badge.svg)](https://github.com/Rathore23/RealEstateInsightAgent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11-blue)
![React](https://img.shields.io/badge/react-18-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)
![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C)

---

## Screenshots

| Landing screen | A real, answered query |
|---|---|
| ![Welcome screen with suggested queries](docs/screenshots/01-welcome.png) | ![Assistant answering a yield query with correct data](docs/screenshots/02-query-response.png) |

---

## What this demonstrates

This project exists to show hands-on GenAI engineering skill, not just API glue:

- **Agentic tool use, not prompt-and-hope.** The LangChain SQL agent inspects the schema, writes SQL, executes it, and reasons over real results — the same pattern used in production data-assistant products.
- **Real debugging of agent behavior, not just happy-path demos.** During development the agent intermittently failed or hedged on its own README's example queries. Root-causing it meant reading LangChain's actual source to discover a silently-dropped constructor argument (see [Engineering notes](#engineering-notes--known-limitations) below) — the kind of bug that only surfaces once you stop trusting the framework's API surface at face value.
- **Guardrails as code, not vibes.** A cheap regex pre-filter rejects off-topic questions before they ever reach the LLM (saving cost and latency), backed by a domain-scoped system prompt and a secondary output filter.
- **Full-stack ownership.** React/TypeScript frontend, FastAPI backend, Docker Compose deployment, automated tests, and CI — the whole path from browser to LLM to database and back.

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

**Request flow:** browser → `queryApi.ts` (adds `X-API-Key`) → FastAPI dependency chain (`verify_api_key` → `rate_limit`) → a regex guardrail short-circuits off-topic questions for free → on-topic questions reach `agent.py`'s LangChain `AgentExecutor`, which lists tables, inspects schema, writes and double-checks SQL, executes it, and synthesizes a natural-language answer → response flows back as Markdown, rendered in the chat UI.

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| LLM orchestration | **LangChain** (`create_sql_agent`) | Lets the model autonomously inspect schema and write SQL, instead of hand-rolled query templates — handles arbitrary phrasings of filters/aggregations |
| LLM | **OpenAI `gpt-4o-mini`** | Cheap and fast enough for SQL generation + short summarization |
| Backend | **FastAPI** | Async-native, automatic request validation via Pydantic, clean dependency injection for auth/rate-limiting |
| Database | **SQLite** | Zero-ops embedded DB, appropriate for a fixed, small reference dataset |
| Frontend | **React 18 + TypeScript + Vite** | Fast dev loop, typed components, no framework overhead for a single-page chat UI |
| Styling | **Tailwind CSS** | Utility-first, no separate stylesheet per component |
| Deployment | **Docker Compose** | One-command reproducible run for reviewers; build-time secret injection for the frontend bundle |
| Testing | **pytest** (backend) | Fast, dependency-light; runs fully offline with no real API keys required (see [Testing](#testing)) |
| CI | **GitHub Actions** | Runs the full test suite, lint, and a production build on every push |

---

## Quickstart (Docker)

```bash
git clone https://github.com/Rathore23/RealEstateInsightAgent.git
cd RealEstateInsightAgent
cp .env.example .env
# edit .env: set OPENAI_API_KEY, API_KEY, VITE_API_KEY (same value as API_KEY)

docker compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- Health check: http://localhost:8000/health

## Local development (without Docker)

**Backend:**

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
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

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
pytest tests/ -v
```

24 tests cover authentication, rate limiting (including the sliding-window purge logic), the off-topic guardrail regex (parametrized against every example query this README advertises, plus regression cases for a previously-broken filter), and the `/api/query` HTTP contract — all running **fully offline** against a seeded in-memory-style test database, with the real LLM call mocked out. No OpenAI credits are spent running the suite, and no secrets are required in CI.

Frontend:

```bash
cd frontend
npm run lint    # ESLint, zero warnings tolerated
npm run build   # tsc type-check + production build
```

Both the backend test suite and the frontend lint/build run automatically on every push via [GitHub Actions](.github/workflows/ci.yml).

---

## Example queries

| Question | What happens |
|---|---|
| Which properties in Mumbai have a yield higher than 10%? | Agent queries and lists matching Mumbai properties |
| What is the average ESG score of data centers? | Agent computes an aggregate across Data Center assets |
| List all properties with occupancy rate above 90% | Filtered list, ranked |
| Which tenant has the highest ESG score? | Agent finds the top single row |
| What is the weather today? | Declined by the guardrail — off-topic, never reaches the LLM |
| Tell me a joke | Declined — off-topic |

---

## API reference

### `GET /health`

```json
{ "status": "ok", "db_connected": true, "model": "gpt-4o-mini" }
```

### `POST /api/query`

**Headers:** `X-API-Key` (required), `Content-Type: application/json`

**Request:**
```json
{ "question": "Which properties in Bangalore have an ESG score above 85?" }
```

**Response (200):**
```json
{ "answer": "The properties in Bangalore with an ESG score above 85 are...", "query_time_ms": 1423.5 }
```

| Status | Body | Reason |
|---|---|---|
| 400 | `{"error": "Question must not be empty."}` | Empty question |
| 401 | `{"error": "Invalid or missing API key"}` | Bad/missing `X-API-Key` |
| 429 | `{"error": "Rate limit exceeded. Max 5 requests per minute."}` | Too many requests |

---

## Environment variables

| Variable | Description | Default |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI API key | — (required, fails fast at startup if missing) |
| `API_KEY` | Backend auth key | — (required, fails fast at startup if missing) |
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

## Engineering notes / known limitations

Written deliberately, rather than glossed over — naming trade-offs is part of the engineering, not a confession.

- **A real reliability bug, found and fixed.** The SQL agent's constructor was called with a `system_message` keyword argument — which doesn't exist on `create_sql_agent`'s actual signature. Because the function accepts `**kwargs`, the typo was silently swallowed by Pydantic's default `extra="ignore"` behavior instead of raising, so the agent had been running on LangChain's generic default prompt the entire time — including its built-in instruction to hedge with "I don't know" whenever unsure. That's why identical queries would sometimes succeed and sometimes fail. The fix: use the library's actual `prefix=` parameter with a rewritten prompt that keeps the default's safe operational rules (query double-checking, no DML statements, row limits) while adding real domain grounding and removing the hedge instruction — plus modernizing `agent_type` to `"tool-calling"` and raising `max_iterations` as cheap complementary hardening. Verified with 6/6 consistent correct answers post-fix, across bare-metal, HTTP, and the full Docker stack.
- **The API key is a shared secret, not real per-user auth.** `VITE_API_KEY` is baked into the frontend bundle at build time, so it's visible to anyone who opens dev tools — it deters casual abuse and shapes request handling, but it is not an authentication boundary. OpenAI credentials never reach the browser; the app's own `API_KEY` is a different, weaker guarantee than that.
- **Rate limiting is in-memory and per-process.** Fine for a single-instance demo; would need a shared store (e.g. Redis) to hold under multiple workers or horizontal scaling.
- **SQLite is a deliberate choice, not an oversight**, given a fixed, tiny reference dataset. It would be the first thing to change if this dataset grew or needed concurrent writers.
- **This project is a portfolio/demo artifact**, not a hardened production deployment — it's built to show the underlying engineering (agent design, guardrails, debugging, testing, CI) clearly, not to survive adversarial internet traffic.

---

## Project structure

```
RealEstateInsightAgent/
├── backend/
│   ├── main.py               # FastAPI app & routes
│   ├── agent.py               # LangChain SQL agent + guardrails
│   ├── ingest.py               # CSV → SQLite loader
│   ├── auth.py                 # API key dependency
│   ├── rate_limiter.py          # Per-IP sliding-window rate limiting
│   ├── config.py                 # Environment variable loading + fail-fast validation
│   ├── tests/                     # pytest suite (auth, rate limiter, guardrail, API)
│   ├── conftest.py                 # Test fixtures: seeded test DB, dummy env vars
│   ├── requirements.txt              # Production dependencies
│   ├── requirements-dev.txt           # + pytest, for local/CI testing only
│   ├── Dockerfile
│   └── data/properties.csv
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api/queryApi.ts
│   │   ├── components/ (ChatWindow, InputBar, MessageBubble)
│   │   └── types/index.ts
│   ├── .eslintrc.cjs
│   ├── Dockerfile
│   └── nginx.conf
├── .github/workflows/ci.yml    # Backend tests + frontend lint/build, on every push
├── docs/screenshots/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## License

MIT — see [LICENSE](LICENSE).
