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
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

# Primary LLM is retried this many times before falling back to the local model.
LLM_PRIMARY_RETRIES = 1

# Fallback LLM is retried this many times before giving up entirely - Ollama
# has been observed to transiently 500 (e.g. mid model load/unload).
LLM_FALLBACK_RETRIES = 1

# Caps how many LLM calls an agent (Claim/Evidence) fans out concurrently,
# so a paper with many sections/claims doesn't spawn unbounded threads or
# burst past Gemini's per-minute rate limit any harder than necessary.
MAX_PARALLEL_LLM_CALLS = 5

# Section heading detection: a line is treated as a heading (in addition to
# numbered/known-alias matches) if its font size is at least this many times
# the document's own body-text baseline, or if it's bold and at least this
# ratio. These are advisory ranges informed by common style-guide conventions
# (e.g. IEEE/ACM headings typically run noticeably larger and/or bold relative
# to body text), not hardcoded absolute pt values - real papers vary a lot in
# formatting, so relative-to-the-paper's-own-body-text is what generalizes.
HEADING_MIN_SIZE_RATIO = 1.15
BOLD_HEADING_MIN_SIZE_RATIO = 1.0
