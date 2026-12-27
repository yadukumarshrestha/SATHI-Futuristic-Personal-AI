"""Runtime configuration."""
import os
from pathlib import Path

HOST = os.getenv("SATHI_HOST", "127.0.0.1")
PORT = int(os.getenv("SATHI_PORT", "8765"))
DB_PATH = Path(os.getenv("SATHI_DB_PATH", "data/sathi.sqlite3"))
OLLAMA_URL = os.getenv("SATHI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("SATHI_OLLAMA_MODEL", "qwen2.5:1.5b")

if HOST not in ("127.0.0.1", "localhost", "::1"):
    raise RuntimeError("SATHI starter must bind to localhost only.")
if not (1 <= PORT <= 65535):
    raise ValueError("SATHI_PORT must be between 1 and 65535.")
