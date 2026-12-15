"""Stage 2.1: validation helpers and control-variation behaviour on toy grids."""

import numpy as np
import pytest

from geoinfra.alt_validation import (
    bearing_sector,
    matched_share,
    rank_correlation,
    stratified_sample,
    summarise_source,
    tercile_labels,
)
from geoinfra.alternatives import (
    Alternative,
    Settings,
    SourceResult,
    generate_alternatives,
    path_cost,
)
from geoinfra.exploratory import step_weights

CELL = 0.5


def ring(rows=30, cols=60, penalty=4.0):
    """Two cheap corridors (top, bottom) joined by cheap end columns."""
    cost = np.full((rows, cols), penalty)
    cost[4, :] = cost[25, :] = 0.0
    cost[:, 1] = cost[:, cols - 2] = 0.0
    domain = np.ones((rows, cols), bool)
    weights = step_weights(domain, cost, CELL)
    return weights, (rows, cols), 15 * cols + 1, 15 * cols + cols - 2


def run(**kw):
    weights, shape, source, target = ring()
    base = {"k": 2, "radius": 2, "anchor": 4, "overlap_radius": 3, "max_overlap": 0.3}
    settings = Settings(**(base | kw))
    res = generate_alternatives(weights, shape, source, target, settings, CELL)
    return res, weights, shape, source, target, settings


# ---- sampling ------------------------------------------------------------- #
def fake_strata(n=60):
    sectors, levels = "ENWS", ("low", "mid", "high")
    return {
        f"N{i}": {
            "sector": sectors[i % 4],
            "distance": levels[(i // 4) % 3],
            "supply": levels[(i // 2) % 3],
        }
        for i in range(n)
    }


def test_sample_is_deterministic_and_independent_of_input_order():
    strata = fake_strata()
    a = stratified_sample(strata, 24, seed=7)
    shuffled = dict(reversed(list(strata.items())))
    assert a == stratified_sample(shuffled, 24, seed=7)
    assert len(set(a)) == 24
    assert a != stratified_sample(strata, 24, seed=8)  # the seed matters


def test_sample_balances_every_stratum_dimension():
    strata = fake_strata()
    chosen = stratified_sample(strata, 24, seed=1)
    for dim, classes in (("sector", 4), ("distance", 3), ("supply", 3)):
        counts = [
            sum(strata[k][dim] == c for k in chosen)
            for c in {s[dim] for s in strata.values()}
        ]
        assert len(counts) == classes
        assert max(counts) - min(counts) <= 1


def test_sample_returns_all_when_count_exceeds_population():
    strata = fake_strata(10)
    assert stratified_sample(strata, 99) == sorted(strata)


def test_terciles_and_bearing():
    labels = tercile_labels({f"k{i}": float(i) for i in range(9)})
    assert [labels[f"k{i}"] for i in range(9)] == ["low"] * 3 + ["mid"] * 3 + [
        "high"
    ] * 3
    assert bearing_sector(10, 0) == "E" and bearing_sector(0, 10) == "N"
    assert bearing_sector(-10, 1) == "W" and bearing_sector(0, -10) == "S"
    assert bearing_sector(0, 0) == "same_cell"


# ---- diversity, connectivity, cost --------------------------------------- #
def test_alternatives_are_spatially_distinct_from_the_reference():
    res, _, shape, *_, settings = run()
    s = summarise_source(res, shape, CELL, settings.overlap_radius, settings.anchor)
    assert s["produced"] == 2 and s["distinct_extra"] == 1 and s["duplicates"] == 0
    assert s["diversity_mean"] >= 0.7  # max_overlap 0.3 -> at most 30% near
    assert s["extra_cost_pct_mean"] >= 0.0
    assert s["max_pairwise_near"] <= 0.3


def test_every_path_is_connected_and_cost_is_recomputable():
    res, weights, shape, source, target, _ = run()
    for alt in res.alternatives:
        rows, cols = np.divmod(alt.cells, shape[1])
        assert alt.cells[0] == source and alt.cells[-1] == target
        assert (np.abs(np.diff(rows)) <= 1).all() and (np.abs(np.diff(cols)) <= 1).all()
        assert path_cost(weights, shape, alt.cells) == pytest.approx(alt.cost)
    assert res.alternatives[0].cost_ratio == pytest.approx(1.0)


def test_extra_cost_matches_the_cost_ratio():
    res, _, shape, *_, settings = run()
    s = summarise_source(res, shape, CELL, settings.overlap_radius, settings.anchor)
    ref, alt = res.alternatives
    assert s["per_alt"][0]["extra_cost_pct"] == pytest.approx(
        100 * (alt.cost / ref.cost - 1), abs=0.01
    )
    assert s["per_alt"][0]["extra_km_pct"] == pytest.approx(
        100 * (alt.length_km / ref.length_km - 1), abs=0.01
    )


def test_repeated_alternative_is_flagged_as_duplicate_not_counted():
    res, _, shape, *_, settings = run()
    ref, alt = res.alternatives
    twin = Alternative(
        2, "penalised", alt.cells.copy(), alt.length_km, alt.cost, alt.cost_ratio, 2
    )
    doubled = SourceResult(res.source, res.target, 3, [ref, alt, twin], 3)
    s = summarise_source(doubled, shape, CELL, settings.overlap_radius, settings.anchor)
    assert s["produced"] == 3 and s["distinct_extra"] == 1 and s["duplicates"] == 1
    assert s["per_alt"][1]["duplicate_of"] == 1


def test_source_without_alternatives_is_reported_not_invented():
    res, _, shape, *_, settings = run(k=1)
    s = summarise_source(res, shape, CELL, settings.overlap_radius, settings.anchor)
    assert s["distinct_extra"] == 0 and np.isnan(s["diversity_mean"])


# ---- parameter variation, stability, reproducibility ---------------------- #
def test_penalty_of_one_removes_the_discouragement():
    weak, *_ = run(penalty=1.0, radius=2)
    strong, *_ = run(penalty=4.0, radius=2)
    assert weak.produced <= strong.produced
    assert strong.produced == 2


def test_wider_corridor_does_not_shrink_what_is_pushed_away():
    narrow, _, shape, *_, s1 = run(radius=1)
    wide, _, _, *_, s2 = run(radius=6)
    a = summarise_source(narrow, shape, CELL, s1.overlap_radius, s1.anchor)
    b = summarise_source(wide, shape, CELL, s2.overlap_radius, s2.anchor)
    assert b["diversity_mean"] >= a["diversity_mean"] - 1e-9


def test_matched_share_identical_and_disjoint_paths():
    res, _, shape, *_ = run()
    ref, alt = (a.cells for a in res.alternatives)
    assert matched_share([alt], [alt], shape, 3) == [1.0]
    assert matched_share([alt], [ref], shape, 1)[0] < 0.2
    assert matched_share([alt], [], shape, 3) == [0.0]


def test_stability_same_settings_reproduces_the_same_alternatives():
    a, _, shape, *_ = run()
    b, *_ = run()
    ms = matched_share(
        [x.cells for x in a.alternatives[1:]],
        [x.cells for x in b.alternatives],
        shape,
        3,
    )
    assert ms == [1.0]
    sa = summarise_source(a, shape, CELL, 3, 4)
    sb = summarise_source(b, shape, CELL, 3, 4)
    assert sa == sb


def test_rank_correlation():
    assert rank_correlation([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert rank_correlation([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert np.isnan(rank_correlation([1, 1, 1], [1, 2, 3]))
    assert np.isnan(rank_correlation([1, 2], [1, 2]))
