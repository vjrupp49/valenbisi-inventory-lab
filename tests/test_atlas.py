"""Checks for the atlas helpers, on small hand-made (SYNTHETIC) inputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "atlas"))

import build_data as B  # noqa: E402
import build_more as M  # noqa: E402


def test_haversine_one_degree_of_latitude_is_about_111_km():
    assert abs(B.haversine_m(39.0, -0.4, 40.0, -0.4) - 111_200) < 500


def test_neighbours_are_symmetric_and_exclude_self():
    st = pd.DataFrame({"station_id": ["a", "b", "far"], "lat": [39.47, 39.472, 39.50], "lon": [-0.37, -0.37, -0.37]})
    pairs = B.neighbours_within(st, 400)
    assert sorted(zip(pairs.station_id, pairs.other_id)) == [("a", "b"), ("b", "a")]


def test_longest_run_is_broken_by_a_false_reading_and_by_a_data_gap():
    minutes = np.array([0, 10, 20, 30, 40, 200, 210], dtype=float)
    flags = np.array([True, True, False, True, True, True, True])
    start, end = B.longest_run(flags, minutes)
    # 30 to 40 and 200 to 210 both last 10 minutes; the gap 40 to 200 must not join them; 0 to 10 comes first
    assert minutes[end] - minutes[start] == 10
    assert B.longest_run(np.zeros(3, dtype=bool), np.arange(3.0)) == (-1, -1)


def test_kmeans_separates_two_obvious_groups_and_agreement_ignores_labels():
    x = np.array([[0, 0], [0.1, 0], [0, 0.1], [5, 5], [5.1, 5], [5, 5.1]])
    labels = B.kmeans(x, 2)
    assert len(set(labels[:3])) == 1 and len(set(labels[3:])) == 1 and labels[0] != labels[3]
    assert B.matched_agreement(np.array([0, 0, 1, 1]), np.array([1, 1, 0, 0]), k=2) == 1.0


def test_group_numbers_do_not_depend_on_the_starting_labels():
    """SYNTHETIC curves at hours 4 and 13: drains, fuller-steady, emptier-steady, magnets."""
    x = np.array([[0.8, 0.2], [0.6, 0.6], [0.2, 0.2], [0.1, 0.7]])
    for raw in ([0, 1, 2, 3], [3, 2, 1, 0], [2, 0, 3, 1]):
        assert B.number_groups(x, np.array(raw), [4, 13]).tolist() == [1, 2, 3, 4]


def test_christmas_comparison_windows():
    last = pd.Timestamp("2026-12-29")
    day = lambda d: M.period_of(pd.Timestamp(d), last)
    assert day("2026-11-10") == "Ordinary weekdays" and day("2026-11-14") == "Ordinary weekends"
    assert day("2026-12-25") == "Christmas Day" and day("2026-12-24") == "Christmas week weekdays"
    assert day("2026-12-26") is None and day("2026-12-10") is None and day("2026-12-30") is None
