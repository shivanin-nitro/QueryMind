"""
QueryMind AI — Configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── LLM Settings ───────────────────────────────────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")  # groq | ollama | openai
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

# ─── App Settings ───────────────────────────────────────────────
APP_TITLE = "QueryMind AI"
APP_SUBTITLE = "Ask your data anything — in plain English"
MAX_UPLOAD_SIZE_MB = 200
MAX_ROWS_PREVIEW = 500
QUERY_TIMEOUT_SECONDS = 120

# ─── Supported Data Sources ─────────────────────────────────────
DATA_SOURCES = {
    "csv": {"label": "CSV File", "icon": "📄", "type": "file"},
    "xlsx": {"label": "Excel File", "icon": "📊", "type": "file"},
    "clickhouse": {"label": "ClickHouse", "icon": "🏠", "type": "database"},
    "postgresql": {"label": "PostgreSQL", "icon": "🐘", "type": "database"},
    "mysql": {"label": "MySQL", "icon": "🐬", "type": "database"},
    "redshift": {"label": "Amazon Redshift", "icon": "🔴", "type": "database"},
}

# ─── Chart Color Palette ────────────────────────────────────────
CHART_COLORS = [
    "#6366f1", "#8b5cf6", "#a855f7", "#d946ef",
    "#ec4899", "#f43f5e", "#ef4444", "#f97316",
    "#eab308", "#22c55e", "#14b8a6", "#06b6d4",
    "#3b82f6", "#2563eb",
]
