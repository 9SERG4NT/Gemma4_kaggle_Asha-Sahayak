"""Hugging Face Inference API backend (non-streaming) — the hosted-demo path."""
import logging
from collections.abc import Iterator

import requests
from PIL import Image

from asha_sahayak.config import (
    HF_API_URL,
    HF_MAX_TOKENS,
    HF_MODEL_ID,
    HF_PROVIDER,
    HF_TIMEOUT_SECONDS,
    HF_TOKEN,
)
from asha_sahayak.inference.errors import InferenceError
from asha_sahayak.inference.request import InferenceRequest

logger = logging.getLogger(__name__)


def stream_hf(
    image: Image.Image, symptom_text: str = "", language: str = "Marathi"
) -> Iterator[str]:
    """Cloud inference via the HF router (provider: ``HF_PROVIDER``) → Gemma 4 (non-streaming).

    Yields the complete response once, to match :func:`stream_ollama`.
    """
    if not HF_TOKEN:
        raise InferenceError("HF_TOKEN is not set.")

    req = InferenceRequest.build(image, symptom_text, language)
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
