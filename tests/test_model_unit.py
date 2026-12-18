"""Unit tests for model.py with the network mocked — no Ollama or HF token needed."""
import json
from unittest.mock import MagicMock

import pytest
import requests
from PIL import Image

import model
from model import InferenceError


@pytest.fixture
def image():
    return Image.new("RGB", (64, 64), "white")


def _ollama_response(chunks):
    """A context-manager response whose iter_lines yields NDJSON chunks."""
    resp = MagicMock()
    resp.iter_lines.return_value = [json.dumps(c).encode() for c in chunks]
    resp.__enter__.return_value = resp
    return resp


# ── Ollama ─────────────────────────────────────────────────────────────────────

def test_ollama_yields_accumulated_text_and_stops_on_done(monkeypatch, image):
    resp = _ollama_response([
        {"response": "Hel"},
        {"response": "lo"},
        {"response": "", "done": True},
        {"response": "IGNORED"},
    ])
    monkeypatch.setattr(model.requests, "post", MagicMock(return_value=resp))

    assert list(model.stream_ollama(image, "", "English")) == ["Hel", "Hello", "Hello"]


def test_ollama_payload_carries_prompts_image_and_options(monkeypatch, image):
    post = MagicMock(return_value=_ollama_response([{"response": "x", "done": True}]))
    monkeypatch.setattr(model.requests, "post", post)

    list(model.stream_ollama(image, "fever", "Hindi"))

    payload = post.call_args.kwargs["json"]
    assert "Hindi" in payload["system"]
    assert "fever" in payload["prompt"]
    assert len(payload["images"]) == 1
    assert payload["options"] == model.OLLAMA_OPTIONS
    assert payload["stream"] is True


def test_ollama_connection_error_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(
        model.requests, "post", MagicMock(side_effect=requests.exceptions.ConnectionError())
    )
    with pytest.raises(InferenceError, match="ollama serve"):
        list(model.stream_ollama(image))


def test_ollama_timeout_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(
        model.requests, "post", MagicMock(side_effect=requests.exceptions.Timeout())
    )
    with pytest.raises(InferenceError, match="timed out"):
        list(model.stream_ollama(image))


def test_ollama_bad_json_becomes_inference_error(monkeypatch, image):
    resp = MagicMock()
    resp.iter_lines.return_value = [b"not json"]
    resp.__enter__.return_value = resp
    monkeypatch.setattr(model.requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError):
        list(model.stream_ollama(image))


# ── Ollama status ──────────────────────────────────────────────────────────────

def _tags(*names):
    resp = MagicMock()
    resp.json.return_value = {"models": [{"name": n} for n in names]}
    return resp


def test_ollama_status_ready(monkeypatch):
    monkeypatch.setattr(model.requests, "get", MagicMock(return_value=_tags(f"{model.OLLAMA_MODEL}")))
    assert model.ollama_status() == (True, "ready")


def test_ollama_status_model_missing(monkeypatch):
    monkeypatch.setattr(model.requests, "get", MagicMock(return_value=_tags("other:1b")))
    ok, msg = model.ollama_status()
    assert ok is True and "not pulled" in msg


def test_ollama_status_unreachable(monkeypatch):
    monkeypatch.setattr(model.requests, "get", MagicMock(side_effect=requests.exceptions.ConnectionError()))
    assert model.ollama_status() == (False, "not reachable")


# ── Hugging Face ───────────────────────────────────────────────────────────────

def test_hf_requires_token(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "")
    with pytest.raises(InferenceError, match="HF_TOKEN"):
        list(model.stream_hf(image))


def test_hf_returns_stripped_content_once(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.json.return_value = {"choices": [{"message": {"content": "  answer \n"}}]}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(model.requests, "post", post)

    assert list(model.stream_hf(image, "rash", "French")) == ["answer"]

    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer t0ken"
    system, user = kwargs["json"]["messages"]
    assert "French" in system["content"]
    assert user["content"][0]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert "rash" in user["content"][1]["text"]


def test_hf_http_error_does_not_leak_token(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.raise_for_status.side_effect = requests.exceptions.HTTPError("503 Service Unavailable")
    monkeypatch.setattr(model.requests, "post", MagicMock(return_value=resp))

    with pytest.raises(InferenceError) as excinfo:
        list(model.stream_hf(image))
    assert "503" in str(excinfo.value)
    assert "t0ken" not in str(excinfo.value)


def test_hf_routes_model_to_configured_provider(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "t0ken")
    monkeypatch.setattr(model, "HF_PROVIDER", "featherless-ai")
    resp = MagicMock()
    resp.json.return_value = {"choices": [{"message": {"content": "ok"}}]}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(model.requests, "post", post)
    list(model.stream_hf(image))
    assert post.call_args.args[0] == "https://router.huggingface.co/v1/chat/completions"
    assert post.call_args.kwargs["json"]["model"] == f"{model.HF_MODEL_ID}:featherless-ai"


def test_hf_out_of_credits_has_readable_message(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.raise_for_status.side_effect = requests.exceptions.HTTPError(
        "402 Payment Required", response=MagicMock(status_code=402)
    )
    monkeypatch.setattr(model.requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError, match="used up its inference credits"):
        list(model.stream_hf(image))


def test_hf_malformed_response_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(model, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.json.return_value = {"choices": []}
    monkeypatch.setattr(model.requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError, match="Unexpected response"):
        list(model.stream_hf(image))


# ── Dispatch & image handling ──────────────────────────────────────────────────

@pytest.mark.parametrize("use_ollama, expected", [(True, "ollama"), (False, "hf")])
def test_run_inference_dispatches_on_use_ollama(monkeypatch, image, use_ollama, expected):
    monkeypatch.setattr(model, "USE_OLLAMA", use_ollama)
    monkeypatch.setattr(model, "stream_ollama", lambda *a: iter(["ollama"]))
    monkeypatch.setattr(model, "stream_hf", lambda *a: iter(["hf"]))
    assert list(model.run_inference(image)) == [expected]


def test_image_with_alpha_channel_is_encodable():
    """RGBA/palette uploads (e.g. PNG) must not crash the JPEG encoder."""
    assert model._image_to_base64(Image.new("RGBA", (8, 8), (255, 0, 0, 128)))
    assert model._image_to_base64(Image.new("P", (8, 8)))
