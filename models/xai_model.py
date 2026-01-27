"""Grok model implementation using xAI API (OpenAI-compatible)."""

from openai import AsyncOpenAI

from .base import BaseModel
from config import Config


class GrokModel(BaseModel):
    """Grok model implementation using xAI's OpenAI-compatible API."""

    def __init__(self, model_id: str = None):
        """Initialize the Grok model.

        Args:
            model_id: Optional model ID to use. Defaults to config value.
        """
        config = Config.MODELS["grok"]
        super().__init__(
            name=config["name"],
            model_id=model_id or config["model_id"],
            emoji=config["emoji"],
        )
        self.client = AsyncOpenAI(
            api_key=Config.XAI_API_KEY,
            base_url="https://api.x.ai/v1",
        )

    async def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response using Grok.

        Args:
            prompt: The main prompt/question
            context: Additional context

        Returns:
            The model's response text
        """
        messages = []
        if context:
            messages.append({"role": "system", "content": context})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
        )

        return response.choices[0].message.content or ""
