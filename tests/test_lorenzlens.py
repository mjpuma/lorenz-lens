import json
from pathlib import Path

import numpy as np
import pytest

from lorenzlens import bounds, gini, lens_position

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


def test_equal_intensity_gives_zero_gini_and_closed_lens():
    s = [1, 2, 3]; v = [2, 4, 6]
    assert gini(s, v) == pytest.approx(0.0, abs=1e-12)
    lo, hi = bounds(s, v, 0.4)
    assert lo == pytest.approx(0.4) and hi == pytest.approx(0.4)


def test_two_unit_example_by_hand():
    # half the size holds 10% of the value
    s = [1, 1]; v = [1, 9]
    assert gini(s, v) == pytest.approx(0.4)
    lo, hi = bounds(s, v, 0.5)
    assert lo == pytest.approx(0.1) and hi == pytest.approx(0.9)


def test_dual_is_point_reflection_of_lorenz():
    rng = np.random.default_rng(0)
    s = rng.uniform(0.1, 5, 200); v = rng.lognormal(0, 1.5, 200)
    xs = np.linspace(0, 1, 101)
    lo, hi = bounds(s, v, xs)
    lo_rev, _ = bounds(s, v, 1 - xs)
    assert np.allclose(hi, 1 - lo_rev)


def test_lens_area_equals_gini():
    rng = np.random.default_rng(1)
    s = rng.uniform(0.1, 5, 300); v = rng.lognormal(0, 1, 300)
    xs = np.linspace(0, 1, 20001)
    lo, hi = bounds(s, v, xs)
    assert np.trapezoid(hi - lo, xs) == pytest.approx(gini(s, v), abs=1e-4)


def test_every_subset_lies_inside_the_lens():
    rng = np.random.default_rng(2)
    s = rng.uniform(0.1, 5, 12); v = rng.lognormal(0, 1, 12)
    for _ in range(500):
        m = rng.random(12) < 0.5
        if not m.any():
            continue
        p = lens_position(s, v, s[m].sum() / s.sum(), v[m].sum() / v.sum())
        assert -1e-9 <= p <= 1 + 1e-9


def test_absolute_units():
    lo, hi = bounds([1, 1], [1, 9], 0.5, shares=False)
    assert lo == pytest.approx(1) and hi == pytest.approx(9)


def test_food_example_matches_agrichter_world_gini():
    d = json.loads((DATA / "food.json").read_text())
    s, v = np.array(d["units"]).T
    assert gini(s, v) == pytest.approx(0.38, abs=0.005)


def test_toy_example_numbers_quoted_on_the_site():
    d = json.loads((DATA / "toy.json").read_text())
    s, v = np.array(d["units"]).T
    assert gini(s, v) == pytest.approx(0.324)
    lo, hi = bounds(s, v, 0.3)
    assert lo == pytest.approx(0.14) and hi == pytest.approx(0.54)


def test_income_example_numbers_quoted_on_the_site():
    d = json.loads((DATA / "income.json").read_text())
    s, v = np.array(d["units"]).T
    assert gini(s, v) == pytest.approx(0.63, abs=0.005)
    assert bounds(s, v, 0.5)[0] == pytest.approx(0.09, abs=0.005)
    assert bounds(s, v, 0.1)[1] == pytest.approx(0.50, abs=0.005)


@pytest.mark.parametrize("name", ["food", "income", "toy"])
def test_examples_load_and_events_lie_in_lens(name):
    d = json.loads((DATA / f"{name}.json").read_text())
    s, v = np.array(d["units"]).T
    assert 0 < gini(s, v) < 1
    for e in d["events"]:
        p = lens_position(s, v, e["size"] / s.sum(), e["value"] / v.sum())
        assert -0.02 <= p <= 1.02, (e["name"], p)
