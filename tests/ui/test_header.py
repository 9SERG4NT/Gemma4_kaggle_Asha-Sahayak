"""Header markup and bundled stylesheet."""
import pytest

from asha_sahayak.languages import LANGUAGES
from asha_sahayak.ui import layout
from asha_sahayak.ui.header import make_header, model_label


def test_header_language_count_tracks_registry():
    assert f"{len(LANGUAGES)} Languages" in make_header(True, "ready")


@pytest.mark.parametrize("ok, dot", [(True, "dot-online"), (False, "dot-offline")])
def test_header_status_dot(ok, dot):
    assert dot in make_header(ok, "msg")


def test_stylesheet_ships_with_the_app():
    css = layout.CSS_PATH.read_text(encoding="utf-8")
    for selector in ("#app-header", "#status-bar", ".header-title", ".status-item", "#lang-panel"):
        assert selector in css


def test_hero_script_ships_with_the_app():
    assert layout.HERO_JS_PATH.is_file()


@pytest.mark.parametrize("model_id, label", [
    ("google/gemma-4-31B-it", "Gemma 4 31B"),
    ("google/gemma-4-26B-A4B-it", "Gemma 4 26B-A4B"),
    ("someone/other-model", "other-model"),
])
def test_model_label(model_id, label):
    assert model_label(model_id) == label
