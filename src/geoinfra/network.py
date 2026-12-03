"""Small, deterministic graph utilities for explicitly defined networks."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PathResult:
    """A shortest path over caller-supplied non-negative edge weights."""

    nodes: tuple[str, ...]
    edges: tuple[str, ...]
    total_weight: float


def shortest_path(
    edges: Iterable[Mapping[str, Any]],
    origin: str,
    destination: str,
    *,
    weight_field: str = "weight",
) -> PathResult | None:
    """Return a Dijkstra path or None when nodes are disconnected.

    Each edge must provide edge_id, from_node, to_node, weight_field and an
    explicit boolean `directed`. Undirected edges are traversable both ways.
    All weights must use the same unit and objective. This function does not
    infer network connectivity from geometry and does not calculate costs.
    """
    if not origin or not destination:
        raise ValueError("origin and destination must be non-empty node IDs.")
    if origin == destination:
        return PathResult(nodes=(origin,), edges=(), total_weight=0.0)

    adjacency: dict[str, list[tuple[str, str, float]]] = {}
    seen_edge_ids: set[str] = set()
    for index, edge in enumerate(edges):
        edge_id = edge.get("edge_id")
        from_node = edge.get("from_node")
        to_node = edge.get("to_node")
        raw_weight = edge.get(weight_field)
        directed = edge.get("directed")
        identifiers = (edge_id, from_node, to_node)
        if not all(isinstance(value, str) and value for value in identifiers):
            raise ValueError(
                f"edge[{index}] requires edge_id, from_node and to_node."
            )
        if edge_id in seen_edge_ids:
            raise ValueError(f"Duplicate edge_id: {edge_id}.")
        seen_edge_ids.add(edge_id)
        if isinstance(raw_weight, bool) or not isinstance(raw_weight, (int, float)):
            raise ValueError(f"edge {edge_id} requires numeric {weight_field}.")
        weight = float(raw_weight)
        if not math.isfinite(weight) or weight < 0:
            raise ValueError(f"edge {edge_id} has an invalid non-negative weight.")
        if not isinstance(directed, bool):
            raise ValueError(f"edge {edge_id} must declare directed as true or false.")
        adjacency.setdefault(from_node, []).append((to_node, edge_id, weight))
        adjacency.setdefault(to_node, [])
        if not directed:
            adjacency[to_node].append((from_node, edge_id, weight))

    distances: dict[str, float] = {origin: 0.0}
    previous: dict[str, tuple[str, str]] = {}
    queue: list[tuple[float, str]] = [(0.0, origin)]
    while queue:
        distance, node = heapq.heappop(queue)
        if distance > distances.get(node, math.inf):
            continue
        if node == destination:
            break
        for neighbor, edge_id, weight in adjacency.get(node, []):
            candidate = distance + weight
            if candidate < distances.get(neighbor, math.inf):
                distances[neighbor] = candidate
                previous[neighbor] = (node, edge_id)
                heapq.heappush(queue, (candidate, neighbor))

    if destination not in distances:
        return None

    path_nodes = [destination]
    path_edges: list[str] = []
    cursor = destination
    while cursor != origin:
        prior_node, edge_id = previous[cursor]
        path_edges.append(edge_id)
        path_nodes.append(prior_node)
        cursor = prior_node
    path_nodes.reverse()
    path_edges.reverse()
    return PathResult(
        nodes=tuple(path_nodes),
        edges=tuple(path_edges),
        total_weight=distances[destination],
    )
