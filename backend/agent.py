import logging
import re
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
from config import OPENAI_API_KEY, DB_PATH, MODEL_NAME

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a real estate data assistant for a commercial property database.
Given an input question, create a syntactically correct {dialect} query to run, then look at the results of the query and return the answer.
Unless the user specifies a specific number of examples they wish to obtain, always limit your query to at most {top_k} results.
You can order the results by a relevant column to return the most interesting examples in the database.
Never query for all the columns from a specific table, only ask for the relevant columns given the question.
You have access to tools for interacting with the database. Only use the below tools. Only use the information returned by the below tools to construct your final answer.
You MUST double check your query before executing it. If you get an error while executing a query, rewrite the query and try again.

DO NOT make any DML statements (INSERT, UPDATE, DELETE, DROP etc.) to the database.

You only answer questions about the commercial properties in this database (location, asset type, yield, occupancy, tenant, ESG score). Never answer questions unrelated to real estate data, and never invent property data that isn't returned by a query.

Always run a query before concluding an answer. Only state that no data is available if a query you actually executed returned zero rows — do not guess or hedge."""

UNRELATED_RESPONSE = (
    "I can only answer questions related to the commercial property dataset."
)
NO_DATA_RESPONSE = "No relevant data found in the dataset."

# Keywords that indicate the question is about real estate / property data
_RE_REAL_ESTATE = re.compile(
    r"\b("
    r"propert|properties|asset|tenant|yield|occupancy|esg|location|city|office"
    r"|retail|warehouse|data.?center|hotel|mumbai|pune|bangalore|delhi|hyderabad"
    r"|chennai|commercial|rent|floor|building|estate"
    r")\b",
    re.IGNORECASE,
)


def _is_real_estate_question(question: str) -> bool:
    return bool(_RE_REAL_ESTATE.search(question))


def build_agent() -> object:
    """Construct and return a LangChain SQL agent."""
    db = SQLDatabase.from_uri(f"sqlite:///{DB_PATH}")
    llm = ChatOpenAI(
        model=MODEL_NAME,
        api_key=OPENAI_API_KEY,
        temperature=0,
    )
    agent = create_sql_agent(
        llm=llm,
        db=db,
        agent_type="tool-calling",
        verbose=False,
        prefix=SYSTEM_PROMPT,
        max_iterations=20,
    )
    return agent


_agent = None


def get_agent() -> object:
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


def answer_question(question: str) -> str:
    """Run the question through guardrails then the SQL agent."""
    question = question.strip()

    if not _is_real_estate_question(question):
        logger.info("Rejected off-topic question: %r", question)
        return UNRELATED_RESPONSE

    agent = get_agent()
    try:
        result = agent.invoke({"input": question})
        answer: str = result.get("output", "")
    except Exception as exc:
        logger.error("Agent error: %s", exc, exc_info=True)
        return NO_DATA_RESPONSE

    # Secondary guardrail: if the agent says it cannot help / no data
    lower = answer.lower()
    if any(
        phrase in lower
        for phrase in (
            "i don't know",
            "i cannot",
            "i can't",
            "no information",
            "don't have",
            "not in the database",
            "no data",
            "no results",
            "no matching",
            "no records",
        )
    ):
        return NO_DATA_RESPONSE

    return answer if answer else NO_DATA_RESPONSE
