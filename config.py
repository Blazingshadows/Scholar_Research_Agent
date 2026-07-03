import os

from dotenv import load_dotenv

load_dotenv()

PRIMARY_LLM = "gemini-2.5-flash"
PREMIUM_LLM = "claude-sonnet-4-5"
FALLBACK_LLM = "qwen3:14b"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"

CHROMA_PERSIST_DIR = "./chroma_db"
CHROMA_KNOWLEDGE_BASE_COLLECTION = "knowledge_base"
CHROMA_ANALYSIS_MEMORY_COLLECTION = "analysis_memory"
CHROMA_REPORT_CACHE_COLLECTION = "report_cache"

TOP_K_RETRIEVAL = 5

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Primary LLM is retried this many times before falling back to the local model.
LLM_PRIMARY_RETRIES = 1

# Fallback LLM is retried this many times before giving up entirely - Ollama
# has been observed to transiently 500 (e.g. mid model load/unload).
LLM_FALLBACK_RETRIES = 1

# Caps how many LLM calls an agent (Claim/Evidence) fans out concurrently,
# so a paper with many sections/claims doesn't spawn unbounded threads or
# burst past Gemini's per-minute rate limit any harder than necessary.
MAX_PARALLEL_LLM_CALLS = 5
