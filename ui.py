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
<svg width="120" height="120" viewBox="0 0 92 92" aria-hidden="true">
  <circle cx="46" cy="46" r="40" fill="none" stroke="#BBF7D0" stroke-opacity="0.5" stroke-width="1.5"/>
  <path d="M38 20h16v18h18v16H54v18H38V54H20V38h18z" fill="#86EFAC" stroke="#86EFAC"
        stroke-width="6" stroke-linejoin="round"/>
</svg>
"""

# Inserted into <head> unmodified. Gradio scopes the `css=` stylesheet to its
# inner .contain box, so rules for the page shell around it must live here.
PAGE_HEAD = """
<style>
  @media (max-width: 640px) {
    gradio-app main.fillable { padding-left: 12px !important; padding-right: 12px !important; }
  }
</style>
"""

# Phones stack the columns, so after Analyze bring the report into view.
_SCROLL_TO_REPORT_JS = """
() => {
  if (window.innerWidth < 960) {
    document.getElementById("report-col")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
"""

# Light-green buttons everywhere (Gradio's own buttons included).
_THEME = gr.themes.Soft(
    primary_hue="green",
    secondary_hue="green",
    neutral_hue="gray",
    font=["Inter", "ui-sans-serif", "system-ui"],
).set(
    button_primary_background_fill="#86EFAC",
    button_primary_background_fill_hover="#4ADE80",
    button_primary_text_color="#04241A",
    button_primary_border_color="#86EFAC",
    button_secondary_background_fill="#DCFCE7",
    button_secondary_background_fill_hover="#BBF7D0",
    button_secondary_text_color="#0F5132",
    button_secondary_border_color="#BBF7D0",
    input_border_color="#E1EAE4",
    input_border_color_focus="#4ADE80",
    block_radius="18px",
)


# ── Header ─────────────────────────────────────────────────────────────────────

def make_header(backend_ok: bool, backend_msg: str) -> str:
    """Render the hero: title, status chips and the 3D icon slot."""
    dot_class = "dot-online" if backend_ok else "dot-offline"
    if USE_OLLAMA:
        backend, model_name, mode = "Ollama", OLLAMA_MODEL, "Offline-first"
    else:
        backend, model_name, mode = "Cloud", "Gemma 4 31B", "Hosted demo"
    return f"""
<div id="app-header">
  <div class="header-text">
    <span class="header-eyebrow"><span class="eyebrow-dot"></span>Gemma 4 · Community health</span>
    <div class="header-title">ASHA Sahayak</div>
    <div class="header-title-native">आशा सहायक · AI triage for frontline health workers</div>
    <div class="header-subtitle">
      Snap a photo, describe the symptoms by text or voice, and get first-aid steps and a clear
      referral decision, in the worker's own language.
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

def _step_head(step: int, title: str, hint: str = "") -> None:
    """Numbered step heading for the input panel."""
    hint_html = f'<span class="section-hint">{hint}</span>' if hint else ""
    gr.HTML(
        f'<div class="section-head"><span class="step">{step}</span>'
        f'<span class="section-label">{title}</span>{hint_html}</div>'
    )


def build_demo() -> gr.Blocks:
    """Construct the Gradio app. With Ollama, probes the server once for the header."""
    choices = get_dropdown_choices()
    # The hosted demo never talks to Ollama, so don't probe (or report) it there.
    backend_ok, backend_msg = ollama_status() if USE_OLLAMA else (True, "ready")

    with gr.Blocks(
        title="ASHA Sahayak — AI Health Triage",
        theme=_THEME,
        css=CSS_PATH.read_text(encoding="utf-8"),
        js=HERO_JS_PATH.read_text(encoding="utf-8"),
        head=PAGE_HEAD,
    ) as demo:

        # The sample cards sit above the form, but gr.Examples needs the input
        # components first: create them unrendered here, place them below.
        lang_dropdown = gr.Dropdown(
            choices=choices,
            value=get_default_choice(),
            label="",
            show_label=False,
            elem_classes=["lang-dropdown"],
            render=False,
        )
        image_input = gr.Image(
            label="",
            show_label=False,
            type="pil",
            sources=["upload", "webcam"],
            # Not mirror_webcam=False: Gradio 5.50 crashes on it when an example loads.
            webcam_options=gr.WebcamOptions(mirror=False),
            height=280,
            elem_classes=["patient-image"],
            render=False,
        )
        symptom_input = gr.Textbox(
            label="",
            show_label=False,
            placeholder="Describe symptoms in the selected language or any language…",
            lines=3,
            render=False,
        )

        gr.HTML(make_header(backend_ok, backend_msg))

        # Sample cases: a row of photo cards (swipeable on phones).
        gr.HTML(
            '<div class="block-title"><span class="title">Try a sample case</span>'
            '<span class="sub">Real photos · tap one to load it into the form</span></div>'
        )
        gr.Examples(
            examples=EXAMPLES,
            inputs=[image_input, symptom_input, lang_dropdown],
            label="Sample cases",
            examples_per_page=len(EXAMPLES),
            elem_id="examples",
        )

        with gr.Row(equal_height=False, elem_id="workspace"):

            # Inputs: three numbered steps, then Analyze.
            with gr.Column(scale=5, min_width=320, elem_id="input-col"):
                with gr.Column(elem_id="lang-panel"):
                    _step_head(1, "Report language", f"{len(choices)} available")
                    lang_dropdown.render()

                with gr.Group(elem_classes=["input-card"]):
                    _step_head(2, "Patient photo", "Upload or use the camera")
                    image_input.render()

                with gr.Group(elem_classes=["input-card"]):
                    _step_head(3, "Symptoms", "Optional · type or speak")
                    symptom_input.render()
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
                    "Analyze patient  →",
                    elem_id="analyze-btn",
                    variant="primary",
                )

            # Output
            with gr.Column(scale=6, min_width=320, elem_id="report-col"):
                with gr.Group(elem_classes=["output-card"]):
                    gr.HTML(
                        '<div class="report-head"><div>'
                        '<div class="section-label">Triage report</div>'
                        '<div class="report-sub">Observation · First aid · Referral decision</div>'
                        '</div><span class="report-pill">Gemma 4</span></div>'
                    )
                    output_box = gr.Textbox(
                        label="",
                        show_label=False,
                        lines=22,
                        max_lines=32,
                        interactive=False,
                        elem_id="output-box",
                        placeholder=OUTPUT_PLACEHOLDER,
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
        analyze_btn.click(fn=None, js=_SCROLL_TO_REPORT_JS)
        lang_dropdown.change(
            fn=update_placeholder,
            inputs=[lang_dropdown],
            outputs=[symptom_input],
        )

    return demo
