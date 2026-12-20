# Free origin-destination (OD livre): feasibility for any two points in Brazil

Status: assessment of 2026-12-16, plus the author's decisions of 2026-12-20 (section 10).
Phase 1 (national data products) follows [ADR-0039](../decisions/ADR-0039-od-livre-fase-1.md).
One prototype (pipeline only, timing only) was run in the assessment; section 8 keeps the
original questions and section 10 records how each was answered.

## 1. Question

Can the portal let a user mark two points anywhere in Brazil and return multimodal
alternatives (pipeline, truck, rail, ship and combinations), priced by the same cost
engine as the SP and ES pilots ([ADR-0027](../decisions/ADR-0027-motor-de-custos-por-modal.md),
[ADR-0029](../decisions/ADR-0029-motor-no-navegador-pyodide.md))?

Short answer: **the shortest-path part is feasible in the browser; the data part is the
real cost.** Measured, a 250 000-cell window solves in about 70 ms in plain JavaScript
(section 6). What is not yet known is the compressed size of the national layers, the
topological quality of the road, rail and waterway sources, and the licence of several
of them. Every result stays a screening estimate: public map attributes do not establish
connectivity, CO₂-readiness or engineering feasibility (project rules).

## 2. Design

| Component | Proposal |
|---|---|
| Pipeline cost surface | National raster, 1 km, one multiplier per cell (`inf` = excluded), built offline from terrain slope, protected areas, indigenous land, hydrography and other restriction layers already used in the pilots (same classes as `grid.py`). Stored as tiles. |
| Tiling | Fixed tiles (for example 256 x 256 cells = 256 km). The browser fetches only tiles that touch the OD window. Static files on GitHub Pages, no backend. |
| Least cost | In the browser, in a window = bounding box of O and D plus a margin (margin is an author decision). 8 neighbours, step cost = length x mean of the two multipliers, no diagonal squeeze between two excluded cells: the rule of `least_cost.py`. |
| Road | Compact national graph (junctions and ends only, edge = length + class), with a snap of O and D to the nearest edge or node within an editable distance. Shortest path in the browser. |
| Rail and ship | Only through terminals or ports: O reaches a terminal by road (or pipeline) within an editable distance, the trunk leg uses a precomputed terminal-to-terminal matrix, D is reached the same way. No free rail or waterway path. |
| Combinations | Enumerate a fixed list of modal sequences (section 5). Trunk legs are lookups; only the access legs need a shortest path. |
| Costs | Each leg yields length per class and is priced by the existing `geoinfra.costs` through the Pyodide worker. No new price logic. |

The grid at 1 km is coarser than the 500 m of the pilots (`cell_m: 500` in the SP
`pilot.yaml`). Corridor results at 1 km are less detailed, so national results must be
labelled as such and must not be compared with the pilots cell by cell.

## 3. Sizes, effort and licences per layer

Sizes are **arithmetic from areas**, not measurements, unless marked *measured*. Brazil is
about 8.5 million km², so about 8.5 million land cells at 1 km, inside a bounding box of
very roughly 4 300 x 4 400 cells (about 19 million cells). One byte per cell (class code or
quantised multiplier) is about 8.5 to 19 MB uncompressed; tiled and compressed it is
expected to be smaller, but **the compressed size was not measured** and depends on the
real layers (open point, section 8).

| Layer | Use | Source | Raw volume (order of magnitude) | National 1 km product | Offline effort (estimate, not measured) | Licence status in this repository |
|---|---|---|---|---|---|---|
| Terrain | slope | SRTM (3 arc-second, about 90 m, would be about 2 GB as int16 for Brazil; 1 arc-second is about 9 times more) | GB | 1 byte per cell, aggregated slope (mean and a high percentile) | hours, one-off; tile download is the long step | public domain; attribution "SRTM data courtesy of the U.S. Geological Survey" ([METHODOLOGY](../METHODOLOGY.md), licence table) |
| Boundaries and indigenous land | exclusion and restriction | IBGE (and FUNAI, not yet recorded here) | hundreds of MB | rasterised class | hours | IBGE: open-data regime, per-product terms not read; FUNAI: not recorded |
| Protected areas | exclusion and restriction | CNUC (MMA) | tens of MB | rasterised class | minutes | CC-BY, attribution required |
| Hydrography | crossings, exclusion | ANA BHO 50K (used in the pilots) | GB at national scale | rasterised class | hours | open-data regime; terms not read |
| Road graph | truck and access legs | DNIT SNV WFS `vgeo:vw_snv_rod`, 343 892 records, includes state roads ([multimodal audit](../data/multimodal-source-audit.md)); or IBGE | hundreds of MB | compact graph; node and edge counts **unknown** until built | days to build and validate; topology is not confirmed by the sources | DNIT: licence not declared by the service. IBGE: see above |
| Rail | trunk leg | ANTT network 2026 (shapefile download returned 403 or a partial ZIP in earlier tests); ANTT concessions on ArcGIS (1 545 + 502 polylines); IBGE | tens of MB | terminal-to-terminal matrix | days; yard and terminal identity is the open point | page shows CC BY-ND 3.0; file-level licence **not confirmed**; ND is a risk for derived redistribution |
| Waterway and port | trunk leg | ANTAQ installations (696 points) and economically navigable waterways 2022 (933 polylines) | tens of MB | matrix by waterway and port | days; units of speed, length and depth are undefined in the source | CC BY-ND 3.0 on the page; file-level licence **not confirmed** |
| Terminals | access to rail and ship | ANTT and ANTAQ | small | list with snapped road node | days | as above |

Two facts the sources do not give: the true connectivity between a rail yard, a port and
the road network, and whether a terminal can handle CO₂ (project rule: never inferred from
proximity or map attributes). The editable distance in section 2 is therefore a
**screening filter, not a connection**; the output must say so.

## 4. Where the time goes

The cost surface is not the bottleneck; **the first visit is.** Pyodide plus numpy and
scipy already cost about 23 MB on first load ([ADR-0029](../decisions/ADR-0029-motor-no-navegador-pyodide.md)).
National tiles add to that only for the area the user touches. Least-cost search runs in
JavaScript in the main thread or a worker without Pyodide; Pyodide is needed only to price
the resulting legs.

## 5. Modal combinations

All sequences below are screening alternatives, each tagged with the sources that support
every leg; a leg without a source is not offered.

1. pipeline (free surface path O to D);
2. truck (road graph O to D);
3. truck, rail, truck (terminals within the editable distance of O and D);
4. truck, ship, truck (ports within the editable distance);
5. truck, rail, ship, truck (only through a terminal pair listed as served by both);
6. pipeline, then any trunk mode, then truck, if the author wants pipeline access legs (decision 7).

Cost per sequence: sum of leg costs from the common engine plus a transfer item per modal
change. **There is no source in this repository for transfer costs or times**; they stay
`draft` and are not invented here.

## 6. Prototype: pipeline only, timing

Files: [`make_surface.py`](../../scripts/prototypes/od_livre/make_surface.py) and
[`bench.mjs`](../../scripts/prototypes/od_livre/bench.mjs). Run with
`python make_surface.py <out.f32> <rows> <cols>` and then
`node bench.mjs <out.f32> <rows> <cols>`. Nothing is written to the repository.

**What it is and is not.** A deterministic **synthetic** surface (multipliers 1 to 5,
about 5 % excluded cells in 25-cell blobs, free 2-cell frame). It measures only the time of
the shortest-path code; it contains no geography and its costs mean nothing. Pairs:
*diagonal* (opposite corners, worst case), *horizontal* (mid-row, edge to edge), *short*
(about 1/16 of the side apart). Three implementations on the same surface and the same
rules:

- **JS**: Dijkstra with a binary heap on typed arrays, early exit at the destination;
- **heapq**: the repository's own `least_cost_paths` run in Pyodide;
- **csgraph**: `scipy.sparse.csgraph.dijkstra` in Pyodide, with the sparse graph built
  first. It computes the whole tree from the source (no early exit), so its time is nearly
  independent of the distance between the two points.

**Measured on 2026-12-16** (Windows 10, Node v24.15.0, Pyodide from
`tests/parity/node_modules`, one machine; milliseconds, median of 5 runs for JS and 3 for
Pyodide):

| Window | Cells | Pair | JS | heapq (Pyodide) | csgraph (Pyodide) |
|---|---|---|---|---|---|
| 100 x 100 | 10 000 | diagonal | 9.2 | 107 | 5.5 |
| 250 x 250 | 62 500 | diagonal | 18.9 | 647 | 17.9 |
| **500 x 500** | **250 000** | diagonal | **72** | **3 560** | **279** |
| 500 x 500 | 250 000 | horizontal | 67 | 3 279 | 108 |
| 500 x 500 | 250 000 | short | 1.9 | 84 | 83 |
| 1000 x 1000 | 1 000 000 | diagonal | 283 | 11 609 | 713 |
| 1000 x 1000 | 1 000 000 | horizontal | 336 | 11 406 | 329 |
| 1000 x 1000 | 1 000 000 | short | 22.5 | 501 | 351 |

Additional fixed costs under Pyodide: building the csgraph graph is 202 ms at 250 000
cells (1 875 194 edges) and 574 ms at 1 million cells; loading Pyodide, numpy and scipy in
Node took 6.5 to 11 s (it varied between runs and is not the browser experience).

**Correctness check.** For every window and pair the three implementations returned the
same total cost to three decimals (for example 996.220 for the 500 x 500 diagonal). This
validates agreement between implementations on the synthetic surface, not the surface.

**Reading.**

- For 250 000 cells, JS is about **50 times faster than the existing Python `heapq`
  function** in Pyodide on the long pairs (72 ms against 3 560 ms) and about 4 times
  faster than csgraph on the diagonal. Reusing `least_cost_paths` unchanged in the browser
  is not viable beyond a few tens of thousands of cells.
- csgraph is competitive only when the pair is far apart or several destinations share one
  source, because it pays for a graph build and a full tree.
- Time grows roughly linearly with cells (72 ms to 283 ms for 4 times the cells). A full
  national window of 8.5 million cells would be a few seconds in JS by extrapolation, but
  memory was not measured and it is never needed: the window is bounded by the OD pair.
- Not measured: a real browser, a phone, a second user action in the same session, and
  real surfaces (a real surface with large excluded areas changes the search effort).

## 7. What this does and does not support

Supported by evidence: a window of 250 000 cells solves in tens of milliseconds in JS and
about 0.1 to 3.6 s in Pyodide, depending on the implementation.

Not supported: any claim about real routes, real costs, the size of the national tiles,
the road graph size, rail and waterway connectivity, or licence clearance for
redistribution. The doc uses "screening alternative" throughout for that reason.

## 8. Decisions for the author

1. **Resolution:** 1 km (this document) or keep 500 m for windows near the pilots (more
   tiles, about 4 times the cells)?
2. **Window margin** around the OD bounding box, and the maximum window (cells) before the
   page asks the user to reduce the distance.
3. **Editable distance** to a terminal or port: default value, range, and whether it
   differs by modal. This repository has no source for a default.
4. **Road source:** DNIT SNV (343 892 records, includes state roads, no licence declared)
   or IBGE? Who requests the licence statement in writing?
5. **Rail and ship licences:** ANTT and ANTAQ pages show CC BY-ND 3.0 and the file-level
   licence is unconfirmed. ND may forbid redistributing a derived matrix. Accept the risk
   under the ADR-0022 portal policy (a research-portal decision, not a licence), or ask the
   agencies?
6. **Terminal list:** which ANTT yards and ANTAQ installations are eligible, and what is
   the evidence that each handles the product? Without it terminals stay "candidate".
7. **Pipeline access legs** (sequence 6 in section 5): offered or not?
8. **Transfer costs and times between modes:** no source exists in the project. Provide a
   referenced source or leave the combinations unpriced.
9. **JS versus Pyodide for the search:** recommendation is JS (section 6), keeping Pyodide
   for pricing. This adds a second implementation of the search rule; a parity test against
   `least_cost.py` (like `test_engine_parity.py`) would be needed.
10. **National data build:** authorise the offline download and build of the national layers
    (hours of download, GB of raw data outside the repository, in a `*_data` folder) so
    that tile sizes can be measured? This was **not** done here.
11. **Tile hosting:** national tiles may exceed what GitHub Pages should carry (project
    rule: no large datasets in Git or Pages). Set a size budget, or choose another
    static host.
12. **Wording on the page:** how to label national results so they are not mistaken for the
    validated pilot results (the pilots use a 500 m grid and curated networks).

## 9. Not done

No national download; no commit of any data; no change to the engine, the portal or the
tests; no ADR (no decision was taken). The synthetic surface files used for the timing
were kept outside the repository.

## 10. Decisions of 2026-12-20 (author)

Registered before any national data was acquired. Labels follow the project rule: a value
without a source in this repository is a HYPOTHESIS and stays editable.

| Topic (section 8) | Decision | Evidence class |
|---|---|---|
| 1. Resolution | National surface at **1 km**. The pilots keep **500 m** (`cell_m: 500`, SP). | decision |
| 3. Distance to a terminal or port | Default **100 km**, editable. | **HYPOTHESIS** (no source) |
| 8. Transfer cost between modes | Default **2 USD/t per transfer**, editable. Loading only. Source: Stolaroff et al. (2021). | **LITERATURE**, scope: loading only |
| Cost surface factors and weights | Same function as the SP, preset **W1** (`w_apa = w_urban = w_water = w_slope = 1`, linear slope), applied to national layers. | **HYPOTHESIS** (W1 was set for SP; not calibrated for Brazil) |
| Layers | SRTM (slope), IBGE BC250 (roads, rail, hydrography, urban area), CNUC (protected areas), ANTAQ (port installations and VEN waterways), rail terminals (IPR and ANTT, where they exist). | decision |
| Licences | ANTT and ANTAQ layers: "CC BY-ND 3.0 on the page; derivatives published by decision of the responsible author (ADR-0022); suspend on objection". | decision (not a licence) |

Open items of section 8 not answered by this decision (window margin, maximum window,
terminal eligibility, pipeline access legs, tile hosting budget, page wording) stay open.
