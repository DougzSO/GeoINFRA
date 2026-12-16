# ADR-0026: compact corridor graph for the Modelar portal

Status: accepted (2026-12-15). Scope: `scripts/build_corridor_graph.py`, `src/geoinfra/corridor_graph.py`.

## Decision

1. **One script, no pilot constants.** The graph is built from `data/pilots/<id>/pilot.yaml`. Routes are read by `routes.kind`: `cells` (grid cell indices plus the run catalogue) or `geometry` (GeoJSON lines). Pilot-specific cost and exposure code lives only in an adapter declared in the contract (`grid.surface.adapter`); the engine in `src/geoinfra` is pilot-agnostic (enforced by `test_no_hardcoded_pilot_in_new_engine_code`).
2. **Nodes** are route endpoints (sources, destinations), junctions (a vertex whose incident steps are not a simple chain, i.e. where computed routes diverge or merge) and the points where a computed route enters or leaves a reference infrastructure. **Connectivity comes only from vertices shared by routes already computed, never from proximity.**
3. **Two lengths, never mixed.** `km` is physical length (grid step 0.5 km or 0.7071 km on the 500 m grid; projected length for geometry). `km_eq` is the km-equivalent of the SP-1b cost function, stored apart and `null` when the source has no cost function (ES). Edge `km_eq` is the sum of the true per-step weights of the run (the weights are rebuilt from the recorded parameter snapshot), so the shortest path in the graph reproduces the reference cost of the run.
4. **Exposures use portal layers only.** The adapter recomputes exposure from layers marked `liberada`; the indigenous exposure uses IBGE alone (substitute of the DataGEO layer). Native forest (forest inventory), landslide risk, caves and geological sites are not in the graph: no substitute, or sensitive. The CPLA drainage preset (`P-cpla`) is not built (`portal_graph: false`).
5. **Road matrix.** Dijkstra over 8-neighbour contact of the cells that hold a mapped road (IBGE road raster). This rasterises mapped lines; it is not a verified road network. The destination's road component is used; each source reaches its nearest cell of that component through an off-road access leg, reported separately. Without a road raster in the contract, the truck mode is disabled and nothing is estimated. The matrix does not change `modes.road.enabled` of the contract.
6. **Geometry.** Edge geometry is simplified with Douglas-Peucker, tolerance 100 m in the grid CRS, declared in the GeoJSON and in the manifest. Output CRS is EPSG:4674.

7. **Reference network (ADR-0034).** When the contract declares `reference_infrastructure`, the
   graph also carries the trunk along the right of way (edges with `reference`, nodes every
   `node_spacing_km`), the final link to the destination and one ramal per source, in the JSON
   block `reference_network` (`trunks`, `links`, `branches`, `unreached_sources`). These paths are
   edges of the graph but not routes: `routes` and the per-edge users are unchanged. Node kinds:
   `trunk_mark` (and `reference_entry`) in addition to source, destination and junction. ES has
   no such block.

## Limits

- Screening aid. Not a route, feasibility, CAPEX or OPEX result; no ranking.
- ES: the corridors come as lon/lat lines without a grid manifest; the line CRS is taken as EPSG:4674 (declared in the contract; a difference to WGS 84 is below the 1 % check). Its edges carry no exposure and no km-equivalent.
- Hubs: the SP contract has none, so the road matrix is source x destination.

## Checks (recorded in each `manifest_<preset>.json`)

Shortest path in the graph against the cost recorded by the run, tolerance 1 %; no isolated node; every source reaches a destination; SHA-256 of inputs, code and outputs.
