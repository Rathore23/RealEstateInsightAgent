import asyncio
import logging
import sqlite3
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import answer_question, get_agent
from auth import verify_api_key
from config import ALLOWED_ORIGINS, DB_PATH, LOG_LEVEL, MODEL_NAME
from rate_limiter import rate_limit

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan: warm up the agent once at startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Warming up LangChain SQL agent…")
    get_agent()
    logger.info("Agent ready.")
    yield


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(title="Real Estate Insight Agent", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    query_time_ms: float


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
def _check_db() -> bool:
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT 1 FROM properties LIMIT 1")
        conn.close()
        return True
    except Exception:
        return False


@app.get("/health")
async def health():
    db_ok = await asyncio.to_thread(_check_db)
    return {"status": "ok", "db_connected": db_ok, "model": MODEL_NAME}


@app.post(
    "/api/query",
    response_model=QueryResponse,
    dependencies=[Depends(verify_api_key), Depends(rate_limit)],
)
async def query_endpoint(body: QueryRequest, request: Request):
    if not body.question or not body.question.strip():
        raise HTTPException(status_code=400, detail={"error": "Question must not be empty."})

    ip = request.client.host if request.client else "unknown"
    logger.info("Query from %s: %r", ip, body.question)

    t0 = time.perf_counter()
    answer = await asyncio.to_thread(answer_question, body.question)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    logger.info("Response in %.1f ms: %r", elapsed_ms, answer[:120])

    return QueryResponse(answer=answer, query_time_ms=round(elapsed_ms, 2))
