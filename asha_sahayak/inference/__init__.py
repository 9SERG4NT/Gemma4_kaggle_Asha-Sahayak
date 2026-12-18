"""Gemma 4 inference: local Ollama (streaming) or the Hugging Face Inference API.

Both backends expose the same contract: a generator that yields the
*accumulated* response text (so a Gradio textbox can be replaced in place) and
raises :class:`InferenceError` with a user-presentable message on failure.
"""
from collections.abc import Iterator

from PIL import Image

from asha_sahayak.config import USE_OLLAMA
from asha_sahayak.inference.errors import InferenceError
from asha_sahayak.inference.huggingface import stream_hf
from asha_sahayak.inference.ollama import ollama_status, stream_ollama

__all__ = ["InferenceError", "ollama_status", "run_inference", "stream_hf", "stream_ollama"]


def run_inference(
    image: Image.Image, symptom_text: str = "", language: str = "Marathi"
) -> Iterator[str]:
    """Run the configured backend (see ``USE_OLLAMA``) and stream accumulated text."""
    backend = stream_ollama if USE_OLLAMA else stream_hf
    return backend(image, symptom_text, language)
