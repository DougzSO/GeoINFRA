import math
from pathlib import Path

import numpy as np
import pytest

from geoinfra.exploratory import (
    event_masks,
    path_to,
    shortest_tree,
    step_weights,
)
from geoinfra.least_cost import least_cost_paths


def test_matches_the_existing_least_cost_search() -> None:
    rng = np.random.default_rng(1)
    cost = 1 + rng.random((12, 15)) * 4
    domain = np.ones(cost.shape, bool)
    weights = step_weights(domain, cost - 1, 1.0)
    best, previous = shortest_tree(weights, cost.shape, {0: 0.0})
    for cell in ((11, 14), (3, 9), (8, 0)):
        expected, _ = least_cost_paths(cost, (0, 0), {"g": [cell]})["g"]
        flat = cell[0] * cost.shape[1] + cell[1]
        assert best[flat] == pytest.approx(expected)
        assert path_to(previous, flat)[-1] == 0


def test_step_cost_adds_length_penalty_and_crossing_charge() -> None:
    domain = np.ones((1, 2), bool)
    penalty = np.full((1, 2), 2.0)
    events = {"river": event_masks((1, 2), np.array([[0, 1]]))}
    weights = step_weights(domain, penalty, 0.5, events, {"river": 3.0})
    assert weights[0][0] == pytest.approx(0.5 * (1.0 + 2.0) + 3.0)


def test_fixed_cells_are_only_entry_points() -> None:
    domain = np.ones((1, 4), bool)
    weights = step_weights(domain, np.zeros((1, 4)), 1.0)
    best, previous = shortest_tree(weights, (1, 4), {2: 10.0}, fixed={2})
    assert best[0] == pytest.approx(12.0) and best[3] == pytest.approx(11.0)
    assert path_to(previous, 0)[-1] == 2


def test_outside_domain_and_negative_values() -> None:
    domain = np.array([[True, False, True]])
    weights = step_weights(domain, np.zeros((1, 3)), 1.0)
    best, _ = shortest_tree(weights, (1, 3), {0: 0.0})
    assert math.isinf(best[2])
    with pytest.raises(ValueError):
        step_weights(domain, np.full((1, 3), -1.0), 1.0)


def test_published_experiment_tables_hold_no_sensitive_positions() -> None:
    """Cave and site records appear only as unit counts, never per unit or cell."""
    tables = Path(__file__).parents[1] / "data/networks/pilot_sp/sp1b"
    forbidden = ("lat", "lon", "x", "y", "cell", "geometry")
    for path in [*tables.glob("experiment_*.csv"), *tables.glob("network_*.csv")]:
        header = path.read_text("utf-8").splitlines()[0].split(",")
        assert not set(header) & set(forbidden), path.name
        sensitive = [h for h in header if "cave" in h or "palaeo" in h]
        assert all(h.startswith("units_touching_") for h in sensitive), path.name
        if "plant_id" in header:
            assert not sensitive, path.name
