"""Tests for the simulated fleet."""

import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))

from pdm.simulate import SENSORS, add_mess, simulate_fleet


def test_simulation_is_repeatable_and_messy():
    first, second = simulate_fleet(5, 60), simulate_fleet(5, 60)
    pd.testing.assert_frame_equal(first[1], second[1])
    messy = add_mess(first[1])
    assert len(messy) > len(first[1])
    assert (messy[SENSORS] == -999).any().any()
