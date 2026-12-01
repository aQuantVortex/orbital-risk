"""Tests for the shell-rate intervals."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models import poisson_rate_ci, position_against


def test_interval_contains_point_rate():
    events = np.array([1, 7, 19])
    years = np.array([40.0, 600.0, 360.0])
    lo, hi = poisson_rate_ci(events, years)
    rate = events / years
    assert np.all(lo < rate) and np.all(rate < hi)


def test_known_values():
    # 7 events: exact 95% limits on the count are 2.81 and 14.42
    lo, hi = poisson_rate_ci(7, 1.0)
    assert abs(float(lo) - 2.814) < 0.01
    assert abs(float(hi) - 14.423) < 0.01


def test_zero_events_has_zero_lower_limit():
    lo, hi = poisson_rate_ci(0, 100.0)
    assert float(lo) == 0.0
    assert abs(float(hi) - 0.03689) < 1e-4


def test_interval_narrows_with_exposure():
    _, hi_small = poisson_rate_ci(5, 100.0)
    lo_small, _ = poisson_rate_ci(5, 100.0)
    lo_big, hi_big = poisson_rate_ci(50, 1000.0)
    assert hi_big - lo_big < hi_small - lo_small


def test_position_against_benchmark():
    out = position_against([0.02, 0.005, 0.001], [0.05, 0.03, 0.008], 0.012)
    assert list(out) == ["above", "overlaps", "below"]
