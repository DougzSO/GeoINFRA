"""Grid alignment and rasterisation used by the Sao Paulo SP-1A grid."""

import numpy as np
import pytest

from geoinfra.grid import (
    NODATA_U8,
    SUB,
    GridSpec,
    cover_count,
    line_cells,
    mark_polygon,
    mask_outside,
)


def spec() -> GridSpec:
    return GridSpec.from_bounds("test", 500, (10, -990, 1490, -5))


def test_edges_snap_to_cell_multiples() -> None:
    grid = spec()

    assert (grid.x0, grid.y0) == (0, 0)
    assert grid.shape == (2, 3)


def test_points_outside_are_flagged() -> None:
    row, col, inside = spec().index([250, 1600], [-750, -10])

    assert (row[0], col[0]) == (1, 0)
    assert inside.tolist() == [True, False]


def test_polygon_cover_is_a_fraction_and_bits_do_not_mix() -> None:
    shapely = pytest.importorskip("shapely")
    grid = spec()
    fine = grid.fine_lattice()

    mark_polygon(grid, fine, shapely.box(0, -500, 200, 0), 0)
    mark_polygon(grid, fine, shapely.box(0, -500, 200, 0), 0)  # overlap counts once
    mark_polygon(grid, fine, shapely.box(500, -1000, 1000, -500), 1)

    assert cover_count(grid, fine, 0)[0, 0] == 2 * SUB
    assert cover_count(grid, fine, 0).sum() == 2 * SUB
    assert cover_count(grid, fine, 1)[1, 1] == SUB * SUB


def test_lines_report_cells_and_owner() -> None:
    shapely = pytest.importorskip("shapely")

    line = shapely.linestrings([[100, -100], [1400, -100]])
    rows, cols, owner = line_cells(spec(), [line])

    assert set(zip(rows.tolist(), cols.tolist(), strict=True)) == {
        (0, 0),
        (0, 1),
        (0, 2),
    }
    assert set(owner.tolist()) == {0}


def test_outside_domain_is_nodata_not_zero() -> None:
    domain = np.array([[True, False]])

    assert mask_outside(np.array([[0, 0]]), domain).tolist() == [[0, NODATA_U8]]
    floats = mask_outside(np.array([[0.0, 0.0]]), domain)
    assert floats[0, 0] == 0 and np.isnan(floats[0, 1])
