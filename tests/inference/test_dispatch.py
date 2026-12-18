"""run_inference picks the backend from USE_OLLAMA."""
import pytest
from PIL import Image

from asha_sahayak import inference


@pytest.fixture
def image():
    return Image.new("RGB", (64, 64), "white")


@pytest.mark.parametrize("use_ollama, expected", [(True, "ollama"), (False, "hf")])
def test_run_inference_dispatches_on_use_ollama(monkeypatch, image, use_ollama, expected):
    monkeypatch.setattr(inference, "USE_OLLAMA", use_ollama)
    monkeypatch.setattr(inference, "stream_ollama", lambda *a: iter(["ollama"]))
    monkeypatch.setattr(inference, "stream_hf", lambda *a: iter(["hf"]))
    assert list(inference.run_inference(image)) == [expected]
