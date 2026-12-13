from geoinfra.arcgis_audit import ArcGISQueryError, audit_layer, inventory_service

SERVICE = "https://example.org/FeatureServer"


def _fake_fetch(url, params):
    if url == SERVICE:
        return {
            "layers": [
                {"id": 1, "name": "A", "geometryType": "esriGeometryPoint"},
                {"id": 2, "name": "B", "geometryType": "esriGeometryPoint"},
            ]
        }
    if url == f"{SERVICE}/1":
        return {
            "name": "A",
            "geometryType": "esriGeometryPoint",
            "objectIdField": "FID",
            "extent": {"spatialReference": {"wkid": 102100, "latestWkid": 3857}},
            "editingInfo": {"dataLastEditDate": 1754684956774},
            "fields": [
                {"name": "FID", "type": "esriFieldTypeOID"},
                {"name": "UF", "type": "esriFieldTypeString"},
                {"name": "CO2", "type": "esriFieldTypeDouble"},
            ],
        }
    if url == f"{SERVICE}/2/query":
        return {"error": {"code": 504, "message": "timeout"}}
    if "returnCountOnly" in params:
        return {"count": 0 if "IS NULL" in params["where"] else 3}
    if "returnIdsOnly" in params:
        return {"objectIds": [1, 2, 2]}
    if "returnExtentOnly" in params:
        raise ArcGISQueryError("extent unavailable")
    assert "outStatistics" in params
    return {"features": [{"attributes": {"UF": "PR", "n": 3}}]}


def test_inventory_keeps_failed_count_unknown_instead_of_zero() -> None:
    first, second = inventory_service(_fake_fetch, SERVICE)

    assert (first["feature_count"], first["error"]) == (3, None)
    assert second["feature_count"] is None
    assert "504" in second["error"]


def test_layer_audit_reports_schema_integrity_and_partial_errors() -> None:
    queries = []

    def fetch(url, params):
        queries.append(params)
        return _fake_fetch(url, params)

    report = audit_layer(fetch, SERVICE, 1)

    assert report["source_wkid"] == 3857
    assert report["data_last_edit"] == "2025-08-08"
    assert report["object_ids"] == {"returned": 3, "unique": 2}
    assert report["missing_values"] == {"UF": 0, "CO2": 0}
    assert report["count_by_state"] == {"PR": 3}
    assert report["extent_sirgas2000"] is None
    assert report["errors"] == ["extent: extent unavailable"]
    wheres = {query.get("where") for query in queries}
    assert "UF IS NULL OR UF = ''" in wheres
    assert "CO2 IS NULL" in wheres
    assert not any("outFields" in query for query in queries)


def test_metadata_only_modes_send_no_query() -> None:
    def fetch(url, params):
        assert not url.endswith("/query")
        return _fake_fetch(url, params)

    report = audit_layer(fetch, SERVICE, 1, aggregates=False)
    records = inventory_service(fetch, SERVICE, with_counts=False)

    assert [field["name"] for field in report["fields"]] == ["FID", "UF", "CO2"]
    assert "feature_count" not in report
    assert [record["feature_count"] for record in records] == [None, None]
