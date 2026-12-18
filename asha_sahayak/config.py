"""Central configuration: environment-driven settings plus tuning constants."""
import os
from pathlib import Path

from dotenv import load_dotenv

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"

load_dotenv(PROJECT_ROOT / ".env")


def _env_bool(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() == "true"


# ── Runtime switch ─────────────────────────────────────────────────────────────
# USE_OLLAMA=true  → local Ollama (offline, default)
# USE_OLLAMA=false → Hugging Face Inference API (HF Spaces)
USE_OLLAMA = _env_bool("USE_OLLAMA", "true")

# ── Ollama (local) ─────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma4:e4b")
OLLAMA_OPTIONS = {
    "num_ctx": 4096,      # small context window — massive speedup vs. the 131k default
    "num_predict": 450,   # cap output at ~450 tokens
    "num_gpu": 99,        # offload every layer that fits in VRAM
    "temperature": 0.3,   # more deterministic / structured output
}
OLLAMA_TIMEOUT_SECONDS = 300
OLLAMA_STATUS_TIMEOUT_SECONDS = 3

# ── Hugging Face Inference API (cloud fallback) ────────────────────────────────
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_MODEL_ID = os.getenv("HF_MODEL_ID", "google/gemma-4-31B-it")
# Provider the HF router sends requests to. featherless-ai is the cheapest provider
# for Gemma 4 31B and one of the fastest. Use "cheapest" or "fastest" for HF's
# automatic choice, or "" to let HF decide.
HF_PROVIDER = os.getenv("HF_PROVIDER", "featherless-ai")
# OpenAI-compatible router. The old per-provider URLs (/featherless-ai/v1/...)
# were retired and now return 400.
HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
HF_MAX_TOKENS = 500
HF_TIMEOUT_SECONDS = 300

# ── Speech-to-text ─────────────────────────────────────────────────────────────
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "small")

# ── Images ─────────────────────────────────────────────────────────────────────
MAX_IMAGE_DIMENSION = 1024  # pixels; Gemma 4 E4B handles up to this efficiently
IMAGE_JPEG_QUALITY = 85

# ── Gradio server ──────────────────────────────────────────────────────────────
GRADIO_SERVER_PORT = int(os.getenv("GRADIO_SERVER_PORT", "7860"))
GRADIO_SHARE = _env_bool("GRADIO_SHARE", "false")
