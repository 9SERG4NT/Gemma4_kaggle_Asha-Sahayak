"""The footer's privacy line must match where the data actually goes."""
import importlib

import pytest

import asha_sahayak.config as config
import asha_sahayak.ui.content as content


@pytest.mark.parametrize(
    ("use_ollama", "expected", "forbidden"),
    [
        (True, "no patient data leaves this device", "cloud model"),
        (False, "sends the photo and symptoms to a cloud model", "leaves this device"),
    ],
)
def test_disclaimer_matches_backend(monkeypatch, use_ollama, expected, forbidden):
    monkeypatch.setattr(config, "USE_OLLAMA", use_ollama)
    try:
        html = importlib.reload(content).DISCLAIMER_HTML
        assert expected in html
        assert forbidden not in html
    finally:
        monkeypatch.undo()
        importlib.reload(content)
