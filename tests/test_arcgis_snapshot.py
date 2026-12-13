import json

import pytest

from geoinfra.arcgis_snapshot import (
    AreaIndex,
    distance_to_rings_km,
    profile_features,
    read_features,
    snapshot_layer,
)

SQUARE = [[[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]]
HOLE = [[[4, 4], [4, 6], [6, 6], [6, 4], [4, 4]]]


def _pages(url, params):
    offset = int(params["resultOffset"])
    features = [{"attributes": {"FID": n, "UF": ""}} for n in (1, 2, 3)]
    page = features[offset : offset + 2]
    return json.dumps(
        {"features": page, "exceededTransferLimit": offset + 2 < len(features)}
    ).encode()


def test_snapshot_paginates_reuses_and_detects_tampering(tmp_path) -> None:
    target = tmp_path / "layer"
    manifest = snapshot_layer(
        _pages, "https://x/0", target, order_by="FID", geometry=False, page_size=2
    )

    assert manifest["records"] == 3
    assert [page["records"] for page in manifest["pages"]] == [2, 1]
    assert [f["attributes"]["FID"] for f in read_features(target)] == [1, 2, 3]

    def offline(url, params):
        raise AssertionError("a complete snapshot must not be fetched again")

    again = snapshot_layer(
        offline, "https://x/0", target, order_by="FID", geometry=False
    )
    assert again == manifest

    (target / "page_0001.json").write_bytes(b'{"features": []}')
    with pytest.raises(ValueError, match="Hash mismatch"):
        list(read_features(target))


def test_profile_counts_ids_blanks_geometry_and_extent() -> None:
    features = [
        {"attributes": {"FID": 1, "UF": "PR"}, "geometry": {"x": -50, "y": -25}},
        {"attributes": {"FID": 1, "UF": " "}, "geometry": {"x": -48, "y": -24}},
        {"attributes": {"FID": None, "UF": None}},
    ]

    profile = profile_features(features, "FID")

    assert (profile["records"], profile["unique_ids"], profile["null_ids"]) == (3, 1, 1)
    assert profile["missing_values"] == {"FID": 1, "UF": 2}
    assert profile["records_without_geometry"] == 1
    assert profile["extent"] == [-50, -25, -48, -24]


def test_area_lookup_respects_holes_and_overlaps() -> None:
    index = AreaIndex([("A", SQUARE + HOLE), ("B", [[[8, 8], [8, 12], [12, 12],
                       [12, 8], [8, 8]]])])  # fmt: skip

    assert index.locate(1, 1) == "A"
    assert index.locate(5, 5) is None
    assert index.locate(9, 9) is None
    assert index.locate(11, 11) == "B"
    assert index.locate_paths([[[1, 1], [11, 11]]]) == {"A", "B"}


def test_distance_is_zero_inside_and_measured_to_the_nearest_edge() -> None:
    assert distance_to_rings_km(1, 1, SQUARE) == 0
    assert distance_to_rings_km(11, 0, SQUARE) == pytest.approx(111.32, rel=1e-3)
