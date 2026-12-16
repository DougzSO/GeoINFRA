"""SP portal.context_layers reproduce what the inventory view drew (ADR-0033).

The inventory "ties" layer is not a context layer any more: the links to the trunks are
the ``portal.trunk_links`` block, drawn only from the "Troncos" selection.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site/static/data/modelar"
META = json.loads((DATA / "pilot-sp-0/meta.json").read_text("utf-8"))
SP = yaml.safe_load((ROOT / "data/pilots/sp/pilot.yaml").read_text("utf-8"))
LAYERS = {layer["id"]: layer for layer in SP["portal"]["context_layers"]}

# Read from modelar-inventory.js at commit 7ce2da0: besides the six layers of
# meta.json, the view drew the state outline, the REPLAN marker and trunk labels.
EXTRAS = {"ctx_state", "ctx_destination", "ctx_trunk_labels"}
TYPE_OF = {
    "plants": "points",
    "corridors": "lines",
    "rings": "rings",
    "facilities": "points",
    "conservation": "areas",
}


def _inventory_ids() -> list[str]:
    return [layer["id"] for layer in META["layers"] if layer["id"] != "ties"]


def test_every_inventory_layer_is_a_context_layer() -> None:
    missing = [i for i in _inventory_ids() if f"ctx_{i}" not in LAYERS]
    assert missing == []
    assert EXTRAS <= set(LAYERS)
    assert set(LAYERS) == {f"ctx_{i}" for i in _inventory_ids()} | EXTRAS


@pytest.mark.parametrize(
    "inventory",
    [layer for layer in META["layers"] if layer["id"] != "ties"],
    ids=lambda layer: layer["id"],
)
def test_context_layer_keeps_the_inventory_choices(inventory: dict) -> None:
    layer = LAYERS[f"ctx_{inventory['id']}"]
    assert layer["type"] == TYPE_OF[inventory["id"]]
    assert layer["label"] == inventory["label"]
    assert layer["visible"] is inventory["on"]
    if "file" in inventory:
        assert layer["file"] == f"pilot-sp-0/{inventory['file']}"
    if "color" in inventory:
        assert layer["style"]["color"] == inventory["color"]
    if "styles" in inventory:
        assert layer["style"]["color_by"]["field"] == inventory["style_key"]
        assert layer["style"]["color_by"]["values"] == inventory["styles"]


def test_outline_marker_labels_and_rings_match_the_inventory() -> None:
    assert LAYERS["ctx_state"]["file"] == "pilot-sp-0/state.geojson"
    assert LAYERS["ctx_state"]["visible"] is True
    centre = LAYERS["ctx_rings"]["center"]
    assert (centre["lat"], centre["lon"]) == (
        META["destination"]["lat"],
        META["destination"]["lon"],
    )
    item = LAYERS["ctx_destination"]["items"][0]
    assert (item["lat"], item["lon"]) == (
        META["destination"]["lat"],
        META["destination"]["lon"],
    )
    assert LAYERS["ctx_rings"]["radii_km"] == META["rings_km"]
    labels = [
        [i["lat"], i["lon"], i["text"]] for i in LAYERS["ctx_trunk_labels"]["items"]
    ]
    assert labels == META["trunk_labels"]
    assert LAYERS["ctx_plants"]["highlight_top"]["count"] == META["highlight_default"]


def test_plant_popup_has_name_supply_class_and_distances() -> None:
    fields = [f["field"] for f in LAYERS["ctx_plants"]["popup_fields"]]
    assert fields == [
        "name", "subsector", "supply_{case}_kt", "evidence_class",
        "dist_osbra_km", "dist_gasbol_km", "dist_replan_km", "quality_flags",
    ]  # fmt: skip
    columns = {name for name, _ in META["table"]["columns"]}
    assert {f for f in fields if "{case}" not in f} <= columns
    sample = json.loads((DATA / "pilot-sp-0/plants.geojson").read_text("utf-8"))[
        "features"
    ][0]
    for case in ("low", "central", "high"):
        assert f"supply_{case}_kt" in sample["properties"]


def test_every_context_layer_points_to_an_existing_file() -> None:
    for layer in LAYERS.values():
        for key in ("file", "node_map"):
            if key in layer:
                assert (DATA / layer[key]).is_file(), (layer["id"], layer[key])
        if layer["type"] in {"outline", "areas", "lines", "points"}:
            assert "file" in layer


def test_ids_are_unique_and_do_not_collide_with_other_views() -> None:
    ids = [layer["id"] for layer in SP["portal"]["context_layers"]]
    assert len(ids) == len(set(ids))
    shortcode = (ROOT / "site/layouts/shortcodes/modelar.html").read_text("utf-8")
    template = shortcode.split('<template data-view="corridors">')[1].split(
        "</template>"
    )[0]
    corridors_view = set(re.findall(r'data-layer="([^"]+)"', template))
    assert corridors_view and not corridors_view & set(ids)
    assert not set(_inventory_ids()) & set(ids)  # the inventory ids stay unprefixed
    assert all(re.fullmatch(r"ctx_[a-z0-9_]+", i) for i in ids)


def test_draw_order_is_unique_and_references_resolve() -> None:
    orders = [layer["draw_order"] for layer in LAYERS.values()]
    assert len(orders) == len(set(orders))
    for layer in LAYERS.values():
        for ref in (layer.get("follows"), layer.get("sum_of", {}).get("layer")):
            assert ref is None or ref in LAYERS
        assert layer["attribution"]


def test_plant_node_map_covers_every_plant_with_an_estimate() -> None:
    nodes = json.loads((DATA / "pilot-sp-0/plant-nodes.json").read_text("utf-8"))
    plants = json.loads((DATA / "pilot-sp-0/plants.geojson").read_text("utf-8"))[
        "features"
    ]
    with_estimate = {
        f["properties"]["plant_id"]
        for f in plants
        if f["properties"]["supply_central_kt"] is not None
    }
    assert with_estimate <= set(nodes)


def test_es_context_layers_exist_and_stay_in_its_folders() -> None:
    """ES declares its own layers (no SP file), each file is present and labelled."""
    es = yaml.safe_load((ROOT / "data/pilots/es/pilot.yaml").read_text("utf-8"))
    layers = es["portal"]["context_layers"]
    assert {layer["id"] for layer in layers} >= {
        "ctx_state",
        "ctx_emitters",
        "ctx_pipelines",
        "ctx_fields",
        "ctx_ports",
        "ctx_terminals",
    }
    for layer in layers:
        for key in ("file", "node_map"):
            if key in layer:
                assert not layer[key].startswith("pilot-sp"), layer["id"]
                assert (DATA / layer[key]).exists(), layer[key]
        assert layer["attribution"]


def test_es_emitters_without_supply_stay_visible_and_unmapped() -> None:
    """Sources without a value are drawn (faded) and never receive a zero."""
    emitters = json.loads((DATA / "es/context_emitters.geojson").read_text("utf-8"))[
        "features"
    ]
    nodes = json.loads((DATA / "es/context_emitter-nodes.json").read_text("utf-8"))
    by_source = {
        f["properties"]["source_id"]: f["properties"]
        for f in emitters
        if f["properties"].get("source_id")
    }
    assert set(by_source) == {"O1", "O2", "O3", "C1", "C2"}
    assert by_source["O3"]["supply_central_kt"] == 394.0
    assert by_source["O3"]["evidence_class"] == "HIPÓTESE"
    for name in ("O1", "O2", "C1", "C2"):
        assert by_source[name]["supply_central_kt"] is None
    assert sorted(nodes.values()) == ["C1", "C2", "O1", "O2", "O3"]


def test_compiled_contract_carries_the_layers() -> None:
    compiled = json.loads(
        (ROOT / "site/static/modelar/engine/pilots/sp.json").read_text("utf-8")
    )
    assert compiled["portal"] == SP["portal"]


def test_there_is_no_ties_layer_and_the_links_are_a_block_of_their_own() -> None:
    assert not [i for i, layer in LAYERS.items() if layer["type"] == "ties"]
    assert "ctx_ties" not in LAYERS
    links = SP["portal"]["trunk_links"]
    assert links["follows"] in LAYERS and LAYERS[links["follows"]]["type"] == "points"
    assert (DATA / links["file"]).is_file()
    assert "visible" not in links  # no toggle: the links follow the Troncos selection
    assert links["draw_order"] not in {layer["draw_order"] for layer in LAYERS.values()}
    assert links["id"] not in LAYERS
    ends = json.loads((DATA / links["file"]).read_text("utf-8"))
    plants = json.loads((DATA / "pilot-sp-0/plants.geojson").read_text("utf-8"))[
        "features"
    ]
    assert set(ends) == {f["properties"]["plant_id"] for f in plants}
    # the legend of the links never calls them a route or a connection
    assert "não são traçado" in links["legend"]
