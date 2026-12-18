"""UI callbacks (Gradio must be installed; no server is started)."""
import pytest
from PIL import Image

from asha_sahayak.inference import InferenceError
from asha_sahayak.ui import callbacks


@pytest.fixture
def image():
    return Image.new("RGB", (16, 16), "white")


def _stub_inference(monkeypatch, *, chunks=(), error=None):
    def fake(image, symptom_text, language):
        yield from chunks
        if error:
            raise error
    monkeypatch.setattr(callbacks, "run_inference", fake)


def test_analyze_requires_image():
    assert list(callbacks.analyze(None, "", "English (English)")) == ["⚠ Please upload a patient photo first."]


def test_analyze_streams_chunks_through(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=["a", "ab", "abc"])
    assert list(callbacks.analyze(image, "", "English (English)")) == ["a", "ab", "abc"]


def test_analyze_passes_resolved_language_and_symptoms(monkeypatch, image):
    seen = {}

    def fake(image, symptom_text, language):
        seen.update(symptoms=symptom_text, language=language)
        yield "ok"

    monkeypatch.setattr(callbacks, "run_inference", fake)
    list(callbacks.analyze(image, None, "Hindi (हिन्दी)"))
    assert seen == {"symptoms": "", "language": "Hindi"}


def test_analyze_reports_empty_response(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=[""])
    assert list(callbacks.analyze(image, "", None))[-1] == "⚠ Empty response. Please try again."


def test_analyze_error_before_any_output(monkeypatch, image):
    _stub_inference(monkeypatch, error=InferenceError("Ollama not reachable"))
    assert list(callbacks.analyze(image, "", None)) == ["⚠ Ollama not reachable"]


def test_analyze_error_keeps_partial_output(monkeypatch, image):
    _stub_inference(monkeypatch, chunks=["partial report"], error=InferenceError("Request timed out."))
    assert list(callbacks.analyze(image, "", None))[-1] == "partial report\n\n⚠ Request timed out."


def test_analyze_hides_unexpected_exception_details(monkeypatch, image):
    _stub_inference(monkeypatch, error=KeyError("secret internal detail"))
    out = list(callbacks.analyze(image, "", None))
    assert out == ["⚠ Unexpected error. Please try again."]


def test_transcribe_audio_without_recording_is_empty():
    assert callbacks.transcribe_audio(None, "English (English)") == ""


def test_transcribe_audio_uses_language_code_and_reports_failure(monkeypatch):
    calls = []

    def fake_transcribe(path, language_code=None):
        calls.append(language_code)
        return ""

    monkeypatch.setattr(callbacks, "transcribe", fake_transcribe)
    assert callbacks.transcribe_audio("clip.wav", "Hindi (हिन्दी)").startswith("⚠ Audio not understood")
    assert calls == ["hi"]
