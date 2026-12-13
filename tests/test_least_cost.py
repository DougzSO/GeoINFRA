import math

import numpy as np

from geoinfra.least_cost import least_cost_paths


def test_straight_line_cost_is_length():
    found = least_cost_paths(np.ones((1, 5)), (0, 0), {"g": [(0, 4)]})["g"]
    assert found == (4.0, [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)])


def test_exclusion_forces_detour():
    cost = np.ones((3, 3))
    cost[0:2, 1] = math.inf
    _, path = least_cost_paths(cost, (0, 0), {"g": [(0, 2)]})["g"]
    assert (2, 1) in path
    assert not any(math.isinf(cost[cell]) for cell in path)


def test_penalty_is_avoided_when_detour_is_cheaper():
    cost = np.ones((3, 5))
    cost[1, 1:4] = 10
    _, path = least_cost_paths(cost, (1, 0), {"g": [(1, 4)]})["g"]
    assert all(cost[cell] == 1 for cell in path)


def test_diagonal_cannot_cross_between_excluded_cells():
    cost = np.array([[1.0, math.inf], [math.inf, 1.0]])
    assert least_cost_paths(cost, (0, 0), {"g": [(1, 1)]})["g"] is None


def test_nearest_cell_of_a_goal_is_used_and_excluded_start_fails():
    found = least_cost_paths(np.ones((1, 9)), (0, 4), {"g": [(0, 0), (0, 6)]})["g"]
    assert found[1][-1] == (0, 6)
    blocked = np.array([[math.inf, 1.0]])
    assert least_cost_paths(blocked, (0, 0), {"g": [(0, 1)]})["g"] is None
