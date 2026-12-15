from itertools import combinations

import numpy as np
import pytest

from geoinfra.exploratory import shortest_tree, step_weights
from geoinfra.network_design import (
    _tables,
    junctions_and_segments,
    network_cost,
    prune,
    rooted,
    shared_tree,
    sources_served,
    spanning_tree,
)


def optimum(weights, shape, terminals) -> float:
    """Exact Steiner cost by trying every set of extra cells (tiny grids only)."""
    tables = _tables(weights, shape)
    others = [c for c in range(shape[0] * shape[1]) if c not in terminals]
    best = np.inf
    for size in range(len(others) + 1):
        for extra in combinations(others, size):
            nodes = set(terminals) | set(extra)
            edges = spanning_tree(tables, nodes)
            if len(edges) == len(nodes) - 1:
                best = min(best, network_cost(weights, shape, edges))
    return best


@pytest.mark.parametrize("seed", range(6))
def test_heuristic_stays_within_its_bound_of_the_exact_optimum(seed) -> None:
    rng = np.random.default_rng(seed)
    shape = (3, 4)
    domain = np.ones(shape, bool)
    weights = step_weights(domain, rng.random(shape) * 5, 1.0)
    terminals = [int(c) for c in rng.choice(12, 4, replace=False)]
    edges, missing = shared_tree(weights, shape, terminals[0], terminals[1:])
    assert not missing
    assert set(rooted(edges, terminals[0])) >= set(terminals)
    cost = network_cost(weights, shape, edges)
    exact = optimum(weights, shape, terminals)
    assert exact - 1e-9 <= cost <= 2 * (1 - 1 / 4) * exact + 1e-9


def test_shared_trunk_is_counted_once_and_flows_accumulate() -> None:
    # Two sources at the far end of a corridor, destination at the other.
    domain = np.zeros((3, 5), bool)
    domain[1, :] = True
    domain[0, 4] = domain[2, 4] = True
    domain[0, 3] = domain[2, 3] = False
    weights = step_weights(domain, np.zeros((3, 5)), 1.0)
    root, units = 5, {4: 2, 14: 1}
    edges, missing = shared_tree(weights, (3, 5), root, list(units))
    assert not missing
    parent = rooted(edges, root)
    served = sources_served(parent, units)
    assert served[6] == 3
    junctions, segments = junctions_and_segments(parent, units)
    assert junctions == 1 and len(segments) == 3


def test_unreachable_source_is_reported() -> None:
    domain = np.array([[True, False, True]])
    weights = step_weights(domain, np.zeros((1, 3)), 1.0)
    edges, missing = shared_tree(weights, (1, 3), 0, [2])
    assert missing == {2} and edges == set()


def test_prune_removes_dead_branches_only() -> None:
    assert prune({(0, 1), (1, 2), (1, 3)}, {0, 2}) == {(0, 1), (1, 2)}


def test_path_weight_one_gives_shortest_paths() -> None:
    rng = np.random.default_rng(7)
    shape = (9, 11)
    weights = step_weights(np.ones(shape, bool), rng.random(shape) * 4, 1.0)
    terminals = [98, 10, 60, 88]
    best, _ = shortest_tree(weights, shape, {0: 0.0})
    edges, missing = shared_tree(weights, shape, 0, terminals, path_weight=1.0)
    parent = rooted(edges, 0)
    assert not missing
    for cell in terminals:
        path = [cell]
        while parent[path[-1]] >= 0:
            path.append(parent[path[-1]])
        steps = list(zip(path, path[1:], strict=False))
        assert network_cost(weights, shape, steps) == pytest.approx(best[cell])
