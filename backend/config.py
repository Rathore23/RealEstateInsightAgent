import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
API_KEY: str = os.environ.get("API_KEY", "")
DATABASE_URL: str = os.environ.get("DATABASE_URL", "sqlite:///./properties.db")
DB_PATH: str = os.environ.get("DB_PATH", "./properties.db")
CSV_PATH: str = os.environ.get("CSV_PATH", "./data/properties.csv")
ALLOWED_ORIGINS: list[str] = os.environ.get("ALLOWED_ORIGINS", "*").split(",")
RATE_LIMIT_REQUESTS: int = int(os.environ.get("RATE_LIMIT_REQUESTS", "5"))
RATE_LIMIT_WINDOW: int = int(os.environ.get("RATE_LIMIT_WINDOW", "60"))
MODEL_NAME: str = os.environ.get("MODEL_NAME", "gpt-4o-mini")
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
