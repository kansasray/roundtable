"""Tests for WargameEngine core game logic.

Covers landing-decision gating, game-over conditions, and the
deterministic per-turn state advance (the subject of the Bug A fix:
referee LLM text is narrative-only and must not be required for the
simulation to progress).
"""

import pytest

from models.base import BaseModel
from engine.wargame_engine import WargameEngine, GameState


class FakeModel(BaseModel):
    """BaseModel test double that returns a fixed scripted reply."""

    def __init__(self, name, reply="(scripted action)"):
        super().__init__(name=name, model_id=f"{name}-id", emoji="🤖")
        self._reply = reply
        self.calls = 0

    async def generate_response(self, prompt: str, context: str = "") -> str:
        self.calls += 1
        self.add_tokens(5, 7)
        return self._reply


def _all_role_models():
    return {
        "china": FakeModel("china-m"),
        "taiwan": FakeModel("taiwan-m"),
        "usa": FakeModel("usa-m"),
        "referee": FakeModel("referee-m"),
    }


# --------------------------------------------------------------------------
# Construction
# --------------------------------------------------------------------------

def test_engine_defaults_to_undecided_landing_zone():
    engine = WargameEngine(models={})
    assert engine.landing_zone == "undecided"
    assert engine.landing_launched is False


def test_engine_with_explicit_landing_zone_marks_it_launched():
    engine = WargameEngine(models={}, landing_zone="central")
    assert engine.landing_zone == "central"
    assert engine.landing_launched is True


def test_engine_rejects_unknown_landing_zone():
    engine = WargameEngine(models={}, landing_zone="atlantis")
    assert engine.landing_zone == "undecided"


# --------------------------------------------------------------------------
# _check_landing_decision — prerequisite gating
# --------------------------------------------------------------------------

def test_landing_rejected_without_keyword():
    engine = WargameEngine(models={})
    assert engine._check_landing_decision("我們繼續轟炸") is None


def test_landing_rejected_when_prerequisites_unmet():
    # Keyword present, but Taiwan still strong and it is turn 0.
    engine = WargameEngine(models={})
    assert engine._check_landing_decision("立即發動登陸作戰") is None


def test_landing_accepted_when_all_prerequisites_met():
    engine = WargameEngine(models={})
    engine.state.turn = 6  # >= 5 turns required
    # Taiwan air/air-defense suppressed below 50, navy below 40.
    engine.state.taiwan.forces["空軍"] = 30
    engine.state.taiwan.forces["防空"] = 25
    engine.state.taiwan.forces["海軍"] = 20

    zone = engine._check_landing_decision("解放軍發動登陸作戰，從台中港搶灘")
    assert zone == "central"


def test_landing_rejected_when_only_turns_met_but_forces_strong():
    engine = WargameEngine(models={})
    engine.state.turn = 8
    # Forces still at full strength -> not suppressed.
    zone = engine._check_landing_decision("發動登陸")
    assert zone is None


def test_landing_zone_inferred_from_keywords():
    def ready_engine():
        e = WargameEngine(models={})
        e.state.turn = 6
        e.state.taiwan.forces["空軍"] = 10
        e.state.taiwan.forces["防空"] = 10
        e.state.taiwan.forces["海軍"] = 10
        return e

    assert ready_engine()._check_landing_decision("發動登陸，直取台北") == "north"
    assert ready_engine()._check_landing_decision("發動登陸，奪取高雄海軍基地") == "south"
    assert ready_engine()._check_landing_decision("發動登陸，多點同時登陸") == "multi"
    # Landing announced but zone unclear -> defaults to multi.
    assert ready_engine()._check_landing_decision("發動登陸作戰") == "multi"


def test_landing_not_re_decided_after_already_launched():
    engine = WargameEngine(models={}, landing_zone="north")
    assert engine._check_landing_decision("再次發動登陸作戰") is None


# --------------------------------------------------------------------------
# is_game_over — win / end conditions
# --------------------------------------------------------------------------

def test_game_not_over_at_start():
    engine = WargameEngine(models={})
    is_over, reason = engine.is_game_over()
    assert is_over is False
    assert reason is None


def test_game_over_on_nuclear_war():
    engine = WargameEngine(models={})
    engine.state.nuclear_threat_level = 100
    is_over, reason = engine.is_game_over()
    assert is_over is True
    assert "核戰" in reason


def test_game_over_when_taiwan_loses_territory():
    engine = WargameEngine(models={})
    engine.state.taiwan.territory_control = 15  # <= 20 threshold
    is_over, reason = engine.is_game_over()
    assert is_over is True
    assert "軸心國勝利" in reason


def test_game_over_when_china_morale_collapses():
    engine = WargameEngine(models={})
    engine.state.china.morale = 10  # <= 20 threshold
    is_over, reason = engine.is_game_over()
    assert is_over is True
    assert "同盟國勝利" in reason


def test_nuclear_war_takes_priority_over_territory_loss():
    # Both conditions true at once -> nuclear (highest priority) reason wins.
    engine = WargameEngine(models={})
    engine.state.nuclear_threat_level = 100
    engine.state.taiwan.territory_control = 5
    _, reason = engine.is_game_over()
    assert "核戰爆發" in reason


# --------------------------------------------------------------------------
# _advance_turn_state — deterministic progression (Bug A)
# --------------------------------------------------------------------------

def test_advance_turn_state_increases_casualties_and_intensity():
    engine = WargameEngine(models={})
    engine.state.turn = 1
    before_intensity = engine.state.war_intensity
    before_china_cas = engine.state.china.casualties

    engine._advance_turn_state()

    assert engine.state.war_intensity > before_intensity
    assert engine.state.china.casualties > before_china_cas
    assert engine.state.taiwan.casualties > 0


def test_advance_turn_state_degrades_forces():
    engine = WargameEngine(models={})
    engine.state.turn = 1
    engine._advance_turn_state()
    # Every faction's force values should have dropped from 100.
    assert all(v < 100 for v in engine.state.china.forces.values())
    assert all(v < 100 for v in engine.state.taiwan.forces.values())


def test_advance_turn_state_caps_war_intensity_at_100():
    engine = WargameEngine(models={})
    engine.state.turn = 1
    engine.state.war_intensity = 99
    engine._advance_turn_state()
    assert engine.state.war_intensity == 100


# --------------------------------------------------------------------------
# run_turn — Bug A: simulation must progress even with no referee model
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_run_turn_advances_state_with_full_roster():
    engine = WargameEngine(models=_all_role_models())
    results = await engine.run_turn()

    assert results["turn"] == 1
    assert engine.state.turn == 1
    # State actually advanced.
    assert engine.state.war_intensity > 0
    assert engine.state.china.casualties > 0


@pytest.mark.asyncio
async def test_run_turn_advances_state_even_without_referee():
    # Bug A fix: previously the per-turn state advance lived inside the
    # `if "referee" in self.models` branch, so a roster with no referee
    # would never progress. State must now advance regardless.
    models = {
        "china": FakeModel("china-m"),
        "taiwan": FakeModel("taiwan-m"),
        "usa": FakeModel("usa-m"),
    }
    engine = WargameEngine(models=models)

    results = await engine.run_turn()

    assert "referee" not in results
    assert engine.state.turn == 1
    assert engine.state.war_intensity > 0
    assert engine.state.china.casualties > 0


@pytest.mark.asyncio
async def test_run_turn_calls_referee_for_narrative_when_present():
    models = _all_role_models()
    engine = WargameEngine(models=models)
    await engine.run_turn()
    # Referee is still invoked once to produce the narrative assessment.
    assert models["referee"].calls == 1
