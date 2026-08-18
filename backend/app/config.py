# app/config.py
import os
from functools import lru_cache

class Settings:
    """Configuration. INVENTORY_DOC_ID and JWT_SECRET are required and have no
    defaults on purpose — a missing one should stop the app, not silently ship a
    placeholder signing key into production."""
    # Google Sheets document ID and sheet names
    INVENTORY_DOC_ID: str = os.environ["INVENTORY_DOC_ID"]
    INVENTORY_SHEET_NAME: str = os.getenv("INVENTORY_SHEET_NAME", "products")
    EMAILS_SHEET_NAME: str = os.getenv("EMAILS_SHEET_NAME", "emails")
    JWT_SECRET: str = os.environ["JWT_SECRET"]
    # OpenAI / LLM settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "")  # your custom lambda base URL if needed
    LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "gpt-4")

    # Low stock threshold for dashboard
    LOW_STOCK_THRESHOLD: int = int(os.getenv("LOW_STOCK_THRESHOLD", "5"))

@lru_cache
def get_settings() -> Settings:
    return Settings()