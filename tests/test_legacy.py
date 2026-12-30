"""Tests for the fixes to the original, non-private methods."""
import os
import random
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import aggregate  # noqa: E402
import make_fake_data as mf  # noqa: E402
import topdown  # noqa: E402


def test_merged_sum_uses_prefix():
    counts = {'9xj5': 3, '9xj6': 4, 'b9xj': 100}
    assert aggregate.getmergedhashsum('9xj', counts) == 7


def test_deletesubhashes_uses_prefix():
    counts = {'9xj5': 3, 'b9xj': 100}
    aggregate.deletesubhashes(['9xj'], counts)
    assert counts == {'b9xj': 100}


@pytest.fixture(scope="module")
def fake_locations():
    cwd = os.getcwd()
    os.chdir(ROOT)  # make_fake_data reads the city file from the repo root
    try:
        random.seed(4)  # the seed that collapsed into one area before the fix
        locs = mf.syntheticLocations(30000, dist='mixed', scale=0.01)
    finally:
        os.chdir(cwd)
    return pd.DataFrame(locs, columns=['lat', 'lon'])


def test_topdown_conserves_counts_and_meets_threshold(fake_locations):
    out = topdown.topdown_aggregate(fake_locations, size=100)
    assert sum(out.values()) == len(fake_locations)
    assert min(out.values()) >= 100
    cells = [h for k in out for h in eval(k)]
    assert len(cells) == len(set(cells))


def test_topdown_does_not_collapse(fake_locations):
    out = topdown.topdown_aggregate(fake_locations, size=100)
    # before the fix one area could hold nearly all points
    assert max(out.values()) < 0.05 * len(fake_locations)
    assert len(out) > 100
