"""Tests for the CLI argument-parsing helpers in main.py.

get_requested_models parses the comma-separated --models flag, lower-cases
entries, drops unknown model keys, and falls back to the full default
set — all real input-handling logic.
"""

from main import get_requested_models
from config import Config


def test_requested_models_defaults_to_all_when_none():
    assert get_requested_models(None) == Config.DEFAULT_MODELS
    # Must return a copy, not the shared default list.
    assert get_requested_models(None) is not Config.DEFAULT_MODELS


def test_requested_models_parses_comma_separated():
    assert get_requested_models("chatgpt,claude") == ["chatgpt", "claude"]


def test_requested_models_is_case_insensitive():
    assert get_requested_models("ChatGPT,CLAUDE") == ["chatgpt", "claude"]


def test_requested_models_strips_whitespace():
    assert get_requested_models(" chatgpt , gemini ") == ["chatgpt", "gemini"]


def test_requested_models_drops_unknown_keys():
    # "llama" is not a known model -> silently dropped, valid ones kept.
    assert get_requested_models("chatgpt,llama,grok") == ["chatgpt", "grok"]


def test_requested_models_all_unknown_yields_empty_list():
    assert get_requested_models("foo,bar") == []
