"""Configuration management for API keys and model settings."""

import os
from typing import Dict, List

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for managing API keys and model settings."""

    # API Keys
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    XAI_API_KEY: str = os.getenv("XAI_API_KEY", "")

    # Model configurations
    MODELS = {
        "chatgpt": {
            "name": "ChatGPT",
            "model_id": "gpt-4o",
            "emoji": "🤖",
            "api_key_env": "OPENAI_API_KEY",
            "variants": [
                {"id": "gpt-4o", "name": "GPT-4o"},
                {"id": "gpt-4o-mini", "name": "GPT-4o Mini"},
                {"id": "gpt-4-turbo", "name": "GPT-4 Turbo"},
                {"id": "o1", "name": "o1"},
                {"id": "o3-mini", "name": "o3-mini"},
            ],
        },
        "claude": {
            "name": "Claude",
            "model_id": "claude-sonnet-4-20250514",
            "emoji": "🟣",
            "api_key_env": "ANTHROPIC_API_KEY",
            "variants": [
                {"id": "claude-opus-4-20250514", "name": "Opus 4"},
                {"id": "claude-sonnet-4-20250514", "name": "Sonnet 4"},
                {"id": "claude-3-5-sonnet-20241022", "name": "Sonnet 3.5"},
                {"id": "claude-3-5-haiku-20241022", "name": "Haiku 3.5"},
            ],
        },
        "gemini": {
            "name": "Gemini",
            "model_id": "gemini-2.0-flash",
            "emoji": "🔵",
            "api_key_env": "GOOGLE_API_KEY",
            "variants": [
                {"id": "gemini-2.0-flash", "name": "2.0 Flash"},
                {"id": "gemini-1.5-pro", "name": "1.5 Pro"},
                {"id": "gemini-1.5-flash", "name": "1.5 Flash"},
            ],
        },
        "grok": {
            "name": "Grok",
            "model_id": "grok-3-beta",
            "emoji": "⚡",
            "api_key_env": "XAI_API_KEY",
            "variants": [
                {"id": "grok-3-beta", "name": "Grok 3"},
                {"id": "grok-2", "name": "Grok 2"},
            ],
        },
    }

    # Default settings
    DEFAULT_ROUNDS = 2
    MAX_ROUNDS = 5
    DEFAULT_MODELS = ["chatgpt", "claude", "gemini", "grok"]

    @classmethod
    def get_api_key(cls, model_key: str) -> str:
        """Get the API key for a specific model.

        Priority:
        1. Environment variables (for CLI usage)
        2. Streamlit secrets (for Streamlit Cloud deployment)
        """
        env_var = cls.MODELS[model_key]["api_key_env"]
        # First, try environment variable
        key = os.getenv(env_var, "")
        # If not found, try Streamlit secrets
        if not key:
            try:
                import streamlit as st
                if env_var in st.secrets:
                    key = st.secrets[env_var]
            except Exception:
                pass
        return key

    @classmethod
    def validate_api_keys(cls, models: List[str]) -> Dict[str, bool]:
        """Validate that required API keys are present."""
        results = {}
        for model in models:
            api_key = cls.get_api_key(model)
            results[model] = bool(api_key and api_key != f"your_{model}_api_key_here")
        return results

    @classmethod
    def get_available_models(cls, requested_models: List[str]) -> List[str]:
        """Get list of models that have valid API keys."""
        validation = cls.validate_api_keys(requested_models)
        return [model for model, valid in validation.items() if valid]
