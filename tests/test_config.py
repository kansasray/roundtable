"""Tests for config.Config — API-key resolution and validation logic.

The validation logic must treat the placeholder strings shipped in
.env.example (e.g. ``your_openai_api_key_here``) as *not configured*,
otherwise the app would try to call APIs with junk keys.
"""

import importlib

import pytest


@pytest.fixture
def fresh_config(monkeypatch):
    """Return the Config class with all provider env vars cleared.

    Two things fight us here:
      * config.py snapshots env vars into class attributes at import time;
      * config.py calls ``dotenv.load_dotenv()`` at import, which would
        repopulate the env from a developer's real ``.env`` on disk.

    So we (a) set every provider var to an empty string — ``load_dotenv``
    does not override vars already present in ``os.environ`` — and
    (b) neutralise ``load_dotenv`` for the reload, then hand back a clean
    Config. Individual tests can still ``monkeypatch.setenv`` afterwards
    because ``get_api_key`` reads the live environment.
    """
    for var in (
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GOOGLE_API_KEY",
        "XAI_API_KEY",
    ):
        monkeypatch.setenv(var, "")
    # Patch at the source module so a reload's `from dotenv import
    # load_dotenv` still picks up the no-op.
    import dotenv
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)
    import config as config_module
    importlib.reload(config_module)
    return config_module.Config


def test_get_api_key_reads_environment(fresh_config, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-real-key-123")
    assert fresh_config.get_api_key("chatgpt") == "sk-real-key-123"


def test_get_api_key_missing_returns_empty(fresh_config):
    # No env var, no streamlit secrets -> empty string, not an exception.
    assert fresh_config.get_api_key("grok") == ""


def test_validate_api_keys_real_key_is_valid(fresh_config, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-realvalue")
    result = fresh_config.validate_api_keys(["claude"])
    assert result == {"claude": True}


def test_validate_api_keys_missing_key_is_invalid(fresh_config):
    result = fresh_config.validate_api_keys(["claude"])
    assert result == {"claude": False}


def test_validate_api_keys_rejects_placeholder(fresh_config, monkeypatch):
    # The literal placeholder from .env.example must count as unconfigured.
    monkeypatch.setenv("GOOGLE_API_KEY", "your_gemini_api_key_here")
    result = fresh_config.validate_api_keys(["gemini"])
    assert result == {"gemini": False}


def test_validate_api_keys_handles_multiple_models(fresh_config, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    monkeypatch.setenv("XAI_API_KEY", "xai-grokkey")
    result = fresh_config.validate_api_keys(["chatgpt", "claude", "grok"])
    assert result == {"chatgpt": True, "claude": False, "grok": True}


def test_get_available_models_filters_to_configured(fresh_config, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-key")
    available = fresh_config.get_available_models(["chatgpt", "claude", "gemini", "grok"])
    assert sorted(available) == ["chatgpt", "claude"]


def test_get_available_models_empty_when_nothing_configured(fresh_config):
    assert fresh_config.get_available_models(["chatgpt", "claude"]) == []


def test_default_models_cover_all_configured_providers(fresh_config):
    # Every default model key must have a matching MODELS config entry.
    for key in fresh_config.DEFAULT_MODELS:
        assert key in fresh_config.MODELS
        assert "api_key_env" in fresh_config.MODELS[key]
