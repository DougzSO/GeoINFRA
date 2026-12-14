"""Parameter registry: inventory, validation, edit restrictions and history (P0)."""

import copy
import csv
import dataclasses
import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from geoinfra import parameters as p
from geoinfra import screening, stability, ttea

ROOT = Path(__file__).resolve().parents[1]
ASSUMPTIONS = ROOT / "data/assumptions"
PILOT = ROOT / "data/networks/pilot_es_hypothetical"
HISTORY = {
    PILOT / "parameters.json": (
        "a86af20b24e13cfee8e12f57076e107df54704b718533964eba11f2e31a9893c"
    ),
    PILOT / "v8E/parameters.json": (
        "032e6ea1b883c76e16dccd7745a8fba835be157dc300a38ee1c5b9305c597a52"
    ),
}
REGISTRY = p.registry()
EDITABLE = sorted(k for k, v in REGISTRY.items() if v["user_editable"])
LOCKED = sorted(set(REGISTRY) - set(EDITABLE))


def v8e() -> dict:
    return p.load_configuration(PILOT / "v8E/parameters.json")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_registry_keeps_the_96_inventory_items_and_their_classification() -> None:
    inventory = read_csv(ASSUMPTIONS / "parameter-inventory.csv")
    assert [r["parametro_id"] for r in inventory] == list(REGISTRY)
    for row in inventory:
        entry = REGISTRY[row["parametro_id"]]
        assert entry["category"] == row["categoria"]
        assert entry["unit"] == row["unidade"]
        assert entry["source"] == row["fonte_ou_justificativa"]
    assert Counter(v["category"] for v in REGISTRY.values()) == {
        "editavel": 42,
        "avancado": 37,
        "fixo_protegido": 8,
        "dado_externo": 4,
        "derivado": 5,
    }


def test_implementation_status_is_separate_from_category() -> None:
    assert Counter(v["status"] for v in REGISTRY.values()) == {
        "consumed": 56,
        "consumed_by_ttea": 19,
        "reserved": 11,
        "portal_only": 1,
        "external": 4,
        "derived": 5,
    }
    assert REGISTRY["cenario.vazao"]["category"] == "editavel"
    assert not REGISTRY["cenario.vazao"]["user_editable"]


@pytest.mark.parametrize("path", list(HISTORY), ids=["historical", "8E"])
def test_historical_configurations_are_preserved_and_valid(path: Path) -> None:
    content = path.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(content).hexdigest() == HISTORY[path]
    p.validate_configuration(json.loads(content))


def alternative(identifier: str, configuration: dict):
    """A different admissible value for an editable parameter."""
    entry = REGISTRY[identifier]
    kind = entry["type"]
    reference = configuration["scenarios"]["S_ref"]
    name = identifier.split(".", 1)[1]
    if kind == "weight":
        return reference["penalties"].get(name, 30) + 1
    if kind == "block":
        return 30
    if kind == "factor":
        return 0.5
    if kind == "positive":
        current = (
            p.default_value(identifier)
            if entry["binding"] == "default"
            else configuration[entry["binding"].removeprefix("config:")]
        )
        return current * 2
    if kind == "integer":
        if "options" in entry:
            return 500
        return p.default_value(identifier) + 1
    if kind == "increasing":
        return [v * 1.1 for v in p.default_value(identifier)]
    if kind == "codes":
        return ["R1a"]
    if kind == "thresholds":
        return {"report": [0.7, 0.8, 0.9], "stable_overlap": 0.8, "run_share": 0.8}
    if kind == "assets":
        entries = configuration[entry["binding"].removeprefix("config:")]
        return dict(list(entries.items())[:1])
    raise AssertionError(f"no alternative for {identifier} ({kind})")


def engine_input(configuration: dict) -> str:
    """Everything the engine reads: resolved scenarios, settings and endpoints."""
    scenarios = configuration["scenarios"]
    return json.dumps(
        [
            dataclasses.asdict(p.engine_settings(configuration)),
            {n: p._resolve(scenarios, n) for n in scenarios},
            configuration["origins"],
            configuration["destinations"],
        ],
        sort_keys=True,
    )


@pytest.mark.parametrize("identifier", EDITABLE)
def test_changing_an_editable_parameter_reaches_the_engine(identifier: str) -> None:
    original = v8e()
    untouched = copy.deepcopy(original)
    changed = p.set_parameter(
        original,
        identifier,
        alternative(identifier, original),
        justification="teste",
    )
    assert original == untouched
    assert engine_input(changed) != engine_input(original)


@pytest.mark.parametrize("identifier", LOCKED)
def test_protected_external_derived_and_reserved_values_are_refused(
    identifier: str,
) -> None:
    with pytest.raises(p.ParameterError, match="not editable"):
        p.set_parameter(v8e(), identifier, 1, justification="teste")


def test_advanced_changes_need_a_justification() -> None:
    with pytest.raises(p.ParameterError, match="justification"):
        p.set_parameter(v8e(), "bloqueio.mangue", 30)
    edited = v8e()
    edited["engine"] = {"regra.dedup_drenagem": 200}
    with pytest.raises(p.ParameterError, match="justification"):
        p.validate_configuration(edited)


@pytest.mark.parametrize(
    "identifier, value",
    [
        ("peso.uc_apa", -1),
        ("peso.uc_apa", float("nan")),
        ("peso.uc_apa", True),
        ("peso.uc_apa", "3"),
        ("fator.colocation_pipeline", 0),
        ("fator.colocation_pipeline", 1.2),
        ("malha.resolucao", 100),
        ("regra.declividade_limites", [8, 8, 30, 46, 100]),
        ("regra.ordem_travessia", [5, 3]),
        ("regra.planicie_unidades", ["R9"]),
        ("sens.rodadas", 0),
        ("cenario.origem", {"O1": {"name": "x", "asset_id": "inexistente"}}),
    ],
)
def test_invalid_values_are_rejected(identifier: str, value) -> None:
    with pytest.raises(p.ParameterError):
        p.set_parameter(v8e(), identifier, value, justification="teste")


def test_units_are_checked() -> None:
    change = {"justification": "teste"}
    p.set_parameter(v8e(), "regra.coloc_distancia", 800, unit="m", **change)
    with pytest.raises(p.ParameterError, match="unit"):
        p.set_parameter(v8e(), "regra.coloc_distancia", 0.8, unit="km", **change)


@pytest.mark.parametrize(
    "change",
    [
        lambda c: c.update(peso_extra=1),
        lambda c: c.pop("colocation_distance_m"),
        lambda c: c.update(crs_grid="EPSG:4326"),
        lambda c: c["scenarios"]["S_ref"]["penalties"].update(desconhecida=1),
        lambda c: c["scenarios"]["S_ref"].update(peso=1),
        lambda c: c["scenarios"]["S_ref"].update(block=["B"]),
        lambda c: c["scenarios"]["S_ref"].update(unblock=["sitio_arqueologico"]),
        lambda c: c["classes"]["caverna"].update(group="C"),
        lambda c: c.update(engine={"regra.entorno_duto": 1}),
        lambda c: c.update(engine={"dominio.duto_vazao": [1, 2]}),
        lambda c: c.update(engine={"res.custo": 1}),
        lambda c: c.update(engine={"nao.existe": 1}),
    ],
)
def test_configuration_cannot_add_unknown_or_weaken_protected(change) -> None:
    configuration = v8e()
    change(configuration)
    with pytest.raises(p.ParameterError):
        p.validate_configuration(configuration)


def test_heritage_exception_is_only_the_recorded_historical_scenario() -> None:
    assert REGISTRY["bloqueio.caverna"]["allowed_exceptions"] == ["S_perm"]
    configuration = v8e()
    assert "A" in configuration["scenarios"]["S_perm"]["block"]
    configuration["scenarios"]["S_novo"] = configuration["scenarios"]["S_perm"]
    with pytest.raises(p.ParameterError, match="protected"):
        p.validate_configuration(configuration)


def test_protected_limits_are_read_from_the_registry() -> None:
    assert ttea.PIPELINE_FLOW_T_PER_DAY == (1000.0, 20000.0)
    assert ttea.PIPELINE_LENGTH_KM == (100.0, 500.0)
    assert ttea.RAIL_MAX_KM == 800.0
    assert screening.TI_QUILOMBOLA_KM == p.default_value("regra.entorno_duto")
    assert stability.NEAR_M == p.default_value("sens.proximidade")


def test_every_engine_setting_is_read_by_the_engine() -> None:
    code = "".join(
        (ROOT / "scripts" / name).read_text("utf-8")
        for name in (
            "build_hypothetical_corridors.py",
            "vmbe_v8e.py",
            "build_modelar_8e.py",
        )
    )
    for field in dataclasses.fields(p.EngineSettings):
        assert (
            f"settings.{field.name}" in code or f'parameters["{field.name}"]' in code
        ), f"{field.name} is declared but not read"


def test_external_and_ttea_references_exist() -> None:
    for identifier, entry in REGISTRY.items():
        binding = entry["binding"] or ""
        if not binding.startswith("file:"):
            continue
        name, _, record = binding.removeprefix("file:").partition("#")
        rows = read_csv(ROOT / name)
        if record:
            assert record in {next(iter(r.values())) for r in rows}, identifier


def test_slope_default_is_exactly_25_degrees_not_the_rounded_value() -> None:
    import math

    limits = p.default_value("regra.declividade_limites")
    assert limits[3] == 100 * math.tan(math.radians(25))


def test_preparation_change_gets_its_own_grid_cache() -> None:
    reference = v8e()
    assert p.engine_settings(reference).cache_suffix() == ""
    wider = p.set_parameter(
        reference, "regra.coloc_distancia", 1000, justification="teste"
    )
    suffix = p.engine_settings(wider).cache_suffix()
    assert suffix and suffix == p.engine_settings(wider).cache_suffix()
    weights = p.set_parameter(reference, "peso.brejo", 20)
    assert p.engine_settings(weights).cache_suffix() == ""


def test_stability_thresholds_change_the_verdict() -> None:
    near, far = [1.0] * 10, [0.85] * 10
    assert stability.summarise_runs(near, far)["stable_90_90"] is False
    assert stability.summarise_runs(near, far, stable_overlap=0.8)["stable_90_90"]
