"""Gradio event handlers. Kept free of layout so they are easy to test."""
import logging
from collections.abc import Iterator

import gradio as gr

from asha_sahayak.inference import InferenceError, run_inference
from asha_sahayak.languages import get_native_name, get_whisper_code, resolve_language
from asha_sahayak.speech import transcribe

logger = logging.getLogger(__name__)


def transcribe_audio(audio_path: str | None, lang_choice: str | None) -> str:
    if not audio_path:
        return ""
    whisper_code = get_whisper_code(resolve_language(lang_choice))
    text = transcribe(audio_path, language_code=whisper_code)
    return text or "⚠ Audio not understood — please try again or type the symptoms instead."


def analyze(image, symptom_text: str | None, lang_choice: str | None) -> Iterator[str]:
    """Generator — yields accumulated text so Gradio streams it live."""
    if image is None:
        yield "⚠ Please upload a patient photo first."
        return

    partial = ""
    try:
        for partial in run_inference(image, symptom_text or "", resolve_language(lang_choice)):
            yield partial
        if not partial.strip():
            yield "⚠ Empty response. Please try again."
    except InferenceError as exc:
        logger.error("Inference error: %s", exc)
        # Keep whatever streamed before the failure, then append the reason.
        yield f"{partial}\n\n⚠ {exc}" if partial else f"⚠ {exc}"
    except Exception:
        logger.exception("Unexpected error during analysis")
        yield "⚠ Unexpected error. Please try again."


def update_placeholder(lang_choice: str | None):
    lang_name = resolve_language(lang_choice)
    native = get_native_name(lang_name)
    return gr.update(placeholder=f"Describe symptoms in {lang_name} ({native}) or any language…")
