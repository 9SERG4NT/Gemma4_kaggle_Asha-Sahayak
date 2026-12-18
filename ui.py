"""Gradio UI: header, callbacks and layout. ``build_demo()`` assembles the app."""
import logging
from collections.abc import Iterator
from pathlib import Path

import gradio as gr

from audio import transcribe
from config import OLLAMA_MODEL, USE_OLLAMA
from languages import (
    LANGUAGES,
    get_default_choice,
    get_dropdown_choices,
    get_native_name,
    get_whisper_code,
    resolve_language,
)
from model import InferenceError, ollama_status, run_inference

logger = logging.getLogger(__name__)

ASSETS_DIR = Path(__file__).parent / "assets"
CSS_PATH = ASSETS_DIR / "styles.css"
# Runs in the browser once the UI mounts: keeps the light theme and draws the
# 3D header. It degrades to a static icon when WebGL or the CDN is unavailable.
HERO_JS_PATH = ASSETS_DIR / "hero3d.js"

# (image, symptom text, dropdown choice). Symptom text may be in any language.
# Image credits: demo/sample_images/CREDITS.md
EXAMPLES = [
    ["demo/sample_images/dog_bite.jpg",
     "कुत्र्याने हातावर चावा घेतला, जखमेतून थोडे रक्त येत आहे.",
     "Marathi (मराठी)"],
    ["demo/sample_images/burn_blister.jpg",
     "गरम तेल से हाथ जल गया, बड़ा छाला बन गया है।",
     "Hindi (हिन्दी)"],
    ["demo/sample_images/chickenpox.jpg",
     "৫ বছরের শিশু, দুই দিন ধরে জ্বর আর পেটে চুলকানিযুক্ত ফুসকুড়ি।",
     "Bengali (বাংলা)"],
    ["demo/sample_images/ringworm.jpg",
     "கையில் வட்ட வடிவ அரிப்பு தடிப்பு, இரண்டு வாரமாக பெரிதாகிறது.",
     "Tamil (தமிழ்)"],
    ["demo/sample_images/scabies.jpg",
     "Itchy rash on the hand and between the fingers, worse at night. Children at home are itching too.",
     "Telugu (తెలుగు)"],
    ["demo/sample_images/jaundice_eyes.jpg",
     "Eyes yellow for 5 days, dark urine, no appetite, feels weak.",
     "Gujarati (ગુજરાતી)"],
    ["demo/sample_images/cellulitis_infection.jpg",
     "Leg is swollen, red, warm and painful since yesterday, mild fever.",
     "English (English)"],
]

OUTPUT_PLACEHOLDER = (
    "Add a photo and press Analyze.\n\n"
    "The report appears here in the selected language, in three parts:\n"
    "  • What I observe\n"
    "  • Immediate first aid\n"
    "  • Is urgent referral needed?"
)

DISCLAIMER_HTML = """
<div id="disclaimer">
  <strong>Triage aid only.</strong> ASHA Sahayak does not replace a medical diagnosis. Refer serious
  or uncertain cases to a trained provider or the nearest health centre. Running locally via Ollama,
  no patient data leaves the device.
</div>
"""

# Shown until (or instead of) the WebGL cross in assets/hero3d.js.
_HERO_FALLBACK_SVG = """
<svg width="92" height="92" viewBox="0 0 92 92" aria-hidden="true">
  <circle cx="46" cy="46" r="40" fill="none" stroke="#8FCBA8" stroke-width="1.5"/>
  <path d="M38 20h16v18h18v16H54v18H38V54H20V38h18z" fill="#1B6B45" stroke="#1B6B45"
        stroke-width="6" stroke-linejoin="round"/>
</svg>
"""


# ── Header ─────────────────────────────────────────────────────────────────────

def make_header(backend_ok: bool, backend_msg: str) -> str:
    """Render the header: title, status chips and the 3D icon slot."""
    dot_class = "dot-online" if backend_ok else "dot-offline"
    if USE_OLLAMA:
        backend, model_name, mode = "Ollama", OLLAMA_MODEL, "Offline-first"
    else:
        backend, model_name, mode = "Cloud", "Gemma 4 31B", "Hosted demo"
    return f"""
<div id="app-header">
  <div class="header-text">
    <div class="header-eyebrow">Community health · Triage assistant</div>
    <div class="header-title">
      ASHA Sahayak<span class="header-title-native">आशा सहायक</span>
    </div>
    <div class="header-subtitle">
      A photo and a few words in, first aid and referral advice out — in the worker's own language.
    </div>
    <div id="status-bar">
      <span class="status-item"><span class="{dot_class}"></span>{backend}: <strong>{backend_msg}</strong></span>
      <span class="status-item">Model: <strong>{model_name}</strong></span>
      <span class="status-item">{len(LANGUAGES)} Languages</span>
      <span class="status-item">{mode}</span>
    </div>
  </div>
  <div id="hero3d" aria-hidden="true"><div class="hero-fallback">{_HERO_FALLBACK_SVG}</div></div>
</div>
"""


# ── Callbacks ──────────────────────────────────────────────────────────────────

def transcribe_audio(audio_path: str | None, lang_choice: str | None) -> str:
    if not audio_path:
        return ""
    whisper_code = get_whisper_code(resolve_language(lang_choice))
    text = transcribe(audio_path, language_code=whisper_code)
    return text or "⚠ Audio not understood — please try again or type symptoms below."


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


# ── Layout ─────────────────────────────────────────────────────────────────────

def _section_label(text: str) -> None:
    gr.HTML(f'<div class="section-label">{text}</div>')


def build_demo() -> gr.Blocks:
    """Construct the Gradio app. With Ollama, probes the server once for the header."""
    choices = get_dropdown_choices()
    # The hosted demo never talks to Ollama, so don't probe (or report) it there.
    backend_ok, backend_msg = ollama_status() if USE_OLLAMA else (True, "ready")

    with gr.Blocks(
        title="ASHA Sahayak — AI Health Triage",
        theme=gr.themes.Soft(
            primary_hue="green",
            secondary_hue="green",
            neutral_hue="gray",
            font=["Inter", "ui-sans-serif", "system-ui"],
        ),
        css=CSS_PATH.read_text(encoding="utf-8"),
        js=HERO_JS_PATH.read_text(encoding="utf-8"),
    ) as demo:

        gr.HTML(make_header(backend_ok, backend_msg))

        with gr.Row(equal_height=False):

            # Inputs
            with gr.Column(scale=5, min_width=320):
                with gr.Column(elem_id="lang-panel"):
                    _section_label(f"Report language · {len(choices)} available")
                    lang_dropdown = gr.Dropdown(
                        choices=choices,
                        value=get_default_choice(),
                        label="",
                        show_label=False,
                        elem_classes=["lang-dropdown"],
                    )

                with gr.Group(elem_classes=["input-card"]):
                    _section_label("Patient photo")
                    image_input = gr.Image(
                        label="",
                        show_label=False,
                        type="pil",
                        sources=["upload", "webcam"],
                        # Not mirror_webcam=False: Gradio 5.50 crashes on it when an example loads.
                        webcam_options=gr.WebcamOptions(mirror=False),
                        height=260,
                        elem_classes=["patient-image"],
                    )

                with gr.Group(elem_classes=["input-card"]):
                    _section_label("Symptoms · optional")
                    symptom_input = gr.Textbox(
                        label="",
                        show_label=False,
                        placeholder="Describe symptoms in the selected language or any language…",
                        lines=3,
                    )
                    audio_input = gr.Audio(
                        label="",
                        show_label=False,
                        sources=["microphone"],
                        type="filepath",
                    )
                    transcribe_btn = gr.Button(
                        "Transcribe voice note",
                        elem_id="transcribe-btn",
                        size="sm",
                    )

                analyze_btn = gr.Button(
                    "Analyze",
                    elem_id="analyze-btn",
                    variant="primary",
                )

            # Output
            with gr.Column(scale=6, min_width=360):
                with gr.Group(elem_classes=["output-card"]):
                    _section_label("Triage report")
                    output_box = gr.Textbox(
                        label="",
                        show_label=False,
                        lines=24,
                        max_lines=32,
                        interactive=False,
                        elem_id="output-box",
                        placeholder=OUTPUT_PLACEHOLDER,
                    )

        gr.Examples(
            examples=EXAMPLES,
            inputs=[image_input, symptom_input, lang_dropdown],
            label="Sample cases · click one to load it",
            examples_per_page=len(EXAMPLES),
            elem_id="examples",
        )

        gr.HTML(DISCLAIMER_HTML)

        # Events
        transcribe_btn.click(
            fn=transcribe_audio,
            inputs=[audio_input, lang_dropdown],
            outputs=[symptom_input],
        )
        analyze_btn.click(
            fn=analyze,
            inputs=[image_input, symptom_input, lang_dropdown],
            outputs=[output_box],
        )
        lang_dropdown.change(
            fn=update_placeholder,
            inputs=[lang_dropdown],
            outputs=[symptom_input],
        )

    return demo
