"""Tests for the UI callbacks and header (Gradio must be installed; no server is started)."""
import pytest
from PIL import Image

import ui
from languages import LANGUAGES
from model import InferenceError


@pytest.fixture
def image():
    return Image.new("RGB", (16, 16), "white")


def _stub_inference(monkeypatch, *, chunks=(), error=None):
    def fake(image, symptom_text, language):
        yield from chunks
        if error:
            raise error
    monkeypatch.setattr(ui, "run_inference", fake)


def test_analyze_requires_image():
    assert list(ui.analyze(None, "", "English (English)")) == ["⚠ Please upload a patient photo first."]


def test_analyze_streams_chunks_through(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=["a", "ab", "abc"])
    assert list(ui.analyze(image, "", "English (English)")) == ["a", "ab", "abc"]


def test_analyze_passes_resolved_language_and_symptoms(monkeypatch, image):
    seen = {}

    def fake(image, symptom_text, language):
        seen.update(symptoms=symptom_text, language=language)
        yield "ok"

    monkeypatch.setattr(ui, "run_inference", fake)
    list(ui.analyze(image, None, "Hindi (हिन्दी)"))
    assert seen == {"symptoms": "", "language": "Hindi"}


def test_analyze_reports_empty_response(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=[""])
    assert list(ui.analyze(image, "", None))[-1] == "⚠ Empty response. Please try again."


def test_analyze_error_before_any_output(monkeypatch, image):
    _stub_inference(monkeypatch, error=InferenceError("Ollama not reachable"))
    assert list(ui.analyze(image, "", None)) == ["⚠ Ollama not reachable"]


def test_analyze_error_keeps_partial_output(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=["partial report"], error=InferenceError("Request timed out."))
    assert list(ui.analyze(image, "", None))[-1] == "partial report\n\n⚠ Request timed out."


def test_analyze_hides_unexpected_exception_details(monkeypatch, image):
    _stub_inference(monkeypatch, error=KeyError("secret internal detail"))
    out = list(ui.analyze(image, "", None))
    assert out == ["⚠ Unexpected error. Please try again."]


def test_transcribe_audio_without_recording_is_empty():
    assert ui.transcribe_audio(None, "English (English)") == ""


def test_transcribe_audio_uses_language_code_and_reports_failure(monkeypatch):
    calls = []

    def fake_transcribe(path, language_code=None):
        calls.append(language_code)
        return ""

    monkeypatch.setattr(ui, "transcribe", fake_transcribe)
    assert ui.transcribe_audio("clip.wav", "Hindi (हिन्दी)").startswith("⚠ Audio not understood")
    assert calls == ["hi"]


def test_header_language_count_tracks_registry():
    assert f"{len(LANGUAGES)} Languages" in ui.make_header(True, "ready")


@pytest.mark.parametrize("ok, dot", [(True, "dot-online"), (False, "dot-offline")])
def test_header_status_dot(ok, dot):
    assert dot in ui.make_header(ok, "msg")


def test_stylesheet_ships_with_the_app():
    css = ui.CSS_PATH.read_text(encoding="utf-8")
    for selector in ("#app-header", "#status-bar", ".header-title", ".status-item", "#lang-panel"):
        assert selector in css
