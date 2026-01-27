"""ChatGPT model implementation using OpenAI API."""

from openai import AsyncOpenAI

from .base import BaseModel
from config import Config


class ChatGPTModel(BaseModel):
    """ChatGPT model implementation."""

    def __init__(self, model_id: str = None):
        """Initialize the ChatGPT model.

        Args:
            model_id: Optional model ID to use. Defaults to config value.
        """
        config = Config.MODELS["chatgpt"]
        super().__init__(
            name=config["name"],
            model_id=model_id or config["model_id"],
            emoji=config["emoji"],
        )
        self.client = AsyncOpenAI(api_key=Config.OPENAI_API_KEY)

    async def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response using ChatGPT.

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

        # Track token usage
        if response.usage:
            self.add_tokens(
                response.usage.prompt_tokens,
                response.usage.completion_tokens
            )

        return response.choices[0].message.content or ""
