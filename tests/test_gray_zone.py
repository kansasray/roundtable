"""Tests for the wargame gray-zone phase logic.

Unlike the war phase, the gray-zone phase DOES inspect the referee's
assessment text — ``_check_war_trigger`` looks for the explicit
``【戰爭觸發】`` marker — so this parsing is genuine game logic.
"""

import pytest

from models.base import BaseModel
from engine.wargame_engine import WargameEngine


class FakeModel(BaseModel):
    def __init__(self, name, reply="(action)"):
        super().__init__(name=name, model_id=f"{name}-id", emoji="🤖")
        self._reply = reply
        self.calls = 0

    async def generate_response(self, prompt: str, context: str = "") -> str:
        self.calls += 1
        return self._reply


# --------------------------------------------------------------------------
# _check_war_trigger
# --------------------------------------------------------------------------

def test_war_not_triggered_for_calm_assessment():
    engine = WargameEngine(models={})
    triggered, reason = engine._check_war_trigger("情勢緊張但仍在控制之中。")
    assert triggered is False
    assert reason == ""


def test_war_triggered_by_explicit_marker():
    engine = WargameEngine(models={})
    triggered, reason = engine._check_war_trigger("【戰爭觸發】雙方爆發衝突。")
    assert triggered is True
    assert reason != ""


def test_war_trigger_reason_identifies_accidental_clash():
    engine = WargameEngine(models={})
    triggered, reason = engine._check_war_trigger("【戰爭觸發】因擦槍走火導致衝突")
    assert triggered is True
    assert "擦槍走火" in reason


def test_war_trigger_reason_identifies_ship_collision():
    engine = WargameEngine(models={})
    triggered, reason = engine._check_war_trigger("【戰爭觸發】艦艇碰撞引發對峙")
    assert triggered is True
    assert "碰撞" in reason


def test_war_triggered_when_tension_maxed_even_without_marker():
    engine = WargameEngine(models={})
    engine.state.gray_zone.tension_level = 100
    triggered, reason = engine._check_war_trigger("一般情勢評估，無重大事件。")
    assert triggered is True
    assert "100" in reason


# --------------------------------------------------------------------------
# _update_gray_zone_state
# --------------------------------------------------------------------------

def test_gray_zone_update_raises_tension():
    engine = WargameEngine(models={})
    engine.state.turn = 1
    before = engine.state.gray_zone.tension_level
    engine._update_gray_zone_state("評估文字")
    assert engine.state.gray_zone.tension_level > before


def test_gray_zone_tension_capped_at_100():
    engine = WargameEngine(models={})
    engine.state.turn = 5
    engine.state.gray_zone.tension_level = 99
    engine._update_gray_zone_state("評估文字")
    assert engine.state.gray_zone.tension_level == 100


def test_gray_zone_update_increments_incident_counters():
    engine = WargameEngine(models={})
    engine.state.turn = 2
    engine._update_gray_zone_state("評估文字")
    assert engine.state.gray_zone.coast_guard_incidents > 0
    assert engine.state.gray_zone.cyber_attacks > 0
    assert engine.state.gray_zone.military_exercises > 0


# --------------------------------------------------------------------------
# run_gray_zone_turn
# --------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_gray_zone_turn_advances_turn_counter():
    models = {
        "china": FakeModel("c"),
        "taiwan": FakeModel("t"),
        "usa": FakeModel("u"),
        "referee": FakeModel("r", reply="情勢評估，緊張持續。"),
    }
    engine = WargameEngine(models=models)
    results = await engine.run_gray_zone_turn()

    assert results["turn"] == 1
    assert results["phase"] == "gray_zone"
    assert engine.state.turn == 1


@pytest.mark.asyncio
async def test_gray_zone_turn_flags_war_when_referee_triggers_it():
    models = {
        "china": FakeModel("c"),
        "taiwan": FakeModel("t"),
        "usa": FakeModel("u"),
        "referee": FakeModel("r", reply="【戰爭觸發】擦槍走火事件升級為衝突。"),
    }
    engine = WargameEngine(models=models)
    results = await engine.run_gray_zone_turn()

    assert results.get("war_triggered") is True
    assert "trigger_reason" in results
