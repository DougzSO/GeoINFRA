import io
import json
import sys
import urllib.parse
from pathlib import Path

import pytest

pytest.importorskip("shapely")  # geo extra; not installed by the CI job
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import fetch_sp1a  # noqa: E402
import fetch_sp1b  # noqa: E402

KEY = "ibge_bc250-barragem_sp_2025"


def collection(ids):
    feature = {"type": "Point", "coordinates": [-48.0, -22.0]}
    items = [
        {"type": "Feature", "id": f"f{i}", "geometry": feature, "properties": {"n": i}}
        for i in ids
    ]
    return json.dumps({"type": "FeatureCollection", "features": items}).encode()


class Response(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body) if length is None else length)}


class Service:
    """A WFS with three features, served from memory."""

    def __init__(self):
        self.calls = []
        self.failures = 0
        self.truncated = False

    def __call__(self, request, timeout):
        self.calls.append(request.full_url)
        query = dict(
            urllib.parse.parse_qsl(urllib.parse.urlsplit(request.full_url).query)
        )
        if query.get("resultType") == "hits":
            return Response(b'<c numberOfFeatures="3"/>')
        if self.failures:
            self.failures -= 1
            raise OSError("connection reset")
        start = int(query.get("startIndex", 0))
        body = collection(range(start, min(start + int(query["count"]), 3)))
        return Response(body, len(body) + 1 if self.truncated else None)


@pytest.fixture
def service(monkeypatch):
    fake = Service()
    monkeypatch.setattr(fetch_sp1a.urllib.request, "urlopen", fake)
    monkeypatch.setattr(fetch_sp1a.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(
        fetch_sp1b.shutil, "disk_usage", lambda path: type("U", (), {"free": 1e12})
    )
    monkeypatch.delenv("GEOINFRA_DATA_ROOT", raising=False)
    return fake


def run(*extra):
    return fetch_sp1b.main(["--only", KEY, "--page", "2", *extra])


def pages(root):
    return sorted(root.rglob("*.geojson"))


def manifest(root):
    return json.loads(fetch_sp1b.manifest_path(root, KEY).read_text("utf-8"))


def test_root_from_argument_creates_folders_and_verified_hashes(service, tmp_path):
    assert run("--root", str(tmp_path)) == 0
    assert [p.parent.relative_to(tmp_path).as_posix() for p in pages(tmp_path)] == [
        f"raw/sp/hydrology/ibge/{KEY}"
    ] * 2
    record = manifest(tmp_path)
    assert record["complete"] and record["features"] == 3
    assert [f["sha256"] for f in record["files"]] == [
        fetch_sp1b.sha256(p) for p in pages(tmp_path)
    ]
    assert fetch_sp1b.verify(tmp_path, record) == ([], [])


def test_root_from_environment_and_argument_precedence(service, tmp_path, monkeypatch):
    monkeypatch.setenv("GEOINFRA_DATA_ROOT", str(tmp_path / "env"))
    assert run() == 0 and pages(tmp_path / "env")
    assert run("--root", str(tmp_path / "arg")) == 0 and pages(tmp_path / "arg")


def test_no_root_is_an_error(service):
    with pytest.raises(SystemExit):
        run()


def test_root_inside_the_repository_is_refused(service):
    target = fetch_sp1b.ROOT / "site/static/never"
    with pytest.raises(SystemExit):
        run("--root", str(target))
    assert not target.exists() and not service.calls


def test_intact_download_is_not_requested_again(service, tmp_path):
    run("--root", str(tmp_path))
    before = manifest(tmp_path)
    service.calls.clear()
    assert run("--root", str(tmp_path)) == 0
    assert service.calls == [] and manifest(tmp_path) == before


def test_missing_page_is_fetched_and_the_others_are_kept(service, tmp_path):
    run("--root", str(tmp_path))
    first, second = pages(tmp_path)
    second.unlink()
    service.calls.clear()
    assert run("--root", str(tmp_path)) == 0
    assert second.exists() and len(service.calls) == 2  # count and one page


def test_changed_file_stops_the_layer_without_overwriting(service, tmp_path):
    run("--root", str(tmp_path))
    first = pages(tmp_path)[0]
    first.write_bytes(collection([9]))
    service.calls.clear()
    assert run("--root", str(tmp_path)) == 1
    assert first.read_bytes() == collection([9]) and service.calls == []
    with pytest.raises(ValueError, match="changed"):
        fetch_sp1b.register(tmp_path, tmp_path / "register.csv")


def test_transient_failure_is_retried(service, tmp_path):
    service.failures = 2
    assert run("--root", str(tmp_path)) == 0


@pytest.mark.parametrize("failure", ["failures", "truncated"])
def test_persistent_failure_leaves_no_page_and_no_manifest(service, tmp_path, failure):
    setattr(service, failure, 99)
    assert run("--root", str(tmp_path)) == 1
    assert pages(tmp_path) == []
    assert not fetch_sp1b.manifest_path(tmp_path, KEY).exists()


def test_register_lists_each_layer_with_its_terms_class(service, tmp_path):
    run("--root", str(tmp_path))
    rows = fetch_sp1b.register(tmp_path, tmp_path / "register.csv")
    assert [r["source_id"] for r in rows] == [KEY]
    assert rows[0]["terms_class"] == fetch_sp1b.OPEN_DATA
    assert rows[0]["content_validation"] == "not done"
    assert rows[0]["redistribution_release"] == "not released"


def test_sensitive_layers_go_to_the_restricted_folder():
    for spec in fetch_sp1b.LAYERS.values():
        assert spec.get("sensitive", False) == spec["folder"].startswith("restricted/")
