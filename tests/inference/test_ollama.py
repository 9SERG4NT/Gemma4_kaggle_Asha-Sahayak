"""Ollama backend with the network mocked — no Ollama needed."""
import json
from unittest.mock import MagicMock

import pytest
import requests
from PIL import Image

from asha_sahayak.inference import ollama
from asha_sahayak.inference.errors import InferenceError


@pytest.fixture
def image():
    return Image.new("RGB", (64, 64), "white")


def _ollama_response(chunks):
    """A context-manager response whose iter_lines yields NDJSON chunks."""
    resp = MagicMock()
    resp.iter_lines.return_value = [json.dumps(c).encode() for c in chunks]
    resp.__enter__.return_value = resp
    return resp


def test_ollama_yields_accumulated_text_and_stops_on_done(monkeypatch, image):
    resp = _ollama_response([
        {"response": "Hel"},
        {"response": "lo"},
        {"response": "", "done": True},
        {"response": "IGNORED"},
    ])
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))

    assert list(ollama.stream_ollama(image, "", "English")) == ["Hel", "Hello", "Hello"]


def test_ollama_payload_carries_prompts_image_and_options(monkeypatch, image):
    post = MagicMock(return_value=_ollama_response([{"response": "x", "done": True}]))
    monkeypatch.setattr(requests, "post", post)

    list(ollama.stream_ollama(image, "fever", "Hindi"))

    payload = post.call_args.kwargs["json"]
    assert "Hindi" in payload["system"]
    assert "fever" in payload["prompt"]
    assert len(payload["images"]) == 1
    assert payload["options"] == ollama.OLLAMA_OPTIONS
    assert payload["stream"] is True


def test_ollama_connection_error_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(
        requests, "post", MagicMock(side_effect=requests.exceptions.ConnectionError())
    )
    with pytest.raises(InferenceError, match="ollama serve"):
        list(ollama.stream_ollama(image))


def test_ollama_timeout_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(
        requests, "post", MagicMock(side_effect=requests.exceptions.Timeout())
    )
    with pytest.raises(InferenceError, match="timed out"):
        list(ollama.stream_ollama(image))


def test_ollama_bad_json_becomes_inference_error(monkeypatch, image):
    resp = MagicMock()
    resp.iter_lines.return_value = [b"not json"]
    resp.__enter__.return_value = resp
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError):
        list(ollama.stream_ollama(image))


def test_ollama_error_chunk_becomes_inference_error(monkeypatch, image):
    resp = _ollama_response([{"error": "model 'gemma4:e4b' not found"}])
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError, match="not found"):
        list(ollama.stream_ollama(image))


def _tags(*names):
    resp = MagicMock()
    resp.json.return_value = {"models": [{"name": n} for n in names]}
    return resp


def test_ollama_status_ready(monkeypatch):
    monkeypatch.setattr(requests, "get", MagicMock(return_value=_tags(f"{ollama.OLLAMA_MODEL}")))
    assert ollama.ollama_status() == (True, "ready")


def test_ollama_status_model_missing(monkeypatch):
    monkeypatch.setattr(requests, "get", MagicMock(return_value=_tags("other:1b")))
    ok, msg = ollama.ollama_status()
    assert ok is True and "not pulled" in msg


def test_ollama_status_unreachable(monkeypatch):
    monkeypatch.setattr(requests, "get", MagicMock(side_effect=requests.exceptions.ConnectionError()))
    assert ollama.ollama_status() == (False, "not reachable")
