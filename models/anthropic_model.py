"""Claude model implementation using Anthropic API."""

from anthropic import AsyncAnthropic

from .base import BaseModel
from config import Config


class ClaudeModel(BaseModel):
    """Claude model implementation."""

    def __init__(self, model_id: str = None):
        """Initialize the Claude model.

        Args:
            model_id: Optional model ID to use. Defaults to config value.
        """
        config = Config.MODELS["claude"]
        super().__init__(
            name=config["name"],
            model_id=model_id or config["model_id"],
            emoji=config["emoji"],
        )
        self.client = AsyncAnthropic(api_key=Config.ANTHROPIC_API_KEY)

    async def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response using Claude.

        Args:
            prompt: The main prompt/question
            context: Additional context

        Returns:
            The model's response text
        """
        full_prompt = prompt
        if context:
            full_prompt = f"{context}\n\n{prompt}"

        response = await self.client.messages.create(
            model=self.model_id,
            max_tokens=1024,
            messages=[{"role": "user", "content": full_prompt}],
        )

        # Track token usage
        if response.usage:
            self.add_tokens(
                response.usage.input_tokens,
                response.usage.output_tokens
            )

        # Extract text from response content blocks
        text_parts = []
        for block in response.content:
            if hasattr(block, "text"):
                text_parts.append(block.text)

        return "".join(text_parts)
