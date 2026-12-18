"""Hugging Face backend with the network mocked — no HF token needed."""
from unittest.mock import MagicMock

import pytest
import requests
from PIL import Image

from asha_sahayak.inference import huggingface
from asha_sahayak.inference.errors import InferenceError


@pytest.fixture
def image():
    return Image.new("RGB", (64, 64), "white")


def test_hf_requires_token(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "")
    with pytest.raises(InferenceError, match="HF_TOKEN"):
        list(huggingface.stream_hf(image))


def test_hf_returns_stripped_content_once(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.json.return_value = {"choices": [{"message": {"content": "  answer \n"}}]}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(requests, "post", post)

    assert list(huggingface.stream_hf(image, "rash", "French")) == ["answer"]

    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer t0ken"
    system, user = kwargs["json"]["messages"]
    assert "French" in system["content"]
    assert user["content"][0]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert "rash" in user["content"][1]["text"]


def test_hf_http_error_does_not_leak_token(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.raise_for_status.side_effect = requests.exceptions.HTTPError("503 Service Unavailable")
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))

    with pytest.raises(InferenceError) as excinfo:
        list(huggingface.stream_hf(image))
    assert "503" in str(excinfo.value)
    assert "t0ken" not in str(excinfo.value)


def test_hf_routes_model_to_configured_provider(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "t0ken")
    monkeypatch.setattr(huggingface, "HF_PROVIDER", "featherless-ai")
    resp = MagicMock()
    resp.json.return_value = {"choices": [{"message": {"content": "ok"}}]}
    post = MagicMock(return_value=resp)
    monkeypatch.setattr(requests, "post", post)
    list(huggingface.stream_hf(image))
    assert post.call_args.args[0] == "https://router.huggingface.co/v1/chat/completions"
    assert post.call_args.kwargs["json"]["model"] == f"{huggingface.HF_MODEL_ID}:featherless-ai"


def test_hf_out_of_credits_has_readable_message(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.raise_for_status.side_effect = requests.exceptions.HTTPError(
        "402 Payment Required", response=MagicMock(status_code=402)
    )
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError, match="used up its inference credits"):
        list(huggingface.stream_hf(image))


def test_hf_malformed_response_becomes_inference_error(monkeypatch, image):
    monkeypatch.setattr(huggingface, "HF_TOKEN", "t0ken")
    resp = MagicMock()
    resp.json.return_value = {"choices": []}
    monkeypatch.setattr(requests, "post", MagicMock(return_value=resp))
    with pytest.raises(InferenceError, match="Unexpected response"):
        list(huggingface.stream_hf(image))
