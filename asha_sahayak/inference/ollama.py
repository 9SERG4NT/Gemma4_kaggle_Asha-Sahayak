"""Local Ollama backend (streaming) — the offline path."""
import json
import logging
from collections.abc import Iterator

import requests
from PIL import Image

from asha_sahayak.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_OPTIONS,
    OLLAMA_STATUS_TIMEOUT_SECONDS,
    OLLAMA_TIMEOUT_SECONDS,
)
from asha_sahayak.inference.errors import InferenceError
from asha_sahayak.inference.request import InferenceRequest

logger = logging.getLogger(__name__)


def ollama_status() -> tuple[bool, str]:
    """Return (reachable, human-readable status) for the local Ollama server."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=OLLAMA_STATUS_TIMEOUT_SECONDS)
        models = [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        return False, "not reachable"
    ready = any(OLLAMA_MODEL in name for name in models)
    return True, "ready" if ready else "connected — model not pulled"


def stream_ollama(
    image: Image.Image, symptom_text: str = "", language: str = "Marathi"
) -> Iterator[str]:
    """Stream tokens from Ollama, yielding the accumulated text after each chunk."""
    req = InferenceRequest.build(image, symptom_text, language)
    payload = {
        "model": OLLAMA_MODEL,
        "system": req.system_prompt,
        "prompt": req.user_prompt,
        "images": [req.image_b64],
        "stream": True,
        "options": OLLAMA_OPTIONS,
    }

    accumulated = ""
    try:
        with requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            stream=True,
            timeout=OLLAMA_TIMEOUT_SECONDS,
        ) as resp:
            resp.raise_for_status()
            for raw_line in resp.iter_lines():
                if not raw_line:
                    continue
                chunk = json.loads(raw_line)
                if "error" in chunk:  # e.g. model not pulled, out of memory
                    raise InferenceError(f"Ollama error: {chunk['error']}")
                accumulated += chunk.get("response", "")
                yield accumulated
                if chunk.get("done"):
                    break
    except requests.exceptions.ConnectionError as exc:
        raise InferenceError(f"Ollama not reachable at {OLLAMA_BASE_URL}. Run: ollama serve") from exc
    except requests.exceptions.Timeout as exc:
        raise InferenceError("Request timed out.") from exc
    except (requests.exceptions.RequestException, ValueError) as exc:
        logger.error("Ollama stream error: %s", exc)
        raise InferenceError(f"Error: {exc}") from exc
