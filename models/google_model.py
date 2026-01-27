"""Gemini model implementation using Google Generative AI API."""

import asyncio
import google.generativeai as genai

from .base import BaseModel
from config import Config


class GeminiModel(BaseModel):
    """Gemini model implementation."""

    def __init__(self, model_id: str = None):
        """Initialize the Gemini model.

        Args:
            model_id: Optional model ID to use. Defaults to config value.
        """
        config = Config.MODELS["gemini"]
        super().__init__(
            name=config["name"],
            model_id=model_id or config["model_id"],
            emoji=config["emoji"],
        )
        genai.configure(api_key=Config.GOOGLE_API_KEY)
        self.model = genai.GenerativeModel(self.model_id)

    async def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response using Gemini.

        Args:
            prompt: The main prompt/question
            context: Additional context

        Returns:
            The model's response text
        """
        full_prompt = prompt
        if context:
            full_prompt = f"{context}\n\n{prompt}"

        # Run synchronous API call in executor
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, lambda: self.model.generate_content(full_prompt)
        )

        # Track token usage
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            self.add_tokens(
                response.usage_metadata.prompt_token_count or 0,
                response.usage_metadata.candidates_token_count or 0
            )

        return response.text or ""
