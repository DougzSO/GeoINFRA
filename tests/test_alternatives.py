"""Stage 2: alternative route generation on toy grids (exploratory engine)."""

import tracemalloc

import numpy as np
import pytest

from geoinfra.alternatives import (
    MODE,
    STATUS,
    Settings,
    array_digest,
    crop_weights,
    generate_alternatives,
    graph_identity,
    network_overlap,
    pairwise_overlap,
    path_cost,
    path_length_km,
    route_metrics,
    shortest_path,
)
from geoinfra.exploratory import step_weights

CELL = 0.5


def uniform(rows: int, cols: int):
    domain = np.ones((rows, cols), bool)
    return step_weights(domain, np.zeros((rows, cols)), CELL), (rows, cols)


def ring(rows=30, cols=60, penalty=4.0):
    """Two cheap corridors (top, bottom) joined by cheap end columns."""
    cost = np.full((rows, cols), penalty)
    cost[4, :] = cost[25, :] = 0.0
    cost[:, 1] = cost[:, cols - 2] = 0.0
    domain = np.ones((rows, cols), bool)
    weights = step_weights(domain, cost, CELL)
    return weights, (rows, cols), 15 * cols + 1, 15 * cols + cols - 2


def test_reference_connects_origin_and_destination_without_cycles():
    weights, shape = uniform(20, 20)
    source, target = 0, 20 * 20 - 1
    path = shortest_path(weights, shape, source, target)
    assert path[0] == source and path[-1] == target
    assert len(set(path.tolist())) == len(path)  # no repeated cell, so no cycle
    assert path_length_km(shape, path, CELL) == pytest.approx(19 * 2**0.5 * CELL)


def test_cost_equals_physical_length_when_there_is_no_penalty():
    weights, shape = uniform(15, 40)
    path = shortest_path(weights, shape, 0, 15 * 40 - 1)
    assert path_cost(weights, shape, path) == pytest.approx(
        path_length_km(shape, path, CELL)
    )


def test_cost_exceeds_length_where_the_surface_is_penalised():
    weights, shape, source, target = ring()
    path = shortest_path(weights, shape, source, target)
    assert path_cost(weights, shape, path) >= path_length_km(shape, path, CELL)


@pytest.mark.parametrize("method", ["penalised", "exclusion"])
def test_real_diversity_between_alternatives(method):
    weights, shape, source, target = ring()
    settings = Settings(
        method=method, k=2, radius=2, anchor=4, overlap_radius=3, max_overlap=0.3
    )
    result = generate_alternatives(weights, shape, source, target, settings, CELL)
    assert result.produced == 2
    paths = {a.index: a.cells for a in result.alternatives}
    rows = pairwise_overlap(paths, shape, 3, CELL, anchor=4)
    assert all(r["near_share"] <= 0.3 for r in rows)
    first, second = result.alternatives
    assert first.method == "reference" and second.method == method
    assert second.cost_ratio >= 1.0 and second.cost_ratio <= settings.max_cost_ratio


def test_requested_and_produced_differ_when_no_distinct_path_exists():
    weights, shape, source, target = ring()
    settings = Settings(k=3, radius=2, anchor=4, overlap_radius=3, max_overlap=0.3)
    result = generate_alternatives(weights, shape, source, target, settings, CELL)
    assert result.requested == 3 and result.produced == 2
    assert result.stop_reason in {"cost_cap", "attempts_exhausted", "disconnected"}


def test_exclusion_reports_disconnection_instead_of_inventing_a_path():
    rows, cols = 9, 30
    domain = np.zeros((rows, cols), bool)
    domain[4, :] = True  # a single corridor, one cell wide
    weights = step_weights(domain, np.zeros((rows, cols)), CELL)
    settings = Settings(method="exclusion", k=3, radius=1, anchor=2, margin=3)
    result = generate_alternatives(
        weights, (rows, cols), 4 * cols, 4 * cols + cols - 1, settings, CELL
    )
    assert result.produced == 1
    assert result.stop_reason == "disconnected"


def test_unreachable_destination_is_reported():
    rows, cols = 9, 30
    domain = np.ones((rows, cols), bool)
    domain[:, 15] = False
    weights = step_weights(domain, np.zeros((rows, cols)), CELL)
    result = generate_alternatives(
        weights, (rows, cols), 4 * cols, 4 * cols + 29, Settings(), CELL
    )
    assert result.produced == 0 and result.stop_reason == "reference_unreachable"


def test_runs_are_reproducible():
    weights, shape, source, target = ring()
    settings = Settings(k=2, radius=2, anchor=4, overlap_radius=3, max_overlap=0.3)
    a = generate_alternatives(weights, shape, source, target, settings, CELL)
    b = generate_alternatives(weights, shape, source, target, settings, CELL)
    assert [x.cells.tolist() for x in a.alternatives] == [
        x.cells.tolist() for x in b.alternatives
    ]


def test_generation_never_modifies_the_input_weights():
    weights, shape, source, target = ring()
    before = [array_digest(w) for w in weights]
    generate_alternatives(weights, shape, source, target, Settings(k=3), CELL)
    assert before == [array_digest(w) for w in weights]


def test_windowed_search_matches_the_full_grid_cost():
    weights, shape, source, target = ring()
    full = shortest_path(weights, shape, source, target)
    result = generate_alternatives(
        weights, shape, source, target, Settings(k=1, margin=2), CELL
    )
    assert path_cost(weights, shape, result.alternatives[0].cells) == pytest.approx(
        path_cost(weights, shape, full)
    )


def test_crop_does_not_wrap_around_the_window_edge():
    weights, shape = uniform(10, 10)
    window = (2, 6, 3, 7)
    sub = crop_weights(weights, shape, window)
    h, w = 4, 4
    # east step from the last column and south-east step from the last row/col
    assert np.isinf(sub[0].reshape(h, w)[:, -1]).all()
    assert np.isinf(sub[1].reshape(h, w)[-1, :]).all()
    assert np.isinf(sub[2].reshape(h, w)[-1, :]).all()
    assert np.isinf(sub[3].reshape(h, w)[:, 0]).all()


def test_scenario_identities_stay_separate():
    domain = np.ones((6, 6), bool)
    base = {"w_slope": 1.0, "k_river": 0.5}
    common = dict(
        domain=domain, cost_function="f1", data_versions={"grid": "aa"}, mode=MODE
    )
    a = graph_identity(
        scenario_id="A", parameters=base, drainage_source="ibge", **common
    )
    again = graph_identity(
        scenario_id="A", parameters=base, drainage_source="ibge", **common
    )
    other_parameter = graph_identity(
        scenario_id="B",
        parameters=base | {"w_slope": 4.0},
        drainage_source="ibge",
        **common,
    )
    other_source = graph_identity(
        scenario_id="C", parameters=base, drainage_source="ana", **common
    )
    assert a == again
    assert (
        len({a["graph_id"], other_parameter["graph_id"], other_source["graph_id"]}) == 3
    )
    # a change of parameter keeps the mask; a change of source keeps the snapshot
    assert a["eligibility_mask_id"] == other_parameter["eligibility_mask_id"]
    assert a["parameter_snapshot_id"] != other_parameter["parameter_snapshot_id"]
    assert a["parameter_snapshot_id"] != other_source["parameter_snapshot_id"]


def test_records_carry_mode_and_exploratory_status():
    weights, shape, source, target = ring()
    result = generate_alternatives(weights, shape, source, target, Settings(k=2), CELL)
    assert {a.mode for a in result.alternatives} == {"pipeline"}
    assert {a.status for a in result.alternatives} == {STATUS}
    assert "route" not in STATUS.replace("alternative", "")


def test_exposure_crossings_and_aggregate_layers():
    weights, shape = uniform(5, 12)
    path = np.arange(2 * 12, 3 * 12)  # row 2, west to east
    layer = np.zeros(shape)
    layer[2, 4:8] = 1.0
    events = [np.zeros(60, bool) for _ in range(4)]
    events[0][2 * 12 + 5] = True  # one east step crossing a line
    record = np.zeros(shape, bool)
    record[2, 6] = True
    out = route_metrics(
        path, shape, CELL, {"x": layer}, {"river": events}, {"cave_record": record}
    )
    assert out["exposed_km_x"] == pytest.approx(CELL * 4)  # 3 full + 2 half steps
    assert out["crossings_river"] == 1
    assert out["cells_with_cave_record"] == 1
    assert set(out) == {"exposed_km_x", "crossings_river", "cells_with_cave_record"}


def test_overlap_with_reference_networks_does_not_change_them():
    weights, shape, source, target = ring()
    result = generate_alternatives(weights, shape, source, target, Settings(k=1), CELL)
    network = np.array([[a, a + 1] for a in range(15 * 60 + 1, 15 * 60 + 20)], np.int64)
    before = array_digest(network)
    shares = network_overlap(result.alternatives[0].cells, network, shape)
    assert array_digest(network) == before
    assert all(0.0 <= v <= 1.0 for v in shares.values())
    assert shares["share_within_0_cells"] <= shares["share_within_10_cells"]


def test_batch_of_sources_stays_within_a_memory_bound():
    rows, cols = 160, 160
    domain = np.ones((rows, cols), bool)
    rng = np.random.default_rng(7)
    weights = step_weights(domain, rng.random((rows, cols)), CELL)
    target = 80 * cols + 80
    sources = [5 * cols + 5, 150 * cols + 10, 20 * cols + 150, 140 * cols + 140]
    settings = Settings(k=3, radius=2, anchor=4, overlap_radius=4, margin=10)
    tracemalloc.start()
    results = [
        generate_alternatives(weights, (rows, cols), s, target, settings, CELL)
        for s in sources
    ]
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert all(r.produced >= 1 for r in results)
    assert peak < 120 * 1024 * 1024  # a 160 x 160 batch must stay far below 120 MB


def test_settings_are_validated():
    for bad in (
        Settings(method="all_paths"),
        Settings(k=0),
        Settings(penalty=0.5),
        Settings(max_overlap=1.5),
        Settings(max_cost_ratio=0.9),
    ):
        with pytest.raises(ValueError):
            bad.validate()
