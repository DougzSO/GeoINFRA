"""Nodes and edges from source-declared pipeline endpoints.

A connection exists only when a source record declares both endpoints. Geometry
is used to report contradictions, never to create or merge anything. Names that
merely look alike stay as separate nodes until someone confirms the alias.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import combinations
from typing import Any

# Endpoint kinds that name one installation, so identical declared names inside
# the same layer are one node. Every other kind (a field is an area; "PLEM-1" or
# "VALVULA DE BLOQUEIO 03" are generic codes) gets one node per edge.
SHARED_KINDS = frozenset(
    {
        "collection_station",
        "delivery_station",
        "platform",
        "satellite",
        "station",
        "treatment_unit",
    }
)
_KIND_RULES = (
    ("field_area", r"^CAMPO DE PRODUCAO\b"),
    ("treatment_unit", r"^(UNIDADE DE TRATAMENTO|UTG)\b"),
    ("collection_station", r"^ESTACAO COLETORA\b"),
    ("station", r"^ESTACAO\b"),
    ("platform", r"^PLATAFORMA\b"),
    ("satellite", r"^SATELITE\b"),
    ("delivery_station", r"^EDG-"),
    ("subsea_end", r"^(PLEM|PLET)\b"),
    ("valve", r"^(VALVULA|AREA DE VALVULA)\b|\bSDV-"),
    ("delivery_point", r"^PE\b"),
    ("tie_in", r"\(KM [\d.,]+\)"),
)
_LIFECYCLE = {"EXISTENTE": "existing_declared", "INDICATIVO": "indicative"}
GEOMETRY_GAP_LIMIT_KM = 1.0


def normalize_name(value: Any) -> str:
    """Upper case without accents or repeated spaces; no other rewriting."""
    decomposed = unicodedata.normalize("NFKD", str(value or ""))
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(plain.upper().split())


def endpoint_kind(name: str) -> str:
    normalized = normalize_name(name)
    for kind, pattern in _KIND_RULES:
        if re.search(pattern, normalized):
            return kind
    return "unclassified"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalize_name(value).lower()).strip("-")


def distance_km(a: Iterable[float], b: Iterable[float]) -> float:
    """Short-range distance on a local equirectangular projection."""
    (x1, y1), (x2, y2) = tuple(a)[:2], tuple(b)[:2]
    kx = 111.32 * math.cos(math.radians((y1 + y2) / 2))
    return math.hypot((x2 - x1) * kx, (y2 - y1) * 110.57)


def lifecycle_of(attributes: Mapping[str, Any]) -> str:
    """Existing or indicative only when the source category says so."""
    return _LIFECYCLE.get(normalize_name(attributes.get("Categoria")), "not_declared")


@dataclass(frozen=True)
class PipelineLayer:
    layer_id: int
    service: str  # "gas" or "oil"; services never share nodes
    source_id: str


def _text(attributes: Mapping[str, Any], field: str) -> str:
    return str(attributes.get(field) or "").strip()


def _declared(features: list[Mapping[str, Any]], field: str) -> str:
    values = (_text(f["attributes"], field) for f in features)
    return " | ".join(dict.fromkeys(v for v in values if v))


def _ends(features: list[Mapping[str, Any]]) -> list[list[float]]:
    return [
        point
        for feature in features
        for path in (feature.get("geometry") or {}).get("paths") or []
        if path
        for point in (path[0], path[-1])
    ]


def build_pipeline_network(
    features: Iterable[Mapping[str, Any]], layer: PipelineLayer
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[int]]:
    """Return nodes, edges and the FIDs that declare fewer than two endpoints.

    Features with the same name, class, origin and destination become one edge
    that lists all of them. Such a group may be segments or duplicates, so its
    length is left empty.
    """
    groups: dict[tuple[str, ...], list[Mapping[str, Any]]] = {}
    without_endpoints: list[int] = []
    for feature in sorted(features, key=lambda f: f["attributes"]["FID"]):
        attributes = feature["attributes"]
        origin = normalize_name(attributes.get("Origem"))
        destination = normalize_name(attributes.get("Destino"))
        if not origin or not destination:
            without_endpoints.append(attributes["FID"])
            continue
        key = (
            normalize_name(attributes.get("Nome")),
            normalize_name(attributes.get("Classifica")),
            origin,
            destination,
        )
        groups.setdefault(key, []).append(feature)

    nodes: dict[str, dict[str, Any]] = {}
    incident: dict[str, list[list[Mapping[str, Any]]]] = {}
    edges: list[dict[str, Any]] = []
    for members in groups.values():
        first = members[0]["attributes"]
        fids = [m["attributes"]["FID"] for m in members]
        edge_id = f"edge:es/{layer.layer_id}/{fids[0]}"
        ends: list[str] = []
        for role, name_field, concession_field in (
            ("from", "Origem", "Concess_O"),
            ("to", "Destino", "Concess_D"),
        ):
            name = _text(first, name_field)
            kind = endpoint_kind(name)
            node_id = f"node:es/{layer.service}/{slug(name)}"
            if kind not in SHARED_KINDS:
                node_id += f"--{fids[0]}-{role}"
            node = nodes.setdefault(
                node_id,
                {
                    "node_id": node_id,
                    "label": name,
                    "node_type": "junction" if kind == "tie_in" else "facility",
                    "longitude": None,
                    "latitude": None,
                    "crs": "EPSG:4674",
                    "source_id": layer.source_id,
                    "source_feature_id": [],
                    "validation_status": "source_observed",
                    "endpoint_kind": kind,
                    "declared_concessions": [],
                },
            )
            if kind == "field_area":
                node["node_type"] = "unknown"
            elif kind == "delivery_point":
                node["node_type"] = "terminal"
            node["source_feature_id"] += [str(fid) for fid in fids]
            concession = _declared(members, concession_field)
            if concession and concession not in node["declared_concessions"]:
                node["declared_concessions"].append(concession)
            incident.setdefault(node_id, []).append(members)
            ends.append(node_id)

        single = len(members) == 1
        length = first.get("Exten_Km") if single else None
        edges.append(
            {
                "edge_id": edge_id,
                "from_node": ends[0],
                "to_node": ends[1],
                "mode": "pipeline",
                # Declared origin to destination; reversibility is not assessed.
                "directed": True,
                "asset_id": f"provisional:ipr-ccus/{layer.layer_id}/FID/{fids[0]}",
                "source_id": layer.source_id,
                "source_feature_id": ";".join(map(str, fids)),
                "geometry_ref": f"ipr-ccus/{layer.layer_id}/FID={fids[0]}",
                "length_value": length or None,
                "length_unit": "km" if length else None,
                "weight": None,
                "weight_unit": None,
                "validation_status": "source_observed",
                "name": _text(first, "Nome"),
                "service": layer.service,
                "classification": _text(first, "Classifica"),
                "lifecycle": _declared_lifecycle(members),
                "connectivity_evidence": "source_declared_endpoints",
                "declared_lengths_km": _declared(members, "Exten_Km"),
                "declared_fluid": _declared(members, "Fluido"),
                "declared_diameter_in": _declared(members, "Diam_Pol"),
                "declared_capacity_m3d": _declared(members, "Cap_m3d"),
                "grouped_features": len(members),
            }
        )

    for node_id, node in nodes.items():
        gap = _geometry_gap(incident[node_id])
        node["source_feature_id"] = ";".join(dict.fromkeys(node["source_feature_id"]))
        node["declared_concessions"] = " | ".join(node["declared_concessions"])
        node["geometry_gap_km"] = None if gap is None else round(gap, 2)
        node["geometry_check"] = (
            "not_checkable"
            if gap is None
            else "consistent"
            if gap <= GEOMETRY_GAP_LIMIT_KM
            else "mismatch"
        )
    return list(nodes.values()), edges, without_endpoints


def _declared_lifecycle(members: list[Mapping[str, Any]]) -> str:
    values = {lifecycle_of(m["attributes"]) for m in members}
    return values.pop() if len(values) == 1 else "not_declared"


def _geometry_gap(edges: list[list[Mapping[str, Any]]]) -> float | None:
    """Largest of the smallest end-to-end distances between incident edges."""
    ends = [points for members in edges if (points := _ends(members))]
    if len(ends) < 2:
        return None
    return max(
        min(distance_km(a, b) for a in left for b in right)
        for left, right in combinations(ends, 2)
    )


def connected_components(edges: Iterable[Mapping[str, Any]]) -> list[set[str]]:
    """Weakly connected node sets, largest first; direction is ignored."""
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        while parent.setdefault(node, node) != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for edge in edges:
        parent[find(edge["from_node"])] = find(edge["to_node"])
    components: dict[str, set[str]] = {}
    for node in list(parent):
        components.setdefault(find(node), set()).add(node)
    return sorted(components.values(), key=lambda c: (-len(c), min(c)))
