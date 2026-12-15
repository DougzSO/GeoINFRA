"""Alternative route generation on a regular grid (stage 2, exploratory).

The engine works on the *implicit* grid graph of :mod:`geoinfra.exploratory`: the
cost of every 8-neighbour step is stored in four flat arrays, one per direction,
indexed by the first cell. No node or edge objects are built, so memory stays at
a few arrays of the grid size (or of a window around one source).

What it produces are **geometric alternatives**: for one source and one
destination, a reference least-cost path plus further paths that are
deliberately pushed away from the ones already found. They are not routes: no
right-of-way, permit, capacity, cost in money or feasibility is represented, and
nothing ranks them. Every record carries ``mode="pipeline"`` (the field exists so
that later stages can add other modes without changing the catalogue).

Two named generation methods, neither an enumeration of all paths:

``penalised``
    After a path is found, the steps touching a corridor of ``radius`` cells
    around it have their cost multiplied by ``penalty``; the search is repeated.
``exclusion``
    The same corridor is removed from the graph (steps become impassable) outside
    the anchor zones around source and destination.

A candidate is kept only if it is *distinct* (at most ``max_overlap`` of its
length, outside the anchors, lies within ``overlap_radius`` cells of an already
kept alternative) and not absurdly costly (``max_cost_ratio`` times the
reference, measured with the **unpenalised** weights). Near-duplicates are
rejected and counted, never presented as separate solutions.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from geoinfra.exploratory import DIRECTIONS, path_to, shortest_tree

MODE = "pipeline"
STATUS = "exploratory_geometric_alternative"
METHODS = ("penalised", "exclusion")
NEIGHBOUR_LENGTH = tuple(math.hypot(dr, dc) for dr, dc in DIRECTIONS)


# --------------------------------------------------------------------------- #
# Settings and results
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Settings:
    """Controls of the generation. Values are hypotheses, not observed data."""

    method: str = "penalised"
    k: int = 4  # alternatives requested, reference included
    radius: int = 4  # corridor half-width, in cells
    penalty: float = 3.0  # step-cost multiplier inside the corridor (penalised)
    anchor: int = 6  # cells around source and destination left untouched
    overlap_radius: int = 8  # "same corridor" distance, in cells
    max_overlap: float = 0.7  # largest accepted share of length near a kept path
    max_cost_ratio: float = 1.6  # cap on cost relative to the reference
    max_attempts: int = 12  # candidate searches per source, accepted or not
    margin: int = 30  # minimum window margin around the reference, in cells
    margin_fraction: float = 0.3  # window margin as a share of the path span

    def validate(self) -> None:
        if self.method not in METHODS:
            raise ValueError(f"unknown method {self.method!r}; use one of {METHODS}")
        if self.k < 1:
            raise ValueError("k must be at least 1")
        if self.radius < 0 or self.anchor < 0 or self.overlap_radius < 0:
            raise ValueError("radii must be >= 0")
        if self.penalty < 1.0:
            raise ValueError("penalty must be >= 1 (it is a cost multiplier)")
        if not 0.0 <= self.max_overlap <= 1.0:
            raise ValueError("max_overlap must be between 0 and 1")
        if self.max_cost_ratio < 1.0:
            raise ValueError("max_cost_ratio must be >= 1")

    def as_dict(self) -> dict:
        return {
            "method": self.method,
            "k": self.k,
            "radius": self.radius,
            "penalty": self.penalty,
            "anchor": self.anchor,
            "overlap_radius": self.overlap_radius,
            "max_overlap": self.max_overlap,
            "max_cost_ratio": self.max_cost_ratio,
            "max_attempts": self.max_attempts,
            "margin": self.margin,
            "margin_fraction": self.margin_fraction,
        }


@dataclass
class Alternative:
    """One geometric alternative of one source (index 0 is the reference path)."""

    index: int
    method: str
    cells: np.ndarray  # flat grid indices, source -> destination
    length_km: float
    cost: float  # generalised, non-monetary, km-equivalent (unpenalised weights)
    cost_ratio: float  # cost / reference cost
    attempt: int  # search that produced it (0 = reference)
    overlap_max: float = 0.0  # largest share near an earlier kept alternative
    mode: str = MODE
    status: str = STATUS


@dataclass
class SourceResult:
    source: int
    target: int
    requested: int
    alternatives: list[Alternative]
    attempts: int
    rejected: list[dict] = field(default_factory=list)
    stop_reason: str = ""
    window: tuple[int, int, int, int] = (0, 0, 0, 0)
    window_touched: bool = False

    @property
    def produced(self) -> int:
        return len(self.alternatives)


# --------------------------------------------------------------------------- #
# Identity and provenance
# --------------------------------------------------------------------------- #
def digest(value: object) -> str:
    """Short, stable hash of a JSON-serialisable value."""
    text = json.dumps(value, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def array_digest(array: np.ndarray) -> str:
    """Full hash of the bytes of an array (shape and dtype included)."""
    h = hashlib.sha256()
    h.update(f"{array.shape}{array.dtype}".encode())
    h.update(np.ascontiguousarray(array).tobytes())
    return h.hexdigest()


def graph_identity(
    *,
    scenario_id: str,
    parameters: Mapping[str, object],
    drainage_source: str,
    domain: np.ndarray,
    cost_function: str,
    data_versions: Mapping[str, str],
    mode: str = MODE,
) -> dict:
    """Separate, hash-based identities of one scenario graph.

    A graph is defined by one parameter snapshot, one drainage source, one
    eligibility mask, one cost function and one set of data versions. Changing
    any of them changes ``graph_id``.
    """
    snapshot = digest({"parameters": dict(parameters), "drainage": drainage_source})
    mask = array_digest(domain)[:16]
    data = digest(dict(data_versions))
    graph = digest(
        {
            "snapshot": snapshot,
            "mask": mask,
            "cost_function": cost_function,
            "data": data,
            "mode": mode,
        }
    )
    return {
        "scenario_id": scenario_id,
        "parameter_snapshot_id": snapshot,
        "eligibility_mask_id": mask,
        "data_version_id": data,
        "cost_function": cost_function,
        "mode": mode,
        "graph_id": graph,
    }


# --------------------------------------------------------------------------- #
# Grid helpers
# --------------------------------------------------------------------------- #
def _offsets(cols: int) -> list[int]:
    return [dr * cols + dc for dr, dc in DIRECTIONS]


def _steps(path: np.ndarray, cols: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """First cell, second cell and direction index of every step (a < b)."""
    p = np.asarray(path, np.int64)
    a = np.minimum(p[:-1], p[1:])
    b = np.maximum(p[:-1], p[1:])
    difference = b - a
    direction = np.full(a.shape, -1, np.int64)
    for index, offset in enumerate(_offsets(cols)):
        direction[difference == offset] = index
    if (direction < 0).any():
        raise ValueError("path contains cells that are not 8-neighbours")
    return a, b, direction


def path_cost(weights: Sequence[np.ndarray], shape: tuple[int, int], path) -> float:
    """Sum of the step weights along a path of flat cell indices."""
    if len(path) < 2:
        return 0.0
    a, _, direction = _steps(np.asarray(path), shape[1])
    total = 0.0
    for index, flat in enumerate(weights):
        chosen = direction == index
        if chosen.any():
            total += float(np.sum(flat[a[chosen]], dtype=np.float64))
    return total


def path_length_km(shape: tuple[int, int], path, cell_km: float) -> float:
    """Physical length on the grid basis (8-neighbour steps, no smoothing)."""
    if len(path) < 2:
        return 0.0
    _, _, direction = _steps(np.asarray(path), shape[1])
    lengths = np.array(NEIGHBOUR_LENGTH)[direction]
    return float(lengths.sum() * cell_km)


def dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    """Square (Chebyshev) dilation of a boolean array by ``radius`` cells."""
    current = mask
    for axis in (0, 1):
        grown = current.copy()
        for shift in range(1, radius + 1):
            ahead = [slice(None), slice(None)]
            behind = [slice(None), slice(None)]
            ahead[axis] = slice(shift, None)
            behind[axis] = slice(None, -shift)
            grown[tuple(ahead)] |= current[tuple(behind)]
            grown[tuple(behind)] |= current[tuple(ahead)]
        current = grown
    return current


def _touching(mask: np.ndarray, dr: int, dc: int) -> np.ndarray:
    """Boolean per first cell: does the step (dr, dc) touch a masked cell."""
    h, w = mask.shape
    a = (slice(0, h - dr), slice(max(0, -dc), w - max(0, dc)))
    b = (slice(dr, h), slice(max(0, dc), w - max(0, -dc)))
    out = np.zeros(mask.shape, bool)
    out[a] = mask[a] | mask[b]
    return out


def _window(shape: tuple[int, int], cells: np.ndarray, margin: int):
    rows, cols = np.divmod(np.asarray(cells, np.int64), shape[1])
    r0 = max(0, int(rows.min()) - margin)
    r1 = min(shape[0], int(rows.max()) + margin + 1)
    c0 = max(0, int(cols.min()) - margin)
    c1 = min(shape[1], int(cols.max()) + margin + 1)
    return r0, r1, c0, c1


def crop_weights(
    weights: Sequence[np.ndarray], shape: tuple[int, int], window
) -> list[np.ndarray]:
    """Copy of the step weights inside a window; steps leaving it become inf."""
    r0, r1, c0, c1 = window
    h, w = r1 - r0, c1 - c0
    out = []
    for (dr, dc), flat in zip(DIRECTIONS, weights, strict=True):
        sub = np.array(flat.reshape(shape)[r0:r1, c0:c1], dtype=np.float64)
        if dr:
            sub[h - dr :, :] = np.inf
        if dc > 0:
            sub[:, w - dc :] = np.inf
        elif dc < 0:
            sub[:, :-dc] = np.inf
        out.append(sub.ravel())
    return out


def _to_local(cells, shape, window) -> np.ndarray:
    r0, _, c0, c1 = window
    rows, cols = np.divmod(np.asarray(cells, np.int64), shape[1])
    return (rows - r0) * (c1 - c0) + (cols - c0)


def _to_global(cells, shape, window) -> np.ndarray:
    r0, _, c0, c1 = window
    rows, cols = np.divmod(np.asarray(cells, np.int64), c1 - c0)
    return (rows + r0) * shape[1] + (cols + c0)


def _mask_of(cells: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    flat = np.zeros(shape[0] * shape[1], bool)
    flat[np.asarray(cells, np.int64)] = True
    return flat.reshape(shape)


# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
def shortest_path(
    weights: Sequence[np.ndarray], shape: tuple[int, int], source: int, target: int
) -> np.ndarray | None:
    """Least-cost path from ``source`` to ``target`` or None when unreachable."""
    best, previous = shortest_tree(list(weights), shape, {source: 0.0}, goals=[target])
    if not math.isfinite(best[target]):
        return None
    return np.array(path_to(previous, target)[::-1], np.int64)


def edge_set(path: np.ndarray) -> set[tuple[int, int]]:
    p = np.asarray(path, np.int64)
    return {
        (int(min(a, b)), int(max(a, b))) for a, b in zip(p[:-1], p[1:], strict=True)
    }


def edge_overlap(a: np.ndarray, b: np.ndarray, shape, cell_km: float) -> float:
    """Share of the length of ``a`` that uses exactly the same steps as ``b``."""
    sa, sb = edge_set(a), edge_set(b)
    if not sa:
        return 0.0
    cols = shape[1]
    total = shared = 0.0
    for edge in sa:
        step = NEIGHBOUR_LENGTH[_offsets(cols).index(edge[1] - edge[0])]
        total += step
        if edge in sb:
            shared += step
    return shared / total


def near_overlap(
    path: np.ndarray,
    other_zone: np.ndarray,
    shape: tuple[int, int],
    ignore: np.ndarray | None = None,
) -> float:
    """Length share of ``path`` whose steps lie inside ``other_zone`` (2-D bool).

    Steps with a cell inside ``ignore`` (the anchor zones) are not counted, since
    every alternative of one source must start and end in the same place.
    """
    if len(path) < 2:
        return 0.0
    a, b, direction = _steps(path, shape[1])
    zone = other_zone.ravel()
    keep = np.ones(a.shape, bool)
    if ignore is not None:
        flat = ignore.ravel()
        keep = ~(flat[a] | flat[b])
    if not keep.any():
        return 0.0
    length = np.array(NEIGHBOUR_LENGTH)[direction]
    inside = zone[a] & zone[b]
    return float(length[keep & inside].sum() / length[keep].sum())


def zone_of(path: np.ndarray, shape: tuple[int, int], radius: int) -> np.ndarray:
    """Cells within ``radius`` cells (Chebyshev) of a path."""
    return dilate(_mask_of(path, shape), radius)


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #
def _apply_corridor(
    work: list[np.ndarray], shape: tuple[int, int], corridor: np.ndarray, settings
) -> None:
    for (dr, dc), flat in zip(DIRECTIONS, work, strict=True):
        touched = _touching(corridor, dr, dc).ravel()
        if settings.method == "exclusion":
            flat[touched] = np.inf
        else:
            flat[touched] *= settings.penalty


def _generate_in_window(
    base: list[np.ndarray],
    shape: tuple[int, int],
    source: int,
    target: int,
    reference: np.ndarray,
    settings: Settings,
    cell_km: float,
):
    """Alternatives of one source inside one window (all indices are local)."""
    work = [w.copy() for w in base]
    anchors = dilate(_mask_of([source, target], shape), settings.anchor)
    reference_cost = path_cost(base, shape, reference)
    kept = [reference]
    zones = [zone_of(reference, shape, settings.overlap_radius)]
    alternatives = [
        {"cells": reference, "cost": reference_cost, "attempt": 0, "overlap": 0.0}
    ]
    rejected: list[dict] = []
    corridor = zone_of(reference, shape, settings.radius) & ~anchors
    _apply_corridor(work, shape, corridor, settings)
    attempts = 0
    stop = "requested_reached"
    while len(kept) < settings.k:
        if attempts >= settings.max_attempts:
            stop = "attempts_exhausted"
            break
        attempts += 1
        candidate = shortest_path(work, shape, source, target)
        if candidate is None:
            stop = "disconnected"
            break
        cost = path_cost(base, shape, candidate)
        ratio = cost / reference_cost if reference_cost > 0 else 1.0
        zone = zone_of(candidate, shape, settings.radius) & ~anchors
        if ratio > settings.max_cost_ratio:
            rejected.append({"attempt": attempts, "reason": "cost_cap", "ratio": ratio})
            stop = "cost_cap"
            break
        overlap = max(near_overlap(candidate, z, shape, anchors) for z in zones)
        if overlap > settings.max_overlap:
            rejected.append(
                {"attempt": attempts, "reason": "overlap", "overlap": overlap}
            )
        else:
            kept.append(candidate)
            zones.append(zone_of(candidate, shape, settings.overlap_radius))
            alternatives.append(
                {
                    "cells": candidate,
                    "cost": cost,
                    "attempt": attempts,
                    "overlap": overlap,
                }
            )
        grown = zone & ~corridor
        corridor |= zone
        _apply_corridor(work, shape, grown, settings)
    return alternatives, rejected, attempts, stop, reference_cost


def generate_alternatives(
    weights: Sequence[np.ndarray],
    shape: tuple[int, int],
    source: int,
    target: int,
    settings: Settings,
    cell_km: float,
    reference: np.ndarray | None = None,
) -> SourceResult:
    """Reference path and distinct alternatives of one source.

    ``weights`` (full grid, never modified) are the four per-direction step
    arrays of :func:`geoinfra.exploratory.step_weights`. ``reference`` may carry
    the least-cost path already found by a shared search from the destination;
    otherwise it is computed here on the full grid.
    """
    settings.validate()
    if reference is None:
        reference = shortest_path(weights, shape, source, target)
    if reference is None:
        return SourceResult(
            source, target, settings.k, [], 0, [], "reference_unreachable"
        )
    reference = np.asarray(reference, np.int64)
    if reference[0] != source or reference[-1] != target:
        raise ValueError("reference path must run from source to target")
    rows, cols = np.divmod(reference, shape[1])
    span = int(max(np.ptp(rows), np.ptp(cols)))
    margin = max(settings.margin, int(settings.margin_fraction * span))
    touched = False
    for _ in range(3):  # widen the window while a path reaches its border
        window = _window(shape, reference, margin)
        sub = (window[1] - window[0], window[3] - window[2])
        base = crop_weights(weights, shape, window)
        local_ref = _to_local(reference, shape, window)
        alts, rejected, attempts, stop, ref_cost = _generate_in_window(
            base,
            sub,
            int(local_ref[0]),
            int(local_ref[-1]),
            local_ref,
            settings,
            cell_km,
        )
        border = np.zeros(sub, bool)
        border[[0, -1], :] = True
        border[:, [0, -1]] = True
        # the window edge that is also the grid edge is not a restriction
        r0, r1, c0, c1 = window
        if r0 == 0:
            border[0, :] = False
        if r1 == shape[0]:
            border[-1, :] = False
        if c0 == 0:
            border[:, 0] = False
        if c1 == shape[1]:
            border[:, -1] = False
        touched = any(border.ravel()[a["cells"]].any() for a in alts)
        if not touched:
            break
        margin *= 2
    result = []
    for index, item in enumerate(alts):
        cells = _to_global(item["cells"], shape, window)
        result.append(
            Alternative(
                index=index,
                method="reference" if index == 0 else settings.method,
                cells=cells,
                length_km=path_length_km(shape, cells, cell_km),
                cost=item["cost"],
                cost_ratio=item["cost"] / ref_cost if ref_cost > 0 else 1.0,
                attempt=item["attempt"],
                overlap_max=item["overlap"],
            )
        )
    return SourceResult(
        source=source,
        target=target,
        requested=settings.k,
        alternatives=result,
        attempts=attempts,
        rejected=rejected,
        stop_reason=stop,
        window=window,
        window_touched=touched,
    )


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
def route_metrics(
    path: np.ndarray,
    shape: tuple[int, int],
    cell_km: float,
    layers: Mapping[str, np.ndarray] | None = None,
    events: Mapping[str, Sequence[np.ndarray]] | None = None,
    aggregate: Mapping[str, np.ndarray] | None = None,
) -> dict:
    """Known territorial exposure and crossings of one path (no positions).

    ``layers``: per-cell cover share 0..1 (flat or 2-D); exposed length is the
    step length times the mean of both cells, as in SP-1b. ``events``: per
    direction flat boolean arrays marking steps that cross a line; counted per
    crossing step. ``aggregate``: per-cell flags whose positions must not be
    written; only the number of path cells with a record is returned.
    """
    out: dict = {}
    if len(path) < 2:
        return out
    a, b, direction = _steps(path, shape[1])
    length = np.array(NEIGHBOUR_LENGTH)[direction] * cell_km
    for name, layer in (layers or {}).items():
        values = np.asarray(layer).ravel()
        out[f"exposed_km_{name}"] = float((length * (values[a] + values[b]) / 2).sum())
    for name, masks in (events or {}).items():
        count = 0
        for index, mask in enumerate(masks):
            count += int(np.asarray(mask).ravel()[a[direction == index]].sum())
        out[f"crossings_{name}"] = count
    for name, flags in (aggregate or {}).items():
        out[f"cells_with_{name}"] = int(
            np.asarray(flags).ravel()[np.unique(path)].sum()
        )
    return out


def pairwise_overlap(
    paths: Mapping[int, np.ndarray],
    shape: tuple[int, int],
    radius: int,
    cell_km: float,
    anchor: int = 0,
) -> list[dict]:
    """Overlap of every ordered pair of alternatives of one source.

    ``edge_share``: length share of ``a`` on exactly the steps of ``b``.
    ``near_share``: length share of ``a`` within ``radius`` cells of ``b``, with
    the ``anchor`` zones around the common source and destination left out.
    """
    rows = []
    zones = {i: zone_of(p, shape, radius) for i, p in paths.items()}
    first = next(iter(paths.values()))
    ignore = dilate(_mask_of([first[0], first[-1]], shape), anchor) if anchor else None
    for i, pa in paths.items():
        for j, pb in paths.items():
            if i == j:
                continue
            rows.append(
                {
                    "alt_a": i,
                    "alt_b": j,
                    "edge_share": round(edge_overlap(pa, pb, shape, cell_km), 4),
                    "near_share": round(near_overlap(pa, zones[j], shape, ignore), 4),
                }
            )
    return rows


def network_overlap(
    path: np.ndarray,
    network_pairs: np.ndarray,
    shape: tuple[int, int],
    radii=(0, 2, 10),
) -> dict:
    """Length share of a path on a reference network (pairs of flat cells).

    Radius 0 counts steps whose two cells are network cells; larger radii use a
    Chebyshev zone around the network. The network is only read.
    """
    base = np.zeros(shape[0] * shape[1], bool)
    base[np.unique(network_pairs)] = True
    base = base.reshape(shape)
    out = {}
    for radius in radii:
        zone = dilate(base, radius) if radius else base
        out[f"share_within_{radius}_cells"] = round(near_overlap(path, zone, shape), 4)
    return out
