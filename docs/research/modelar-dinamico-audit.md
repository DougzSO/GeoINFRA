# Dynamic Modelar: audit of what exists (roadmap v3, track M)

Date: 2026-12-15. Read-only audit; no code, data or other document was changed.
Inputs read: roadmap v3 (sections 2.2, 2.3, 6), `docs/METHODOLOGY.md` (E.1), manifests,
registers and headers of the outputs below. Values are copied from those files;
nothing was estimated or filled in. "absent" means the file does not record it.

## 1. Repository state

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `8b8a659e2ab0e0945789d18bf44d02e2009adb9a` |
| `git fetch` | ran; `main...origin/main` shows no ahead/behind |
| Modified, not committed | `.gitignore` (+15 lines), `STATUS.md`, `docs/METHODOLOGY.md`, `docs/architecture/alternative-routes-stage.md`, `docs/research/pilot-sp-sp2.md` |
| Untracked, stage 2 and 2.1 code | `src/geoinfra/alternatives.py`, `src/geoinfra/alt_validation.py`, `scripts/run_sp2_alternatives.py`, `scripts/run_sp2_alternatives_validation.py`, `scripts/build_sp2_alternatives_{controls,gallery,multiscenario,report}.py`, `tests/test_alternatives.py`, `tests/test_alt_validation.py`, `tests/test_alt_multiscenario.py` |
| Untracked, outputs | `data/supply/sp2/alternatives/` (11 run folders; ignored by `.gitignore:109`, so local only) |
| This audit | `docs/research/modelar-dinamico-audit.md` (new) |

Note: the registry line of 2026-12-15 records stage 2 and 2.1 as "without commit".
Folders `alt-sp2-v3-*` (W1, W2, W3, ANA, CPLA, sens-W2-r2) exist on disk and are
not in that registry line; they are listed below for completeness.

## 2. Outputs that feed the corridor graph

Grid common to all: SIRGAS 2000 Lambert conformal, `+proj=lcc +lat_1=-20.8 +lat_2=-24.2 +lat_0=-22.5 +lon_0=-48.6 +ellps=GRS80`, cell 500 m, 1839 x 1224, 992,426 domain cells (`sp1a/grid_manifest.json`). Source CRS of the vector layers: EPSG:4674; SRTM EPSG:4326.

### 2.1 SP-1b trees (29 arrays)

The 29 arrays are the three network files below (8 + 11 + 10). Each array is an `int64` list of edges, shape `(n, 2)` (grid cell index pairs; encoding per `network_design.py`, not re-derived here).

| Path (`data/processed/pilot_sp/sp1b/`) | Bytes | Format | Arrays | Input layers (via grid events) |
|---|---|---|---|---|
| `networks_W1.npz` | 460,269 | npz | `A/B/C/D_{ibge,ana}_W1` (8) | `events.npz` (ibge, ana, road, rail) |
| `networks_three.npz` | 399,784 | npz | `union/shared/balanced_0.1` x ibge, ana, cpla + `union_cpla_W1`, `shared_cpla_W1` (11) | `events.npz`, `events_cpla.npz` |
| `shared_networks.npz` | 370,509 | npz | `union/shared` x ibge, ana x P, W1 + `excluded_ibge`, `excluded_ana` (10) | `events.npz` |
| `events.npz` | 4,920,767 | npz | `ibge` 738,783; `ana` 260,651; `road` 386,775; `rail` (4 arrays) | IBGE BC250 drainage (`ibge_river`), ANA BHO 50K (`ana_bho_50k`), IBGE roads, IBGE rail |
| `events_cpla.npz` | 4,702,025 | npz | `cpla` 1,371,677 | DataGEO-SP drainage CPLA 2013 |
| `shared_frequency.npz` | 160,983 | npz | `frequency` float32 (2,250,936) | not an input to the graph; diagnostic |

Cost surface of these trees (`run_sp1b_network.py`, `run_sp1b_experiments.py`): area factors `apa`, `urban`, `water`, `slope` and line-crossing factors `river`, `road`, `rail`. Parameter set `P` = `BASE` with `w_apa = 0` (ADR-0016). So the tree cost depends on SRTM, IBGE and the conservation-unit file; the drainage that creates the events is IBGE, ANA BHO or CPLA.

Grid products behind the surface and the diagnostics (`data/processed/pilot_sp/grid500/`):

| File | Bytes | Arrays | Source layers |
|---|---|---|---|
| `terrain.npz` | 6,817,737 | slope, elevation, DEM count | SRTM (terrain tiles) |
| `land.npz` | 210,082 | water body, urban dense/sparse/vacant | IBGE water, IBGE urban |
| `transport.npz` | 140,096 | road, rail | IBGE |
| `hydrography.npz` | 280,362 | IBGE drainage, ANA Strahler max | IBGE, ANA BHO 50K |
| `territorial.npz` | 168,574 | `ti_ibge`, `ti_datageo`, quilombola, `uc_*` (5 classes) | IBGE, DataGEO-SP (TI), CNUC file |
| `vegetation.npz` | 831,119 | 11 vegetation classes | DataGEO-SP forest inventory 2020 |
| `risk.npz` | 54,819 | landslide risk (4 classes) | DataGEO-SP |
| `sensitive.npz` | 27,860 | cave count, geo/palaeo site count | DataGEO-SP (caves via ICMBio/CECAV; sites) |
| `reference.npz` | 28,921 | `ref_osbra`, `ref_gasbol` | reference ducts |
| `domain.npz` | 13,402 | domain mask | state outline |

### 2.2 `alt-sp2-v1-*` and `alt-sp2-v2-*` (and `v3-*`)

Folder `data/supply/sp2/alternatives/`. All are local, ignored by Git. CRS: the grid above; routes are stored as cell indices (`route_cells.npz`), not coordinates. Lengths are in km-equivalent / km on the grid (500 m / 707.1 m steps).

| Run | Files | MB | Format | Content | Origin (manifest) |
|---|---|---|---|---|---|
| `alt-sp2-v1-5src` | 19 | 0.85 | CSV, NPZ (114 routes, `int64`), JSON, SVG | 6 scenarios x 5 sources | `grid_manifest.json`, `events.npz`, `events_cpla.npz`, `nodes.csv`, `exploratory.py` (sha256 recorded) |
| `alt-sp2-v1-base-131src` | 7 | 1.98 | CSV, NPZ (905 routes), JSON | base scenario `S0_P_ibge`, 131 sources, `penalised` k=4 | same; `sp2_snapshot_id ps-32d224143f94`, `graph_id 1d965d689e833651`; `sp1b_trees_unchanged: true` |
| `alt-sp2-v2-validation` | 59 | 5.59 | CSV, NPZ (912 routes, `int32`), JSON, SVG | 24 stratified origins, 8 configurations | stage 2.1 (`validation_manifest.json`, seed 20260101) |
| `alt-sp2-v2-report` | 8 | 0.04 | CSV, JSON | report for the 131 sources, coverage matrix, expansion estimate | stage 2.1 |
| `alt-sp2-v2-maps-final` | 48 | 3.70 | SVG | maps (methods, scenarios) | stage 2.1 |
| `alt-sp2-v3-{W1,W2,W3,ANA,CPLA}-131src`, `v3-sens-W2-r2` | 7 each | 1.03 to 1.10 (0.20 for sens) | CSV, NPZ, JSON | other spatial scenarios on the 131 sources | not in the registry; manifests not read here |

Catalogue columns (v1): route id, scenario, graph and snapshot ids, drainage source, source node and annual central kt, method, status, length km, cost km-eq, cost ratio, overlap, exposed km per class (strict protection, indigenous, quilombola, native forest, APA, urban), crossing counts, cave and geo/palaeo cell counts, overlap with the shared network. Classification in the manifest: viability ranking, preferred route and operational feasibility are **not allowed**.

### 2.3 SP-2.3 nodes and network

Folder `data/supply/sp2/network/` (stage SP-2.3, reference `shared_ibge_P`, exported: `shared_ibge_P`, `shared_ana_P`, `shared_cpla_P`, `union_ibge_P`).

| File | Bytes | Format |
|---|---|---|
| `nodes.csv` | 33,976 | CSV (131 supply nodes, 19 without supply; 150 cells, 152 units, 20 unplaced) |
| `edges.csv` | 3,211,392 | CSV |
| `segments.csv` / `segment_participation.csv` / `segment_requirements.csv` | 57,822 / 1,096,343 / 199,493 | CSV |
| `node_members.csv`, `facility_paths.csv`, `unplaced_facilities.csv`, `network_*.csv`, `parameter_snapshots.json`, `network_manifest.json` | 2.8 to 37.9 kB each (`network_registry.csv` 17.8 kB) | CSV, JSON |

CRS: the grid above (lengths are grid steps, 0.5 / 0.7071 km, "not weighted km-equivalents"). Inputs (sha256 in the manifest): `shared_networks.npz`, `networks_three.npz`, `networks_W1.npz`, `plants.csv`, `replan.json`, `grid_manifest.json`, `domain.npz`, `balance_by_plant.csv`, `balance_annual.csv`, SP-1b network tables. Checks: 67 pass, 0 fail, 4 info. The manifest states that tables derived from CPLA layers stay local until CPLA answers.

Related, already present: `data/supply/sp2/flows/sp2-4-7a878aa371b2/` (flows and capacity tables, `edge_flows.csv` 5.4 MB) and `data/supply/sp2/acquisition/` (31-parameter register).

## 3. TTEA parameters (`src/geoinfra/ttea.py`, `data/ttea/`)

Module header: transport only; capture, storage and injection excluded; hypothetical volumes and distances; "screening estimates, not project costs". Registers are in `data/assumptions/` (inputs) and `data/ttea/` (outputs: `lcot_curves.csv` 240 rows, `break_even.csv` 3 rows, `manifest.json` status `SCREENING`). Column "Checked" is the register `status` (`checked`, `approved`, `to_research`); the code only flags `unverified_parameter` when status is not checked/approved and the source is not a declared hypothesis.

### 3.1 Pipeline, onshore (McCollum and Ogden 2006)

Formula (`pipeline_cost`): `flow = annual_t / (365 * PIPE-CF)` [t/d]; `cost_per_km = K * flow^A * L^B`; `CAPEX = FL * FT * L * cost_per_km`; annual = `CAPEX * CRF + CAPEX * OM`. Flags when flow or length are outside the source range. All lines: mode `pipeline`, source `lit-mccollum-ogden-2006`, base year 2005 (currency USD, as nominal in the source; deflator to other years: absent).

| ID | Value | Unit | Base year | Source | Checked |
|---|---|---|---|---|---|
| `PIPE-K-CENTRAL` | 9970 | USD/km at m=1 t/d, L=1 km | 2005 | lit-mccollum-ogden-2006 | checked |
| `PIPE-A-CENTRAL` | 0.35 | 1 | 2005 | same | checked |
| `PIPE-B-CENTRAL` | 0.13 | 1 | 2005 | same | checked |
| `PIPE-K-LOW` | 8500 | USD/km at m=1 t/d, L=1 km | 2005 | same | checked |
| `PIPE-A-LOW` | 0.35 | 1 | 2005 | same | checked |
| `PIPE-B-LOW` | 0.06 | 1 | 2005 | same | checked |
| `PIPE-K-HIGH` | 4100 | USD/km at m=1 t/d, L=1 km | 2005 | same | checked |
| `PIPE-A-HIGH` | 0.5 | 1 | 2005 | same | checked |
| `PIPE-B-HIGH` | 0.13 | 1 | 2005 | same | checked |
| `PIPE-OM` | 0.025 | fraction of CAPEX per year | 2005 | same | checked |
| `PIPE-CRF` | 0.15 | 1/year | 2005 | same | checked |
| `PIPE-CF` | 0.8 | 1 (capacity factor) | 2005 | same | checked |
| `PIPE-FL` | 1.0 | 1 (location factor) | 2026 | `geoinfra-hypothesis` | to_research |
| `PIPE-FT` | 1.1 (1.0 to 1.3) | 1 (terrain factor) | 2026 | `geoinfra-hypothesis` | to_research |
| `dominio.duto_vazao` | 1000 to 20000 | t/d | absent | McCollum and Ogden (2006), registry | consumed, fixed |
| `dominio.duto_comprimento` | 100 to 500 | km | absent | McCollum and Ogden (2006), registry | consumed, fixed |

Conference against the paper (2026-12-15; McCollum and Ogden 2006, UCD-ITS-RR-06-14, fetched from the URL in the register, text extracted by script, report pp. 11, 30, 31 of the PDF numbering):

| Item | Paper | Register | Result |
|---|---|---|---|
| Central CAPEX | `Ccap = 9970 * m^0.35 * L^0.13` [$/km], m in t/d, L in km, 2005 US$ | K 9970, A 0.35, B 0.13 | matches |
| Low | `(8500 * m^0.35) * L^0.06` | K 8500, A 0.35, B 0.06 | matches |
| High | `(4100 * m^0.50) * L^0.13` | K 4100, A 0.5, B 0.13 | matches |
| CRF, CF, O&M | 0.15/yr, 0.80, 2.5% of total capital per year | 0.15, 0.8, 0.025 | matches |
| `Ctotal = FL * FT * L * Ccap` | same | same | matches |
| Flow domain | 1,000 to 20,000 t/d (Table 4 parameter set; figures use L = 100 to 500 km) | 1000 to 20000 t/d; 100 to 500 km | matches; the paper does not state the length range as a validity limit |

So `PIPE-K-HIGH` 4100 is correct as published. It is lower than `PIPE-K-LOW` only because the exponent A also changes (0.5 against 0.35): the low and high lines are the minimum and maximum cost over the compared studies at each flow, not multiples of the average. The paper says they "should not be considered similar to a confidence interval". Inside the registered domain the order low < central < high holds (checked at m = 1000 t/d, L = 100 and 500 km). Below about 370 t/d the high curve falls under the central one, which is outside the domain and already flagged `flow_outside_source_range`. Low and high are an envelope of studies and must be labelled so in the Modelar.

Not confirmed by the paper text: the register note on `PIPE-K-CENTRAL` says "average of seven models"; the paper gives the equation (attributed to McCollum, its ref. [9]) and a figure of the "average" cost, but the count of seven was not found in the text.

`PIPE-FL` and `PIPE-FT` are not simply project hypotheses: the paper has a location-factor list (USA/Canada = 1.0, Europe = 1.0, UK = 1.2, Japan = 1.0, Australia = 1.0) and a terrain list (grassland 1.00, wooded 1.05, cultivated 1.10, jungle 1.10, stony desert 1.10, <20% mountainous 1.30, >50% mountainous 1.50), and uses FT = 1.20 as "an approximate average of all terrains" in its Figure 8. The register value FT = 1.1 (1.0 to 1.3) is therefore inside the published list but is a project choice; FL for Brazil has no published value (FL = 1.0 is an assumption). The upper bound 1.3 omits the paper's 1.5 for mountains above 50%. Their status `to_research` stays correct.

### 3.2 Road and rail (unit rates)

Formula (`unit_rate_cost`): road = `TRUCK-RATE * km * t`; rail = `RAIL-RATE * km * t + RAIL-HANDLING * t`. Flags: `reference_year_unknown`, `liquefaction_not_confirmed`, `linear_rate_no_scale_effect`; rail longer than 800 km flagged.

| ID | Mode | Value | Unit | Currency | Base year | Source | Checked |
|---|---|---|---|---|---|---|---|
| `TRUCK-RATE` | road | 0.111 | USD/t-km | USD | not_stated | lit-stolaroff-2021 | checked |
| `RAIL-RATE` | rail | 0.044 | USD/t-km | USD | not_stated | lit-stolaroff-2021 | checked |
| `RAIL-HANDLING` | rail | 2 | USD/t | USD | not_stated | lit-stolaroff-2021 | checked |
| `dominio.trem_distancia` | rail | 800 | km | n/a | absent | `ttea.py` (not a literature value) | fixed |

Base year of these three is confirmed absent from the source document (`not_stated`), so they cannot be put on a common monetary base without a new decision (roadmap ADR-0023).

Conference against the paper (2026-12-15; Stolaroff et al. 2021, Frontiers in Energy Research 9:639943, doi 10.3389/fenrg.2021.639943, PDF fetched and text extracted by script; Table 2 on p. 4 of the PDF):

| Item | Paper | Register | Result |
|---|---|---|---|
| Truck, cryogenic CO2 | 0.111 $/t-km (Table 2); biomass truck 0.101 | `TRUCK-RATE` 0.111 USD/t-km | matches |
| Rail, cryogenic CO2 | 0.044 $/t-km + 2 $/t (Table 2) | `RAIL-RATE` 0.044; `RAIL-HANDLING` 2 USD/t | matches |
| Rail basis | short haul (< 800 km), more than 75 cars per train, 1.6 times the national average unit cost | capacity basis "short haul below 800 km, trains above 75 cars" | matches |
| Handling meaning | 2 $/t is "staging and loading" at the origin; the paper also says unloading and reconditioning at the destination and a destination pipeline spur are needed and are not priced in it | note "staging and loading" | matches; the destination side is **not** in `RAIL-HANDLING` |
| Truck derivation | trucks carry 22 t, return empty (50% capacity factor), 6% profit; ATRI cost 1.05 $/km (2017) for biomass, 1.16 $/km for CO2 trailers | not recorded | see below |
| Dollar year of Table 2 | **not stated** | `not_stated` | matches |
| Liquefaction, terminals, capital split | liquefaction cost not given; terminals only as the 2 $/t above | "not stated" | matches |
| New rail spurs | priced apart, 0.6 to 1.2 M$/km (Compass Int., 2017) | "priced apart by the source" | matches; the value is not in the register |

Observations (nothing changed in the registers): (1) the paper's own text anchors the truck cost to a 2017 survey, which suggests a basis near 2017, but Table 2 does not declare a year, so `not_stated` stays and the 2017 anchor is only a lead for ADR-0023. (2) Recomputing the truck rate from the paper's inputs (1.16 $/km / (22 t x 0.5) x 1.06) gives 0.112 $/t-km against the printed 0.111; this is rounding of the 1.16 $/km, not an error. (3) The rate is per t-km with the 50% empty return embedded, so applying it to a distance means one-way loaded distance. (4) The paper's rail rate for CO2 is the biomass rate with a flat 2 $/t add-on, not a CO2-specific market price: "we have not found published market data on CO2 specifically". It is a US assumption and should carry that label in the Modelar. (5) The paper does not state a fixed distance limit for the rail rate; 800 km in `dominio.trem_distancia` comes from its "short haul (< 800 km)" category and is set in `ttea.py`, not published as a validity limit of the rate.

### 3.3 Published unit costs (ZEP 2011) and discounting

`published-unit-costs.csv`: 24 point values, EUR/t, base year 2009, source `lit-zep-2011` (Tables 1 and 2), geography Europe, status `checked`. Onshore pipeline 4, offshore pipeline 8, ship 8, liquefaction 4. Notes in the file: "compression excluded" for the pipelines, "liquefaction excluded" for ship cost.

| ID | Value | Unit | Base year | Source | Checked |
|---|---|---|---|---|---|
| `ZEP-RATE` | 0.08 | 1/year | 2009 | lit-zep-2011 | checked |
| `ZEP-LIFE` | 40 | year | 2009 | lit-zep-2011 | checked |

`break_even.csv` (3 rows): offshore pipeline x ship+liquefaction (ZEP, EUR 2009) at 2.5 and 20 Mtpa: 317 km and 1471 km; road x rail (Stolaroff, USD year not stated): 30 km, caveat "not for decisions".

### 3.4 What does not exist

| Item | Finding |
|---|---|
| Compression cost (pipeline) | **absent**. `data/ttea/manifest.json`: `pipeline_compression: "not implemented"`. The pipeline equation and the ZEP values state "compression excluded". |
| Conditioning (dehydration, purification) | **absent** from `ttea.py`, `data/ttea/` and the three registers. Portal text of the SP pilot (`layouts/shortcodes/modelar.html`): capture availability and conditioning losses "have no basis and were not applied". |
| Barge / waterway | **absent**: "no parameter source registered". |
| Liquefaction for road/rail | not confirmed (`liquefaction_not_confirmed` flag); only ship has a ZEP liquefaction value. |
| Cross-mode ranking | not allowed: "monetary bases differ and are not normalized". |
| Currency conversion, deflator, exchange rate | **absent** (roadmap ADR-0023 not yet written). |
| Fluid specification (CO2 purity) | `tecnico.compatibilidade_fluido` is `reserved`, no qualified source. |

None of these was filled in.

## 4. Current Modelar on the portal

| Component | Path | Size | Role |
|---|---|---|---|
| Page | `site/content/modelar/index.md` | 385 B | front matter + `{{< modelar >}}` |
| Shortcode / templates | `site/layouts/shortcodes/modelar.html` | n/a | root `#modelar`, `data-root = data/modelar/`; templates `data-pilot-intro`, `data-pilot-notes`, `data-view="corridors"` |
| Shell | `site/static/js/modelar-shell.js` | 5,462 B | fetches `pilots.json`, pilot selector, mounts one view per pilot; keeps view state of each pilot in memory only (`saved`) |
| Loader | `site/static/js/pilot-loader.js` | 1,528 B | per-pilot, on-demand fetch, cache keyed `pilot.id@data_version:path`, stale-answer guard |
| ES view | `site/static/js/modelar.js` | 19,426 B | corridors map and table (Leaflet), reads `meta.json`, `corridors.geojson`, `state.geojson` |
| SP view | `site/static/js/modelar-inventory.js` | 14,321 B | inventory driven by `meta.json`; exports `selectRows`, `highlight`, `nearestDuct`; "computes no route, cost or feasibility" |
| Registry | `site/static/data/modelar/pilots.json` | 12,728 B | 2 pilots: `sp` (default, view `inventory`, `data_version sp-1c`) and `es` (legacy link, view `corridors`, `8E`) |
| Tests | `tests/js/pilots.test.cjs`, `tests/js/shell.test.cjs`; `tests/test_pilots.py` | n/a | loader/shell and registry |

Pilot data on disk (`site/static/data/modelar/`): `pilot-es` (`app.geojson` 2.66 MB, `rivers.geojson` 275 kB, PNG overlays), `pilot-es-8d`, `pilot-es-8e`, `pilot-es-8e-app` (`app.geojson` 2.97 MB, `corridors.geojson` 427 kB), `pilot-sp-0` (conservation 508 kB, plants 134 kB, ties 13 kB). There are no SP "tables" (cost, flow) in the portal; the SP view only filters published inventory records. Results are precomputed; nothing recomputes.

IndexedDB: **not used by Modelar**. It is used by the scenario builder: `scenario-builder.js` opens `geoinfra-workspace`, version 1, object stores `scenarios` (key `scenario_id`) and `runs` (key `run_id`); `scenario-map-layer.js` opens the same database read-side. Any Modelar save/compare (task M5) must either add a store through a version bump (2) of this same database, handling the upgrade path, or use another database name. A version bump changes behaviour for the builder; this was not tested.

Pyodide / Web Worker / `fetch` of large files: none present (no match for `pyodide`, `Worker`).

How ES is loaded (do not break): `modelar-shell.js` reads `pilots.json`; for `es` the shell mounts `modelar.js`, which loads `meta.json` + `corridors.geojson` from the pilot folder and `state.geojson` from the `shared` data entry, through the cached loader; view state (map position, filters) is restored from URL parameters or from `saved`. Points of contact for M5 that can break ES: (a) `pilots.json` keys `data`, `modules`, `view`, `data_version` are read by the shell and the views (and the registry is covered by `tests/test_pilots.py`; contents not checked here); (b) the cache key includes `data_version`; (c) `baseof.html` loads the scripts with a version query (`?v=...`) that must change when files change; (d) a new view type needs its own `data-view` template and must not reuse `data-layer` ids of the corridors template.

## 5. Licences of the layers used in SP (METHODOLOGY E.1, consulted 2026-12-14)

"Substitute" lists only layers already registered in this repository; no new search was made.

| Layer used | Where used | E.1 status | Redistribution of derivatives | Registered substitute |
|---|---|---|---|---|
| SP-1a grid (`sp1a.*`) | base of all SP products | see per-layer rows | see rows | n/a |
| SRTM (terrain tiles) | slope, elevation | public domain; attribution "SRTM data courtesy of the U.S. Geological Survey" (required) | allowed with attribution | none needed |
| IBGE (TI, quilombola, rail, road, water, urban, drainage, land cover, BC250) | surface, crossings, exposure | open-data regime, Decree 8.777/2016 art. 4; **no named licence**; terms per product not read | not confirmed; cite the source | none needed (this is the substitute for DataGEO/CPLA) |
| ANA BHO 2017 50K (`ana_bho_50k`) | `ana` drainage events | open-data regime; no named licence; metadata "access to the data is free" | not confirmed | already the substitute for CPLA drainage (`shared_ana_P`, `v3-ANA-131src`) |
| CNUC (MMA), 2025-08 file | `uc_*` conservation units | CC-BY, attribution required | allowed with attribution | substitute for DataGEO conservation units (none of the 14 SP-1a layers is a DataGEO UC layer) |
| CPLA drainage 2013 (DataGEO-SP) | `events_cpla.npz`, `*_cpla` networks, v3-CPLA | **licence not located**; WFS "Fees/AccessConstraints NONE" is not a licence | **no**; tables stay local until CPLA answers | IBGE drainage or ANA BHO |
| ANA hydrography 2013 via DataGEO | SP-1b acquisition (diagnostic comparison) | **licence not located** | no | ANA BHO 50K (open-data regime) |
| DataGEO-SP indigenous lands | `ti_datageo` (cross-check) | **licence not located** | no | IBGE TI (CGMAT qg_2022_610, limits from FUNAI); FUNAI itself not registered |
| DataGEO-SP forest inventory 2020 | `vegetation.npz`, `exposed_km_native_forest` | **licence not located** | no | none registered. IBGE land cover 2020 (`ibge_cobertura-uso-terra`, open-data regime) is in the SP-1b acquisition but its agreement with the inventory is only a diagnostic (`landcover_vegetation_agreement.csv`) |
| DataGEO-SP landslide risk | `risk.npz` (warning, not in the P cost) | **licence not located** | no | none registered |
| ICMBio/CECAV caves (CANIE), DataGEO caves | `sensitive.npz`, `cells_with_cave_record` | terms not located; internal use; **sensitive** (positions never published) | no | none; counts only |
| DataGEO-SP geological/palaeontological sites | `sensitive.npz` | **licence not located**; sensitive | no | none |
| IPR CCUS platform (layers 4, 7, 11, 21, 37, 366, 367) | SP-1c plants, ducts, REPLAN | no licence; terms of use; non-commercial research with citation; decision of 2026-12-13: use authorised in the portal with citation, suspend on objection | allowed under that decision, with IPR provenance visible on every result (pending, roadmap 2.x) | none |

Effect on the public graph (roadmap 2.3). The SP-1b **cost surface** of parameter set `P` uses SRTM, IBGE, ANA BHO and CNUC only (area factors apa, urban, water, slope; line crossings river, road, rail). The `shared_ibge_P` and `shared_ana_P` trees are therefore buildable from layers of known terms. What still touches non-released layers in the stage 2 and 2.1 outputs: the exposure columns of `catalogue.csv` (`exposed_km_indigenous` may use `ti_datageo`, `exposed_km_native_forest` uses the DataGEO forest inventory, `cells_with_cave_record`, `cells_with_geo_palaeo_record`) and every `*_cpla` scenario. Which indigenous layer (`ti_ibge` or `ti_datageo`) feeds each exposure column was not verified here. A public variant needs those columns recomputed from registered substitutes or dropped; the cave and heritage counts stay restricted regardless of licence (METHODOLOGY E.1).

Data states (acquired, integrity checked, content validated, internal use, release for redistribution) are separate: per `sp1b/acquisition_register.csv`, 7 SP-1b sources are acquired and none is released for redistribution by the project.

## 6. Pyodide: `scipy.optimize.milp` and `networkx`

Only the official Pyodide page "Packages built in Pyodide" (https://pyodide.org/en/stable/usage/packages-in-pyodide.html) was consulted. Nothing was installed or run.

| Package | Listed | Version listed |
|---|---|---|
| Pyodide (stable, page header) | yes | 314.0.8 (the Python version it embeds is **not stated on that page**) |
| `scipy` | yes | 1.18.0 |
| `networkx` | yes | 3.6.1 |
| `highspy` | yes | 1.13.1 |
| `numpy` / `pandas` / `shapely` / `pyproj` | yes | 2.4.6 / 3.0.2 / 2.1.2 / 3.7.2 |

`scipy.optimize.milp`: the page lists `scipy` but says nothing about `scipy.optimize`, `milp` or HiGHS limits ("not stated"). Whether `milp` imports and solves inside Pyodide is therefore **not confirmed by the documentation**; it must be shown by a test in task M4 (a small MILP and a `networkx` shortest path under Pyodide, against the Python result). `networkx` is available. Because `highspy` is also listed, a fallback to HiGHS directly exists. The page lists package names; it does not give download sizes, which matter for the 2 s target in roadmap 2.3. Note: the repository's `ADR-0018` already uses scipy as the LP check.

## 7. Gaps to resolve before M-track code

1. Decide the fate of stage 2 and 2.1 (untracked) before building the graph on them.
2. Confirm which indigenous and forest layers feed the exposure columns, and produce a public variant from registered substitutes (section 5).
3. TTEA: no compression, no conditioning, no barge, no monetary harmonisation; base year absent for road and rail; `PIPE-FL`/`PIPE-FT` are hypotheses; verify `PIPE-K-HIGH` against the paper.
4. Modelar M5 storage: IndexedDB `geoinfra-workspace` v1 is shared with the scenario builder.
5. M4: demonstrate `milp` and `networkx` under Pyodide; measure load size.
6. `alt-sp2-v3-*` folders have no registry line.
