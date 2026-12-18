"""Static tests for the language registry and dropdown helpers."""
from asha_sahayak.languages import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    REGION_ORDER,
    get_default_choice,
    get_dropdown_choices,
    get_native_name,
    get_whisper_code,
    parse_choice,
    resolve_language,
)


def test_every_language_appears_once_in_dropdown():
    choices = get_dropdown_choices()
    assert len(choices) == len(LANGUAGES)
    assert len(set(choices)) == len(choices)


def test_every_region_is_ordered():
    """A region missing from REGION_ORDER would silently vanish from the dropdown."""
    assert {info["region"] for info in LANGUAGES.values()} <= set(REGION_ORDER)


def test_parse_choice_round_trips_every_language():
    for choice in get_dropdown_choices():
        assert parse_choice(choice) in LANGUAGES, choice


def test_parse_choice_handles_nested_parentheses():
    assert parse_choice("Chinese (Simplified) (普通话)") == "Chinese (Simplified)"
    assert parse_choice("Persian (Farsi) (فارسی)") == "Persian (Farsi)"
    assert parse_choice("Marathi") == "Marathi"


def test_default_choice_is_selectable():
    assert get_default_choice() in get_dropdown_choices()
    assert parse_choice(get_default_choice()) == DEFAULT_LANGUAGE


def test_resolve_language_falls_back_to_default():
    assert resolve_language(None) == DEFAULT_LANGUAGE
    assert resolve_language("") == DEFAULT_LANGUAGE
    assert resolve_language("Hindi (हिन्दी)") == "Hindi"


def test_whisper_code_lookup():
    assert get_whisper_code("Hindi") == "hi"
    assert get_whisper_code("Odia") is None        # no Whisper support → auto-detect
    assert get_whisper_code("Klingon") is None     # unknown → auto-detect


def test_native_name_lookup():
    assert get_native_name("Marathi") == "मराठी"
    assert get_native_name("Klingon") == "Klingon"
