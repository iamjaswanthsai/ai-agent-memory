"""Configuration for the AI Agent with Memory."""

from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8002"))
    CHROMA_DIR: Path = PROJECT_ROOT / "data" / "memory_vectors"
    DB_PATH: Path = PROJECT_ROOT / "data" / "sessions.db"

    def __init__(self):
        self.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        self.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not self.GEMINI_API_KEY:
            print("⚠️  WARNING: GEMINI_API_KEY not set.")

settings = Settings()
