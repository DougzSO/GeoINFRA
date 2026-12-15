"""The SP portal shows the SP-1c estimate, never the withdrawn inventory CO2."""

import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "site/static/data/modelar/pilot-sp-0"


def test_portal_does_not_show_the_withdrawn_inventory_co2() -> None:
    meta = (FOLDER / "meta.json").read_text("utf-8")
    plants = json.loads((FOLDER / "plants.geojson").read_text("utf-8"))["features"]

    assert "21318" not in meta and "7819" not in meta
    for feature in plants:
        properties = feature["properties"]
        assert not [key for key in properties if key.startswith("co2_")]
        assert properties["evidence_class"] in {"C", "D"}
        assert (properties["supply_central_kt"] is None) == (
            properties["evidence_class"] == "D"
        )
