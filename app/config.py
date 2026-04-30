from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "domain_docs"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

MAX_SOURCE_DOCUMENTS = 50

CHUNK_SIZE = 800
CHUNK_OVERLAP = 80
MAX_CHUNKS_PER_DOCUMENT = 120
RETRIEVAL_K = 8
EMBEDDING_BATCH_SIZE = 32

DEMO_MODE = False
ENABLE_QUERY_CACHE = True
ENABLE_IMAGE_CACHE = True
ENABLE_SCHOLARLY_CACHE = True

VISUAL_CACHE_DIR = BASE_DIR / "data" / "visual_cache"
VISUAL_DIR = BASE_DIR / "data" / "visuals"
EXPORT_DIR = BASE_DIR / "data" / "exports"
WORKSPACE_DIR = BASE_DIR / "data" / "workspaces"
IMPORTED_SOURCES_DIR = BASE_DIR / "data" / "imported_sources"

MEMORY_DIR = BASE_DIR / "data" / "memory"
SESSION_MEMORY_PATH = MEMORY_DIR / "session_memory.json"

VECTOR_DB_DIR = BASE_DIR / "data" / "vector_db"

EVAL_DIR = BASE_DIR / "data" / "evaluation"
EVAL_HISTORY_PATH = EVAL_DIR / "eval_history.json"