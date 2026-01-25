"""Abstract base class for AI models."""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple


class BaseModel(ABC):
    """Abstract base class for all AI models."""

    def __init__(self, name: str, model_id: str, emoji: str):
        """Initialize the base model.

        Args:
            name: Display name of the model
            model_id: The model identifier for API calls
            emoji: Emoji icon for display
        """
        self.name = name
        self.model_id = model_id
        self.emoji = emoji
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def add_tokens(self, input_tokens: int, output_tokens: int) -> None:
        """Add token counts to the running total."""
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens

    def get_token_usage(self) -> Tuple[int, int]:
        """Get total token usage (input, output)."""
        return self.total_input_tokens, self.total_output_tokens

    def reset_tokens(self) -> None:
        """Reset token counters."""
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    @abstractmethod
    async def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response from the AI model.

        Args:
            prompt: The main prompt/question
            context: Additional context (e.g., previous responses)

        Returns:
            The model's response text
        """
        pass

    def format_header(self) -> str:
        """Format the model's header for display."""
        return f"{self.emoji} {self.name}"

    async def answer_question(self, question: str) -> str:
        """Answer a question directly (first round).

        Args:
            question: The question to answer

        Returns:
            The model's answer
        """
        prompt = f"請回答以下問題，提供你的見解和觀點：\n\n{question}"
        return await self.generate_response(prompt)

    async def discuss(self, question: str, others_responses: Dict[str, str]) -> str:
        """Participate in discussion after seeing others' responses.

        Args:
            question: The original question
            others_responses: Dict mapping model names to their responses

        Returns:
            The model's discussion response
        """
        context_parts = ["以下是其他 AI 對這個問題的回答：\n"]
        for name, response in others_responses.items():
            context_parts.append(f"【{name}】：{response}\n")

        context = "\n".join(context_parts)
        prompt = (
            f"原始問題：{question}\n\n"
            f"{context}\n"
            f"請回應其他 AI 的觀點，提出你的補充、同意或不同意的地方："
        )
        return await self.generate_response(prompt)

    async def generate_consensus(
        self, question: str, all_responses: List[Dict[str, str]]
    ) -> str:
        """Generate a consensus summary from all discussion rounds.

        Args:
            question: The original question
            all_responses: List of response dicts from all rounds

        Returns:
            The consensus summary
        """
        context_parts = ["以下是整個討論過程：\n"]

        for i, round_responses in enumerate(all_responses):
            if i == 0:
                context_parts.append("【第一輪回答】")
            else:
                context_parts.append(f"【討論第 {i} 輪】")

            for name, response in round_responses.items():
                context_parts.append(f"{name}：{response}\n")
            context_parts.append("")

        context = "\n".join(context_parts)
        prompt = (
            f"原始問題：{question}\n\n"
            f"{context}\n"
            f"請根據以上所有 AI 的討論，總結出一個綜合的共識結論。"
            f"指出大家的共同點和主要分歧，並給出一個平衡的最終答案："
        )
        return await self.generate_response(prompt)
