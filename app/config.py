import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Tiny .env reader so Windows users don't need to set environment variables by hand."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("PAGEWISE_DATA_DIR", ROOT / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "pagewise.db"

EMBEDDINGS = os.getenv("PAGEWISE_EMBEDDINGS", "tfidf")  # tfidf | semantic
SEMANTIC_MODEL = os.getenv("PAGEWISE_SEMANTIC_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

CHUNK_SIZE = int(os.getenv("PAGEWISE_CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("PAGEWISE_CHUNK_OVERLAP", "150"))
TOP_K = 5
MAX_UPLOAD_MB = 25
