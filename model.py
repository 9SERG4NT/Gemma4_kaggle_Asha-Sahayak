"""Gemma 4 inference: local Ollama (streaming) or Hugging Face Inference API.

Both backends expose the same contract: a generator that yields the
*accumulated* response text (so a Gradio textbox can be replaced in place) and
raises :class:`InferenceError` with a user-presentable message on failure.
"""
import base64
import io
import json
import logging
from collections.abc import Iterator
from dataclasses import dataclass

import requests
from PIL import Image

from config import (
    HF_API_URL,
    HF_MAX_TOKENS,
    HF_MODEL_ID,
    HF_PROVIDER,
    HF_TIMEOUT_SECONDS,
    HF_TOKEN,
    IMAGE_JPEG_QUALITY,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_OPTIONS,
    OLLAMA_STATUS_TIMEOUT_SECONDS,
    OLLAMA_TIMEOUT_SECONDS,
    USE_OLLAMA,
)
from prompts import build_system_prompt, build_user_prompt
from utils import resize_image

logger = logging.getLogger(__name__)


class InferenceError(RuntimeError):
    """A model call failed. The message is safe to show to the end user."""


@dataclass(frozen=True)
class _Request:
    """Everything a backend needs, prepared once from the raw inputs."""

    image_b64: str
    system_prompt: str
    user_prompt: str


def _image_to_base64(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=IMAGE_JPEG_QUALITY)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _prepare(image: Image.Image, symptom_text: str, language: str) -> _Request:
    return _Request(
        image_b64=_image_to_base64(resize_image(image)),
        system_prompt=build_system_prompt(language),
        user_prompt=build_user_prompt(symptom_text),
    )


# ── Ollama (local) ─────────────────────────────────────────────────────────────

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
    req = _prepare(image, symptom_text, language)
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


# ── Hugging Face Inference API (cloud) ─────────────────────────────────────────

def stream_hf(
    image: Image.Image, symptom_text: str = "", language: str = "Marathi"
) -> Iterator[str]:
    """Cloud inference via the HF router (provider: ``HF_PROVIDER``) → Gemma 4 (non-streaming).

    Yields the complete response once, to match :func:`stream_ollama`.
    """
    if not HF_TOKEN:
        raise InferenceError("HF_TOKEN is not set.")

    req = _prepare(image, symptom_text, language)
    payload = {
        "model": f"{HF_MODEL_ID}:{HF_PROVIDER}" if HF_PROVIDER else HF_MODEL_ID,
        "messages": [
            {"role": "system", "content": req.system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{req.image_b64}"}},
                    {"type": "text", "text": req.user_prompt},
                ],
            },
        ],
        "max_tokens": HF_MAX_TOKENS,
    }

    try:
        resp = requests.post(
            HF_API_URL,
            headers={"Authorization": f"Bearer {HF_TOKEN}"},
            json=payload,
            timeout=HF_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
    except requests.exceptions.Timeout as exc:
        raise InferenceError("Request timed out.") from exc
    except requests.exceptions.RequestException as exc:
        logger.error("HF query failed: %s", exc)
        if getattr(exc.response, "status_code", None) == 402:
            raise InferenceError(
                "The cloud demo has used up its inference credits. "
                "Run ASHA Sahayak locally with Ollama, or try again later."
            ) from exc
        raise InferenceError(f"Cloud inference failed: {exc}") from exc
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
        logger.error("Unexpected HF response shape: %s", exc)
        raise InferenceError("Unexpected response from the inference API.") from exc

    yield text


# ── Entry point ────────────────────────────────────────────────────────────────

def run_inference(
    image: Image.Image, symptom_text: str = "", language: str = "Marathi"
) -> Iterator[str]:
    """Run the configured backend (see ``USE_OLLAMA``) and stream accumulated text."""
    backend = stream_ollama if USE_OLLAMA else stream_hf
    return backend(image, symptom_text, language)
