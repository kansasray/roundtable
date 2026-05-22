"""Tests for the discussion engine and consensus generator.

These cover the multi-round discussion flow and the per-model error
isolation that keeps one failing model from breaking an entire round.
"""

import pytest

from models.base import BaseModel
from engine.discussion import DiscussionEngine
from engine.consensus import ConsensusGenerator


class FakeModel(BaseModel):
    """A BaseModel test double with a scriptable generate_response.

    BaseModel is abstract (generate_response is the only abstract method),
    so the rest of the discussion/consensus logic exercised here is the
    real production code.
    """

    def __init__(self, name, reply=None, fail_with=None):
        super().__init__(name=name, model_id=f"{name}-model", emoji="🤖")
        self._reply = reply if reply is not None else f"{name}-response"
        self._fail_with = fail_with
        self.call_count = 0

    async def generate_response(self, prompt: str, context: str = "") -> str:
        self.call_count += 1
        if self._fail_with is not None:
            raise self._fail_with
        # Record tokens so token-accounting paths are exercised too.
        self.add_tokens(10, 20)
        return self._reply


# --------------------------------------------------------------------------
# DiscussionEngine — first round
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_first_round_collects_all_responses():
    models = [FakeModel("A", reply="answer-A"), FakeModel("B", reply="answer-B")]
    engine = DiscussionEngine(models=models, rounds=1)

    result = await engine.run_first_round("question?")

    assert result == {"A": "answer-A", "B": "answer-B"}
    assert engine.get_all_responses() == [{"A": "answer-A", "B": "answer-B"}]


@pytest.mark.asyncio
async def test_first_round_isolates_a_failing_model():
    # One model raises; the round must still complete with a placeholder.
    good = FakeModel("Good", reply="ok")
    bad = FakeModel("Bad", fail_with=RuntimeError("api down"))
    engine = DiscussionEngine(models=[good, bad], rounds=1)

    result = await engine.run_first_round("q")

    assert result["Good"] == "ok"
    assert result["Bad"].startswith("[錯誤")
    assert "api down" in result["Bad"]


# --------------------------------------------------------------------------
# DiscussionEngine — discussion rounds
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_discussion_round_appends_to_history():
    models = [FakeModel("A"), FakeModel("B")]
    engine = DiscussionEngine(models=models, rounds=2)

    await engine.run_first_round("q")
    await engine.run_discussion_round("q", 1)

    # First round + one discussion round = two entries.
    assert len(engine.get_all_responses()) == 2


@pytest.mark.asyncio
async def test_discussion_round_excludes_model_own_previous_answer():
    # A model in a discussion round should be shown peers' answers only.
    seen_contexts = {}

    class RecordingModel(FakeModel):
        async def discuss(self, question, others_responses):
            seen_contexts[self.name] = dict(others_responses)
            return await self.generate_response(question)

    models = [RecordingModel("A"), RecordingModel("B"), RecordingModel("C")]
    engine = DiscussionEngine(models=models, rounds=1)

    await engine.run_first_round("q")
    await engine.run_discussion_round("q", 1)

    # Model A must not see its own answer in the discussion context.
    assert "A" not in seen_contexts["A"]
    assert set(seen_contexts["A"].keys()) == {"B", "C"}


# --------------------------------------------------------------------------
# ConsensusGenerator
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_consensus_uses_a_model_and_returns_text():
    models = [FakeModel("A", reply="consensus-text")]
    gen = ConsensusGenerator(models)

    model_used, consensus = await gen.generate("q", [{"A": "a1"}])

    assert model_used is models[0]
    assert consensus == "consensus-text"


def test_consensus_rotates_models_round_robin():
    models = [FakeModel("A"), FakeModel("B"), FakeModel("C")]
    gen = ConsensusGenerator(models)

    picked = [gen._get_next_model().name for _ in range(7)]

    # Round-robin must cycle A, B, C, A, B, C, A.
    assert picked == ["A", "B", "C", "A", "B", "C", "A"]


@pytest.mark.asyncio
async def test_consensus_honours_explicit_model_choice():
    models = [FakeModel("A"), FakeModel("B")]
    gen = ConsensusGenerator(models)

    model_used, _ = await gen.generate("q", [{"A": "a"}], model=models[1])

    assert model_used is models[1]
