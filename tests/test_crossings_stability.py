"""Event-based crossings, step costs and stability metrics."""

import numpy as np
import pytest

shapely = pytest.importorskip("shapely")

from geoinfra.crossings import grid_events  # noqa: E402
from geoinfra.least_cost import edge_key, least_cost_paths  # noqa: E402
from geoinfra.stability import overlap, summarise_runs  # noqa: E402


def events(cell: float, lines: list) -> dict[int, int]:
    """1 km square grid with cells of ``cell`` metres, all land."""
    n = int(1000 / cell)
    centres = (np.arange(n) + 0.5) * cell
    pairs, levels = grid_events(centres, 1000 - centres, np.ones((n, n), bool), lines)
    return {
        edge_key(int(a), int(b), n * n): int(level)
        for (a, b), level in zip(pairs, levels, strict=True)
    }


def path_events(cell: float, lines: list) -> int:
    n = int(1000 / cell)
    found = events(cell, lines)
    path = least_cost_paths(np.ones((n, n)), (n // 2, 0), {"g": [(n // 2, n - 1)]})
    cells = [r * n + c for r, c in path["g"][1]]
    return sum(
        edge_key(a, b, n * n) in found for a, b in zip(cells, cells[1:], strict=False)
    )


@pytest.mark.parametrize("cell", [50, 100, 200])
def test_one_perpendicular_river_is_one_event_at_any_resolution(cell):
    river = [shapely.LineString([(503, -10), (503, 1010)])]
    assert path_events(cell, [river]) == 1


def test_step_keeps_only_the_highest_class():
    river = [shapely.LineString([(503, -10), (503, 1010)])]
    assert set(events(100, [river, river]).values()) == {1}


def test_step_cost_can_divert_the_path():
    cost = np.ones((3, 3))
    size = 9
    wall = {edge_key(3, 4, size): 10.0}
    straight = least_cost_paths(cost, (1, 0), {"g": [(1, 2)]})["g"]
    detour = least_cost_paths(cost, (1, 0), {"g": [(1, 2)]}, wall)["g"]
    assert straight[0] == 2
    steps = {
        edge_key(r * 3 + c, s * 3 + d, size)
        for (r, c), (s, d) in zip(detour[1], detour[1][1:], strict=False)
    }
    assert not steps & set(wall)
    assert detour[0] == pytest.approx(2 * 2**0.5)


def test_overlap_is_measured_in_both_directions():
    reference = shapely.LineString([(0, 0), (10_000, 0)])
    half = shapely.LineString([(0, 0), (5_000, 0)])
    near_ref, ref_near = overlap(half, reference)
    assert near_ref == pytest.approx(1.0)
    assert ref_near == pytest.approx(0.6, abs=0.01)


def test_stability_needs_both_directions_in_enough_runs():
    stable = summarise_runs([1.0] * 10, [0.95] * 9 + [0.5])
    assert stable["stable_90_90"] is True
    assert stable["runs_ge_95_pct"] == 90.0
    assert summarise_runs([1.0] * 10, [0.95] * 8 + [0.5] * 2)["stable_90_90"] is False
    with pytest.raises(ValueError):
        summarise_runs([], [])
