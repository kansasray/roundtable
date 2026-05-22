"""Tests for the pure helper functions in engine.wargame_engine.

These functions (progress bars, change indicators, status colours) are
deterministic and drive the battle-status display, so correctness here is
directly user-visible.
"""

from engine.wargame_engine import (
    make_progress_bar,
    format_change,
    get_status_color,
)


# --------------------------------------------------------------------------
# make_progress_bar
# --------------------------------------------------------------------------

def test_progress_bar_full():
    assert make_progress_bar(100, max_value=100, width=10) == "█" * 10


def test_progress_bar_empty():
    assert make_progress_bar(0, max_value=100, width=10) == "░" * 10


def test_progress_bar_half():
    bar = make_progress_bar(50, max_value=100, width=10)
    assert bar == "█████░░░░░"
    assert len(bar) == 10


def test_progress_bar_clamps_above_max():
    # Values above max must not overflow the bar width.
    assert make_progress_bar(250, max_value=100, width=8) == "█" * 8


def test_progress_bar_clamps_negative():
    assert make_progress_bar(-30, max_value=100, width=8) == "░" * 8


def test_progress_bar_width_is_preserved():
    for value in range(0, 101, 7):
        assert len(make_progress_bar(value, width=12)) == 12


# --------------------------------------------------------------------------
# format_change
# --------------------------------------------------------------------------

def test_format_change_increase():
    out = format_change(120, 100)
    assert "🔺" in out and "+20" in out


def test_format_change_decrease():
    out = format_change(70, 100)
    assert "🔻" in out and "-30" in out


def test_format_change_no_change_returns_empty():
    assert format_change(100, 100) == ""


def test_format_change_none_previous_returns_empty():
    # First turn has no previous value — must produce no indicator.
    assert format_change(100, None) == ""


def test_format_change_applies_suffix():
    assert format_change(105, 100, suffix="%").endswith("%)")


def test_format_change_uses_thousands_separator():
    # Large casualty deltas should be human-readable.
    assert "1,000" in format_change(5000, 4000)


# --------------------------------------------------------------------------
# get_status_color
# --------------------------------------------------------------------------

def test_status_color_critical_below_low_threshold():
    assert get_status_color(10, thresholds=(30, 60)) == "🔴"


def test_status_color_warning_between_thresholds():
    assert get_status_color(45, thresholds=(30, 60)) == "🟡"


def test_status_color_normal_at_or_above_high_threshold():
    assert get_status_color(80, thresholds=(30, 60)) == "🟢"


def test_status_color_boundary_low_is_warning():
    # Exactly at the low threshold is no longer critical.
    assert get_status_color(30, thresholds=(30, 60)) == "🟡"


def test_status_color_boundary_high_is_normal():
    # Exactly at the high threshold is normal.
    assert get_status_color(60, thresholds=(30, 60)) == "🟢"
