"""Consensus generator for summarizing AI discussions."""

from typing import Dict, List, Optional, Tuple

from models import BaseModel


class ConsensusGenerator:
    """Generator for creating consensus summaries from discussions."""

    def __init__(self, models: List[BaseModel]):
        """Initialize the consensus generator.

        Args:
            models: List of AI models available for consensus generation
        """
        self.models = models
        self._current_model_index = 0

    def _get_next_model(self) -> BaseModel:
        """Get the next model in rotation for consensus generation."""
        model = self.models[self._current_model_index]
        self._current_model_index = (self._current_model_index + 1) % len(self.models)
        return model

    async def generate(
        self,
        question: str,
        all_responses: List[Dict[str, str]],
        model: Optional[BaseModel] = None,
    ) -> Tuple[BaseModel, str]:
        """Generate a consensus summary from all discussion responses.

        Args:
            question: The original question
            all_responses: List of response dicts from all rounds
            model: Specific model to use for consensus (optional, rotates if None)

        Returns:
            Tuple of (model used, consensus text)
        """
        if model is None:
            model = self._get_next_model()

        consensus = await model.generate_consensus(question, all_responses)
        return model, consensus

    async def generate_with_all(
        self,
        question: str,
        all_responses: List[Dict[str, str]],
    ) -> Dict[str, str]:
        """Generate consensus summaries from all models.

        Useful for comparing different perspectives on the consensus.

        Args:
            question: The original question
            all_responses: List of response dicts from all rounds

        Returns:
            Dict mapping model names to their consensus summaries
        """
        results = {}
        for model in self.models:
            _, consensus = await self.generate(question, all_responses, model)
            results[model.name] = consensus
        return results
