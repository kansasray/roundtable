"""Discussion engine for managing multi-round AI discussions."""

import asyncio
from typing import Callable, Dict, List, Optional, Tuple

from models import BaseModel
from utils.formatting import Formatter


class DiscussionEngine:
    """Engine for managing multi-round discussions between AI models."""

    def __init__(
        self,
        models: List[BaseModel],
        rounds: int = 2,
        verbose: bool = False,
        on_response: Optional[Callable[[str, str, str], None]] = None,
    ):
        """Initialize the discussion engine.

        Args:
            models: List of AI models to participate in discussion
            rounds: Number of discussion rounds
            verbose: Whether to show verbose output
            on_response: Callback for when a response is received (model_name, response, phase)
        """
        self.models = models
        self.rounds = rounds
        self.verbose = verbose
        self.on_response = on_response
        self.all_responses: List[Dict[str, str]] = []

    async def _gather_responses(
        self,
        tasks: List[Tuple[BaseModel, asyncio.Task]],
    ) -> Dict[str, str]:
        """Gather responses from async tasks.

        Args:
            tasks: List of (model, task) tuples

        Returns:
            Dict mapping model names to responses
        """
        responses = {}
        for model, task in tasks:
            try:
                response = await task
                responses[model.name] = response
            except Exception as e:
                responses[model.name] = f"[錯誤: {str(e)}]"
        return responses

    async def run_first_round(self, question: str) -> Dict[str, str]:
        """Run the first round where all AIs answer the question.

        Args:
            question: The question to answer

        Returns:
            Dict mapping model names to their answers
        """
        tasks = []
        for model in self.models:
            task = asyncio.create_task(model.answer_question(question))
            tasks.append((model, task))

        responses = await self._gather_responses(tasks)
        self.all_responses.append(responses)

        if self.on_response:
            for model in self.models:
                self.on_response(model.format_header(), responses[model.name], "first")

        return responses

    async def run_discussion_round(
        self,
        question: str,
        round_num: int,
    ) -> Dict[str, str]:
        """Run a discussion round where AIs respond to each other.

        Args:
            question: The original question
            round_num: The current round number

        Returns:
            Dict mapping model names to their discussion responses
        """
        # Get the previous round's responses
        prev_responses = self.all_responses[-1]

        tasks = []
        for model in self.models:
            # Exclude this model's own response
            others = {k: v for k, v in prev_responses.items() if k != model.name}
            task = asyncio.create_task(model.discuss(question, others))
            tasks.append((model, task))

        responses = await self._gather_responses(tasks)
        self.all_responses.append(responses)

        if self.on_response:
            for model in self.models:
                self.on_response(
                    model.format_header(),
                    responses[model.name],
                    f"round_{round_num}",
                )

        return responses

    async def run_full_discussion(self, question: str) -> List[Dict[str, str]]:
        """Run the complete discussion process.

        Args:
            question: The question to discuss

        Returns:
            List of all response dicts from all rounds
        """
        # First round - initial answers
        await self.run_first_round(question)

        # Discussion rounds
        for i in range(1, self.rounds + 1):
            await self.run_discussion_round(question, i)

        return self.all_responses

    def get_all_responses(self) -> List[Dict[str, str]]:
        """Get all collected responses."""
        return self.all_responses
