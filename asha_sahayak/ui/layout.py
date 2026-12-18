"""Assembles the Gradio Blocks app. ``build_demo()`` is the only public entry."""
import gradio as gr

from asha_sahayak.config import ASSETS_DIR, USE_OLLAMA
from asha_sahayak.inference import ollama_status
from asha_sahayak.languages import get_default_choice, get_dropdown_choices
from asha_sahayak.ui.callbacks import analyze, transcribe_audio, update_placeholder
from asha_sahayak.ui.content import (
    DISCLAIMER_HTML,
    EXAMPLES,
    OUTPUT_PLACEHOLDER,
    PAGE_HEAD,
    SCROLL_TO_REPORT_JS,
)
from asha_sahayak.ui.header import make_header
from asha_sahayak.ui.theme import THEME

CSS_PATH = ASSETS_DIR / "styles.css"
# Runs in the browser once the UI mounts: keeps the light theme and draws the
# 3D header. It degrades to a static icon when WebGL or the CDN is unavailable.
HERO_JS_PATH = ASSETS_DIR / "hero3d.js"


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
        theme=THEME,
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
        analyze_btn.click(fn=None, js=SCROLL_TO_REPORT_JS)
        lang_dropdown.change(
            fn=update_placeholder,
            inputs=[lang_dropdown],
            outputs=[symptom_input],
        )

    return demo
