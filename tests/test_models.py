"""Tests for models.base.BaseModel.

BaseModel provides token accounting and the prompt-construction helpers
(answer_question / discuss / generate_consensus) shared by every concrete
provider model, so its behaviour underpins both the discussion and
wargame flows.
"""

import pytest

from models.base import BaseModel


class CapturingModel(BaseModel):
    """A BaseModel whose generate_response records the prompt it received."""

    def __init__(self, name="Cap"):
        super().__init__(name=name, model_id="cap-id", emoji="🔬")
        self.last_prompt = None

    async def generate_response(self, prompt: str, context: str = "") -> str:
        self.last_prompt = prompt
        return "stub-reply"


# --------------------------------------------------------------------------
# Token accounting
# --------------------------------------------------------------------------

def test_token_usage_starts_at_zero():
    m = CapturingModel()
    assert m.get_token_usage() == (0, 0)


def test_add_tokens_accumulates():
    m = CapturingModel()
    m.add_tokens(10, 20)
    m.add_tokens(5, 7)
    assert m.get_token_usage() == (15, 27)


def test_reset_tokens_clears_counters():
    m = CapturingModel()
    m.add_tokens(100, 200)
    m.reset_tokens()
    assert m.get_token_usage() == (0, 0)


def test_format_header_combines_emoji_and_name():
    m = CapturingModel(name="Claude")
    assert m.format_header() == "🔬 Claude"


# --------------------------------------------------------------------------
# Prompt construction
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_answer_question_embeds_the_question():
    m = CapturingModel()
    await m.answer_question("為什麼天空是藍的？")
    assert "為什麼天空是藍的？" in m.last_prompt


@pytest.mark.asyncio
async def test_discuss_includes_question_and_peer_responses():
    m = CapturingModel()
    await m.discuss("原問題", {"GPT": "GPT 的看法", "Gemini": "Gemini 的看法"})

    assert "原問題" in m.last_prompt
    assert "GPT 的看法" in m.last_prompt
    assert "Gemini 的看法" in m.last_prompt
    # Peer names should be attributed in the prompt.
    assert "GPT" in m.last_prompt and "Gemini" in m.last_prompt


@pytest.mark.asyncio
async def test_generate_consensus_includes_every_round():
    m = CapturingModel()
    rounds = [
        {"A": "first-round-A"},
        {"A": "round-1-A"},
        {"A": "round-2-A"},
    ]
    await m.generate_consensus("題目", rounds)

    assert "題目" in m.last_prompt
    assert "first-round-A" in m.last_prompt
    assert "round-1-A" in m.last_prompt
    assert "round-2-A" in m.last_prompt


@pytest.mark.asyncio
async def test_generate_consensus_labels_first_round_distinctly():
    m = CapturingModel()
    await m.generate_consensus("Q", [{"A": "a"}, {"A": "b"}])
    # The first round and the discussion rounds get different headings.
    assert "第一輪回答" in m.last_prompt
    assert "討論第 1 輪" in m.last_prompt
