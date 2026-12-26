# SP-2 — CO₂ supply, mass balance and exploratory flows (São Paulo pilot)

Started 2026-12-15. Boundary: **sources → REPLAN**, the same as SP-1c. Results are
illustrative. Nothing here states operational feasibility, route, CAPEX or OPEX.

## 0. How this record is organised

Each stage lists: what it reads, what it writes, the script that produces it, the
test that protects it, and what it does **not** show. Scripts only read SP-1c
tables and write under `data/supply/sp2/`. Inputs are never modified.

**What is published and what stays local.** The balance tables (SP-2.1, SP-2.2), the
node tables and the manifests are in Git. The tables that carry the cell-by-cell paths
of the SP-1b networks, their per-network statistics (which include the `shared_cpla_P`
variant, built on the CPLA/DataGEO drainage layer) and the SP-2.4 flow tables stay
local until CPLA confirms in writing that derived products may be redistributed. The
list, the motive, the missing authorisation and the command that reproduces each table
are in `data/supply/sp2/README.md`. Aggregate figures in this record come from those
tables; the tables are not distributed.

**Reproducibility.** Rerunning `scripts/run_sp2_flows.py` into a separate folder gives the
same run id (`inputs_sha256` and `code_sha256` match) and byte-identical outputs in 13
of the 16 tables. The other three (`flow_runs.csv`, `capacity_whatif.csv`,
`solver_validation.csv`) differ only in the wall-clock columns `lp_seconds` and
`lp_edge_level_seconds`; every flow, cost and status value is identical.

| Stage | Script | Output | Test |
|---|---|---|---|
| SP-2.1 input audit | `scripts/audit_sp2_inputs.py` | `data/supply/sp2/input_checks.csv` | `tests/test_sp2_input_audit.py` |
| SP-2.2 mass balance and scenarios | `scripts/build_sp2_balance.py` | `data/supply/sp2/balance_*.csv`, `balance_manifest.json` | `tests/test_sp2_balance.py` |
| SP-2.3 network graph: nodes, edges, segments, network family | `scripts/build_sp2_network.py` | `data/supply/sp2/network/` (15 files incl. `network_manifest.json`) | `tests/test_sp2_network.py` |
| SP-2.4 required flows, solver cross-check, hypothetical-capacity sensitivity | `scripts/run_sp2_flows.py`, `scripts/sp2_flows_scipy.py`; reuses `src/geoinfra/lp.py` | `data/supply/sp2/flows/<run_id>/` (16 tables + `flows_manifest.json`) | `tests/test_sp2_flows.py` |
| SP-2.5 bottlenecks and SP-3 parameters | planned | | |

## 1. Inputs (from SP-1c, read only)

`data/supply/sp1c/`: `sp2_supply.csv` (172 plants), `sp2_balance.csv` (3
scenarios), `scenarios.csv`, `facilities.csv`, `readiness.csv`, `state_check.csv`,
`seasonal_profile.csv`, `replan.csv`. Definitions and sources are in
[pilot-sp-sp1c.md](pilot-sp-sp1c.md).

## 2. Standing decisions carried from SP-1c

- Central supply scenario is the reference; low and high are sensitivity.
- Individual plant estimates are class C (scenario built from authorised
  capacity), not observations. The state total is class B.
- 29 plants have no estimate; 11 plants have no coordinates.
- Cogeneration is outside the base case. July is a separate seasonal scenario (about 1.87 times the annual mean month;
  state profile, not plant specific; a monthly mean, not a daily peak).
- REPLAN is the geographic reference destination. Its CO₂ receiving capacity was
  not found and **no value may be assumed**.

## 3. SP-2.1 — input audit (2026-12-15)

36 checks: 30 pass, 6 information, **0 fail**. Table:
`data/supply/sp2/input_checks.csv`. Method: each check states observed, expected and
status. The test also breaks a copy of the balance and confirms the audit fails.

What was confirmed:

- The four tables list the same 172 plants, with unique ids.
- For low, central and high: plant sums equal the published balance (tolerance
  0.5 kt for per-plant rounding), and gross × capture fraction equals the state
  potential.
- Central gross (9 324 kt) equals the mean of the five-year state series.
  Low (8 762) and high (10 096) are the observed minimum and maximum of that
  series, so the bounds are observed extremes, not modelled uncertainty.
- Every estimate is class C. No negative value; each plant has all three
  scenarios or none.
- All located plants fall inside the São Paulo bounding box (sanity check only).
- July uses one state-wide share (0.1588 of annual) for every plant, so
  it cannot rank plants against each other.
- REPLAN receiving capacity is empty, in `replan.csv` and in the balance.

What SP-2 must carry forward (information, not defects):

- **Unlocated parcel:** 11 plants carry supply but have no coordinates. They are
  4.9 % of the state potential in every scenario (central: 435.4 kt of
  8 857.8 kt). They stay as a parcel outside the map and the flow problem; any
  result must state that 4.9 % is not placed.
- **Network link:** all 132 located plants with an estimate (143 with an
  estimate, minus the 11 without coordinates) lie inside the SP-1b candidate
  network. 9 located plants lie outside it, but none has an
  estimate, so they carry no supply and stay out of the flow problem.
- **Shared coordinates (corrected in SP-2.3):** the audit counted only *exactly
  equal* coordinates and found one pair (`SP-IPR4-340`, `SP-IPR4-95`). Spatial
  identity in the model is the 500 m grid cell, not coordinate equality. Two cells
  hold two facilities each: that pair, and `SP-IPR4-161` / `SP-IPR4-441`, whose
  coordinates differ by about 50 m but fall in the same cell. See section 5.3.
- **Meaning of `in_sp1b_network` (clarified in SP-2.3):** the flag is
  `co2_total_kt > 0` in the IPR inventory, the filter that selected the 152 SP-1b
  units. It says the plant was a unit of the SP-1b experiment, not that a branch
  was traced to it by an independent test.
- **Text encoding:** names and municipalities are valid UTF-8. They are labels,
  never join keys.

Correction made during the audit: the first version of the network check expected
all 161 located plants inside the network and failed on 9. The expectation was
wrong, because those 9 have no supply. It was replaced by two checks (plants with
supply outside the network, expected 0; plants without supply outside, reported).
The inputs were not touched.

Does **not** show: that any plant emits the stated amount, that the network
connects a plant to REPLAN, or any capacity.

## 4. SP-2.2 — mass balance and scenarios (2026-12-15)

Reads `sp2_supply.csv`, `sp2_balance.csv` and `seasonal_profile.csv` (SHA-256 of each
in `balance_manifest.json`). Computes no flow, capacity, route or cost.

### 4.1 Tables (all in `data/supply/sp2/`)

| File | Content |
|---|---|
| `balance_annual.csv` | per scenario: gross, not captured, potential, flow candidates, unlocated parcel, residual |
| `balance_monthly.csv` | per scenario and month: kt/month, mean t/d, ratio to the annual mean daily rate |
| `balance_july_vs_annual.csv` | July against annual for flow candidates, unlocated parcel and state total |
| `balance_by_plant.csv` | 172 plants: role, annual kt and July (kt/month and mean t/d) per scenario |
| `balance_reconciliation.csv` | 24 mass and traceability checks (0 fail) |

### 4.2 What each scenario means

| Scenario | Gross CO₂ (kt/yr) | Capture | Potential (kt/yr) | Reading |
|---|---|---|---|---|
| low | 8 762 | 0.85 | 7 447.7 | lowest year of the 2021-2025 state series, low capture assumption |
| central | 9 324 | 0.95 | 8 857.8 | mean of the series, central capture assumption; **reference** |
| high | 10 096 | 1.00 | 10 096.0 | highest year of the series, full capture |

- Low and high are **historical extremes of five years combined with a capture
  scenario**. They are not a confidence interval and carry no probability.
- The capture fraction is a scenario (`FERM-CAPTURE`, status `scenario`), not a
  measured plant property. Availability and conditioning are unknown and not
  applied, so every figure is a **ceiling** on transportable CO₂.
- Plant values are class C (allocated from authorised capacity). The state totals
  are class B. Summing plants gives a scenario, not an observation.
- Cogeneration is outside the base case.

### 4.3 Annual balance and reconciliation

Central (kt/yr): gross 9 324.0 = captured potential 8 857.8 + not captured 466.2.
The potential splits into 8 422.4 on 132 located flow candidates and 435.4 on 11
plants without coordinates (**4.9 %**, the same share in every scenario). The
unlocated parcel is kept as a line, not spread on any map. Residual between the
plant sum and the potential is below 0.01 kt (rounding of plant values).

### 4.4 Monthly balance and July

Monthly values apply the state monthly share to every plant. Central case:

| Month | Share | kt/month | Mean t/d | × annual mean |
|---|---|---|---|---|
| Jan–Mar | 0.14 %, 0.09 %, 0.81 % | 12.4, 8.0, 71.7 | 400, 285, 2 314 | 0.02, 0.01, 0.09 |
| Apr | 5.70 % | 504.9 | 16 830 | 0.69 |
| May–Jun | 13.98 %, 13.47 % | 1 238.3, 1 193.1 | 39 946, 39 772 | 1.65, 1.64 |
| **Jul** | **15.88 %** | **1 406.6** | **45 375** | **1.87** |
| Aug–Sep | 15.64 %, 14.60 % | 1 385.4, 1 293.2 | 44 689, 43 108 | 1.84, 1.78 |
| Oct–Dec | 10.86 %, 6.90 %, 1.95 % | 962.0, 611.2, 172.7 | 31 031, 20 373, 5 572 | 1.28, 0.84, 0.23 |

- May to September hold 73.6 % of the year; January to March and December hold
  about 3 %. The annual mean daily rate (24 268 t/d central) describes no month.
- **July is given two ways** (decision of 2026-12-15): monthly supply
  Q_jul = 0.1588 × Q_annual (kt/month) and mean daily rate
  q_jul = Q_jul × 1000 / 31 (t/d). Central: 1 406.6 kt/month and 45 375 t/d, of
  which 43 144 t/d on the flow candidates and 2 230 t/d on the unlocated parcel.
  Ratio to the annual mean: 0.1588 × 365 / 31 = 1.87, as in the seasonal profile.
- The 45 375 t/d is a **monthly mean**, not an observed daily peak. Daily peaks
  within July are unknown. The SP-1c column `july_peak_central_t_per_d` is a
  monthly mean under a misleading name; SP-2 calls it `july_*_mean_t_per_d`.
- The July/annual comparison says the supply is seasonal. It does **not** size
  any pipe, compressor or storage and says nothing on receiving capacity.

### 4.5 Declared residuals and conventions

- The 12 monthly shares in SP-1c sum to **1.0002**, not 1 (rounding to four
  decimals). Shares are used as published; the 12-month total exceeds the annual by
  1.8 kt in the central case (0.02 %). The check tolerates 0.05 % and states the cause.
- Days follow a non-leap calendar (365; July 31); the profile is a multi-year mean.
- July t/d in the by-plant table is rounded from kt with three decimals, so it can
  differ by up to 0.016 t/d from the unrounded value (tolerance recorded in the check).

### 4.6 Roles of plants, and a refinement of the SP-2.2 rule

| Role | Plants | Supply | In the flow problem |
|---|---|---|---|
| `flow_candidate` | 132 | yes | yes |
| `unlocated_parcel` | 11 | yes | no (no coordinates) |
| `no_estimate` | 29 | none | no |

The 29 plants without estimate are all located: 9 lie outside the SP-1b network and
20 lie inside it. Only the 9 were named in the task rule, but the 20 also carry no
supply, so the flow problem is the same 132. `SP-IPR4-340` and `SP-IPR4-95` remain
two rows with their own ids; SP-2.3 will join them in one node. No capacity is set
at REPLAN: `replan_receiving_capacity_kt` is empty in every scenario.

Does **not** show: flows, feasibility, a receiving capacity, plant emissions, or a
network connection from any plant to REPLAN.

## 5. SP-2.3 — network graph: nodes, edges, segments and the network family (2026-12-15)

Reads the SP-1b network arrays kept locally (`data/processed/pilot_sp/sp1b/*.npz`),
the SP-2.2 tables and the SP-1b grid. Writes `data/supply/sp2/network/`. No edge is
created, no connectivity is inferred from proximity, nothing is optimised, and no
SP-1b file is changed. The decision is recorded in
[ADR-0017](../decisions/ADR-0017-sp2-nos-por-celula-e-familia-de-redes.md).

### 5.1 Tables (`data/supply/sp2/network/`)

| File | Content |
|---|---|
| `network_registry.csv` | every recorded array: id, source, scenario, parameter snapshot, topology, physical km, weighted cost, hashes, role |
| `network_catalog.csv` | the registry without duplicates (23 distinct edge sets) |
| `nodes.csv`, `node_members.csv` | 150 cells as nodes (+ the REPLAN row); 152 facilities, one row each |
| `unplaced_facilities.csv` | 20 facilities that are not nodes, with the reason |
| `edges.csv`, `segments.csv` | the four exported networks, one schema, `network_id` in every row |
| `segment_requirements.csv`, `segment_participation.csv` | required flow per segment; share of each facility |
| `facility_paths.csv`, `network_flow_summary.csv`, `network_variant_comparison.csv` | path to REPLAN; concentration; difference to the reference |
| `parameter_snapshots.json` | frozen criteria weights (P `ps-32d224143f94`, W1 `ps-5cddd9b5d7ae`) |
| `network_checks.csv`, `network_manifest.json` | 71 checks (67 pass, 4 information, 0 fail); SHA-256 of inputs, code and outputs |

Tables derived from CPLA layers stay local until CPLA answers, as in SP-1b.

### 5.2 Audit of the recorded networks

The handover cited 22 networks. The three local files hold **29 arrays**
(`shared_networks` 10, `networks_three` 11, `networks_W1` 8), of which **23 are
distinct edge sets**. All 29 were identified by name, source, scenario, method,
parameter snapshot, topology, physical length, weighted cost (when the SP-1b table
has the row), edge-set hash and role. Every non-historical array is a connected
tree that holds all 150 unit cells and the REPLAN cell, and its physical length
agrees with the SP-1b `network_km` (within 0.06 km) wherever a row exists.

| Role | Arrays | What it is |
|---|---|---|
| reference | 1 | `shared_ibge_P`: working baseline, not the only network and not shown to be superior |
| drainage-source variant | 4 | same criteria, hydrography from ANA or CPLA (`shared_ana_P`, `shared_cpla_P`, and their W1 versions) |
| parameter variant | 1 | `shared_ibge_W1`: APA priced (weight 1 instead of 0) |
| method variant | 9 | `union_*` (independent paths, no shared trunk) and `balanced0.1_*` (path-weight λ = 0.1, "not adopted") |
| constraint test | 2 | `*_exclusion_test`: hypothetical exclusion of five candidate-block layers; a scenario hypothesis, not a route |
| historical, retired | 6 | alternatives A, B, C of the first SP-1b round (co-location factor retired by ADR-0016) |
| duplicate | 6 | exact copies, provenance kept (see below) |

Duplicates: `networks_three` repeats `union_ibge_P`, `shared_ibge_P`, `union_ana_P`
and `shared_ana_P` (the SP-1b script aborts if they differ), and alternative D
equals `union_*_W1` for both drainages. None is counted as an alternative.

What the evidence supports about independence:

- **Not one interchangeable set.** `union` is a no-sharing counterfactual with four
  entries into REPLAN, not a competing pipeline. The exclusion tests and W1 are
  scenarios on the same corridors. Only the three drainage-source variants and
  the reference are comparable shared-trunk constructions, and even those differ by
  their input data, so they are comparable under that caveat.
- **Exact-edge overlap understates corridor agreement.** Against the reference,
  `shared_ana_P` shares 37.7 % of the reference length edge for edge (edge Jaccard
  0.23), but the SP-1b overlap table (`network_overlap.csv`, drainage = ana) gives
  a symmetric mean of 84.4 % of cells within 2.5 km of the other network and 96.6 %
  within 5 km. `shared_cpla_P` shares 34.2 % of the reference length exactly.
  Exact Jaccard must not be read as "different corridors".
- **Alternatives A to C are not routes.** In the recorded W1 scenario `m = 1.0`
  (no co-location discount); D equals the union, and A, B, C differ from D in 3 to 9 %
  of their edges (edge Jaccard 0.91 to 0.97, measured here). The cause of that
  difference was not investigated. C is **not a tree** ("the cheaper of A and B per
  unit, no junction assumed"), so it cannot be rooted or accumulated. They are kept
  as history.

### 5.3 Node rule

A node is the 500 m grid cell that holds an SP-1b unit, found with
`Model.cell` itself (projection to the grid CRS, 500 m cell, nearest domain cell
when outside the domain). No second indexing function exists. `Model` is not
instantiated; its method is called on a stand-in with the grid, domain and shape.
Original coordinates are never moved; each member row records the cell, the
distance to the cell centre and the method.

Recomputed, never typed in (checks `nodes-*`, `units-vs-sp22`, `mass-nodes-*`):

| Quantity | Value |
|---|---|
| SP-1b units (facilities placed) | 152 = 132 with estimate + 20 without |
| distinct cells = nodes | 150 |
| nodes with supply | 131 (= 132 − 1 merge) |
| nodes without supply | 19 |
| units moved by the nearest-domain rule | 0; largest distance to a cell centre 336.6 m (half-diagonal 353.6 m) |
| cells with two facilities | `N1271593`: `SP-IPR4-340` + `SP-IPR4-95` (44.5 + 24.3 kt, central); `N1125797`: `SP-IPR4-161` (97.1 kt) + `SP-IPR4-441` (no estimate) |
| not nodes | 20: 11 `unlocated_parcel` (435.4 kt central, 4.9 %) and 9 located facilities that are not SP-1b units |

All 152 facility ids stay in `node_members.csv` with supply, evidence class (C) and
coordinate status. Node supply is the sum of its members with a valid estimate;
mass is conserved facility → node → SP-2.2 balance (8 422.4 kt central). The node is
a computational unit and **does not prove a physical connection** between the
facilities it groups. The 11 facilities without coordinates are kept apart as
`unlocated_parcel` and are not placed anywhere.

### 5.4 Edges and segments

Edges come only from the recorded arrays. Length is the grid step: 0.5 km
orthogonal, 0.7071 km diagonal (`Model.lengths`). Validated before use: the grid
CRS is projected in metres with a 500 m cell, and the step length differs from the
geodesic length between cell centres (GRS80) by at most **0.054 %** over 38 608
edges (grid manifest: scale error up to 0.077 %). Weighted km-equivalents appear only
in the registry (`weighted_cost_km_eq`) and never in `edges.csv` or `segments.csv`.

Segments run between key cells (REPLAN, unit cells, junctions, leaves) with
`junctions_and_segments`; each edge carries its `segment_id`. Counts agree with the
SP-1b tables:

| Network | Edges | Segments | Junctions | km |
|---|---|---|---|---|
| `shared_ibge_P` (reference) | 6 491 | 209 | 60 | 3 916.1 |
| `shared_ana_P` | 6 416 | 210 | 63 | 3 885.0 |
| `shared_cpla_P` | 6 607 | 218 | 68 | 3 967.5 |
| `union_ibge_P` | 19 094 | 293 | 144 | 11 206.3 |

### 5.5 Required flow per segment (preparation for SP-2.4)

Required flow = supply accumulated upstream of a segment, for annual kt and for
July (kt/month and mean t/d), low/central/high. It is **not** a capacity and not an
operational flow, and nothing is optimised. Central results:

| Network | Entries into REPLAN | Largest entry | Median path of a facility (km) | km with ≥ 50 % of total | km without supply flow |
|---|---|---|---|---|---|
| `shared_ibge_P` | 1 | 100 % | 552 | 369 | 366 |
| `shared_ana_P` | 1 | 100 % | 543 | 373 | 359 |
| `shared_cpla_P` | 1 | 100 % | 546 | 375 | 370 |
| `union_ibge_P` | 4 | 86 % | 277 | 40 | 883 |

Every network routes the same 8 422.4 kt/yr (43 144.5 t/d mean in July, central) from
the 131 supply nodes; the unlocated parcel (435.4 kt) is outside every network.

Reading, without sizing anything:
- A shared tree has one entry into REPLAN by construction (single root cell of a
  Steiner tree). The 100 % at the entry is structural concentration, not a finding
  about demand.
- Roughly 370 km of the shared trunk carries at least half of the supply in every
  shared variant; the union spreads it, at a median facility path half as long but
  with about three times the length.
- 359 to 370 km (about 9 %) of each shared tree serves only units without an
  estimate (the 20 in the 152); it carries no supply flow.
- The mean flow-weighted haul distance is about 571 to 575 km in the shared trees
  and 297 km in the union. Shared trees minimise built length, not haul distance.

### 5.6 What SP-2.3 does not show

No route, capacity, bottleneck in the engineering sense, cost, feasibility or
physical connection of facilities. It does not say that `shared_ibge_P` is better
than the other networks.

## 6. Architecture for route alternatives (design; nothing implemented)

GeoINFRA should offer several transport alternatives under different parameters
and scenarios. Five things must stay distinct:

| # | Concept | What changes | Today | Rule |
|---|---|---|---|---|
| 1 | independent network variant | data source, method or constraint set | `network_catalog.csv`: 23 distinct edge sets, 4 exported | never fused; each keeps its own `network_id`, `source_id`, `scenario_id`, `parameter_snapshot_id` |
| 2 | route alternative inside one network | the path chosen between two nodes | none; every recorded network is a tree | needs a graph with cycles, so a corridor graph (below) |
| 3 | route alternative from a parameter set | weights, crossing charges, constraints | W1 vs P, exclusion test, λ | one snapshot per graph; comparable only inside a stated scenario |
| 4 | multimodal alternative | mode of each leg | none | section 7 |
| 5 | selection or allocation of flow among alternatives | which flow takes which route | none | needs capacities and costs with evidence; SP-2.4 does not do it |

**Why the 22 (29) trees must not be merged.** They mix incompatible hypotheses: three
hydrography layers, two weightings, an exclusion hypothesis, a no-sharing method and
retired alternatives. Their union would be a graph with edges from different
assumptions and no scenario in which all of them hold. A union can be built only
among arrays that share one scenario, and the result is a corridor graph of that
scenario.

**Corridor graph (future).**
- Nodes: the SP-2.3 nodes plus junctions; edges: segments, each with `network_id`
  of origin (several networks may supply parallel edges).
- Consistency: within one graph, one `parameter_snapshot_id`, one drainage source and
  one constraint set; graphs of different scenarios are separate objects.
- Cycles: allowed only where two recorded corridors of the same scenario meet; no
  edge is added by proximity.
- Selection: alternatives are generated by explicit, named methods (for instance a
  penalised re-solve, a corridor exclusion test, a stated parameter set), each with a
  written reason. Enumerating all possible paths is not done.

**Route catalogue record (preliminary).** `route_id`; origin and destination node;
geometry as the ordered cell path; physical distance; territorial exposure (SP-1b
exposure fields, counts only for caves); `source_id` and data version hashes;
`scenario_id` and `parameter_snapshot_id`; method and code hash; evidence state
(discovered, inspected, validated, integrated); status "exploratory, not a route".
`network_catalog.csv` and `facility_paths.csv` are the first two tables of it.

## 7. Architecture for a multimodal network (design; nothing implemented)

- Every edge has a `mode` (pipeline, road, rail, waterway, shipping) and belongs to
  that mode's own network; modes are not mixed in one tree.
- Transfer nodes are explicit terminals, each with the pair of modes it joins.
- Connectivity between terminals exists only with a source (a documented terminal,
  siding, port berth); none is created by proximity, as for pipelines.
- Edge attributes with source, unit, reference date, geography and technology:
  capacity, length, time, cost per unit, energy.
- Transfer attributes: loading, unloading, transfer and conditioning cost and time;
  buffer storage.
- CO₂ compatibility as a constraint: phase and state (gas, dense phase, liquid,
  refrigerated), pressure, temperature, accepted impurities, container or vessel
  type. A mode is available for a stream only if its compatibility is documented.
- Implementation of transfers and their costs is a separate stage, when sources and
  data exist. No modal link and no cost value is created now.

## 8. SP-2.4 — required flows, solver cross-check and hypothetical-capacity sensitivity (2026-12-15)

Run `sp2-4-7a878aa371b2` (HEAD `3cad2a8`, working tree uncommitted), Python 3.11.9,
NumPy 2.4.6, SciPy 1.17.1. Script `scripts/run_sp2_flows.py`; independent
formulation `scripts/sp2_flows_scipy.py`; tests `tests/test_sp2_flows.py` (31 tests,
6 of which read the recorded run and skip without it). Decision record:
[ADR-0018](../decisions/ADR-0018-sp2-lp-em-grafo-comprimido-e-scipy-como-conferencia.md).

**What SP-2.4 shows.** On every exported tree the supply reaches REPLAN along the only
path the topology allows, so the LP **chooses no route**. It reproduces the supply
accumulated upstream of each segment (the *required flow*) and a transport work
(flow × km). The required flow is neither a capacity nor an operational flow, and
REPLAN has no documented receiving capacity.

### 8.1 Audit of the existing solver (`src/geoinfra/lp.py`, reused, not modified)

| Aspect | Finding |
|---|---|
| Model | Single-commodity minimum-cost flow: sources `0 ≤ s ≤ offer`, sinks `0 ≤ d ≤ limit`, arcs `0 ≤ x ≤ capacity`, `Σ d = target`. Solved exactly by successive shortest paths. |
| Units and sign | Declared by the problem (`flow_unit`, `cost_unit`) and only carried; flow positive along `tail → head`; `out(n) − in(n) = s_n − d_n`. |
| Tolerances | `TOLERANCE = 1e-6` flow units; `COST_TOLERANCE = 1e-12` relative to the largest cost. |
| Infeasibility | Status `infeasible` with a reason (`insufficient_supply`, `insufficient_receiving`, `insufficient_network_capacity`) and the minimum cut. |
| Checks | `violations()` re-derives the equations from the solution; `is_cost_optimal()` looks for a negative residual cycle. |
| Limitation 1 | Every sink needs a **finite** limit. The limit given to REPLAN, and the default arc capacity, equal the total offer: technical bounds that never bind, **not** a receiving capacity or a pipeline capacity. |
| Limitation 2 | Bellman-Ford per augmentation: on the 6 491-edge reference tree one edge-level solve took 123 s (165 s in the first probe); the 19 094-edge union tree would take much longer. |
| Limitation 3 | A maximum-delivery problem needs two solves: `solve(target=0)` returns `max_deliverable`, then `solve(target=max_deliverable)` returns the flows. |

Because of limitation 2 the internal solver runs on the **segment-compressed tree**
(nodes = segment end points, arcs = segments, cost = exact sum of the edge lengths).
Series edges carry one flow, since a segment has no supply and no junction inside it.
This is checked, not assumed: the edge-level solve of the reference tree (annual
central) gives the same flows and the same cost (4 839 577.68 kt·km) as the compressed
solve, and SciPy solves **every** case at edge level. No second LP engine was written.

### 8.2 Formulation

For each network and each of 9 supply scenarios (annual, July in kt/month and July as
mean t/d, each low/central/high), from the SP-2.2 and SP-2.3 tables only:

- sources: the 131 supply nodes with the node value of that scenario (the 11
  unlocated plants, 435.404 kt/yr central, stay outside; the 9 located plants without
  estimate carry no supply);
- destination: REPLAN cell, receives the total;
- arcs: segments towards REPLAN, cost = km (so the objective is transport work, in
  kt·km or t/d·km, not money).

Every row carries `network_id`, `edge_set_sha256` (from `network_registry.csv`),
`source_id`, `scenario_id`, `parameter_snapshot_id` (P = `ps-32d224143f94`) and
`run_id`; the manifest holds the SHA-256 of the 11 inputs, of the code and of the 16
output tables. Results go to `data/supply/sp2/flows/<run_id>/`; an existing run is never
overwritten and `runs_index.csv` only grows.

### 8.3 Independent check with SciPy

`sp2_flows_scipy.py` never imports `geoinfra` and receives only the plain edge list,
the offers and the root. It builds its own conservation matrix (sparse incidence of
the 6 491 to 19 094 edges), bounds and objective, and solves with
`scipy.optimize.linprog(method="highs")`. Compared per case: status, flows per edge and
per segment, flow into REPLAN, objective, and the node residual recomputed from the
flows (also for the internal solver's flows, at every cell).

| Comparison | Cases | Result |
|---|---|---|
| Required flow, internal vs SciPy | 36 (4 trees × 9 scenarios) | all pass; largest difference in edge flow, segment flow, objective and node residual is below 5 × 10⁻⁷ (resolution of the 6-decimal tables) |
| Required flow vs SP-2.3 accumulation (`segment_requirements.csv`) | 36 | all pass; largest difference 0.011 t/d (rounding of the published 3-decimal values) |
| Edge-level `lp.py` vs compressed `lp.py` | 1 (`shared_ibge_P`, annual central) | pass |
| Maximum delivery under hypothetical limits | 72 | all pass: delivered total equal in internal solver, SciPy and the closed-form tree recursion |

SciPy is declared in the `dev` extra only (`scipy>=1.13,<2`: 1.13 is the first release
built for NumPy 2, which the project already requires; the `highs` method of
`linprog` is the only API used). It is not in `dependencies` nor in `geo`; CI runs
`pip install -e ".[dev]"`, so it is installed there. The project has no lockfile. The
runtime path (`geoinfra.lp`) never imports SciPy.

### 8.4 Balances (kt, kt/month, t/d)

| | Annual central, kt/yr | July central, kt/month | July central, mean t/d |
|---|---|---|---|
| State potential (SP-2.2) | 8 857.800 | 1 406.619 | 45 374.795 |
| Unlocated parcel, 11 plants (4.9 %) | 435.404 | 69.142 | 2 230.392 |
| Located supply, 131 nodes = 132 facilities | 8 422.397 | 1 337.480 | 43 144.517 |
| Entering REPLAN, every tree | 8 422.397 | 1 337.480 | 43 144.517 |

The sum of the nodes equals the sum of the facilities (`node_members.csv`) and the
SP-2.2 flow-candidate total; the two shared cells keep their members and the sum of
their values (`SP-IPR4-340`/`95`, `SP-IPR4-161`/`441`). The t/d columns differ from the
kt/month × 1000 / 31 conversion by up to 0.109 t/d at system level, within the
declared rounding bound (0.0165 t/d per node). July is the **monthly mean** implied by
the state share 0.1588, 1.87 times the annual mean rate; it is not a daily peak.

### 8.5 Required flow, concentration and differences between the trees

Annual central; flows in kt/yr, lengths in km (full tables: `flow_concentration.csv`,
`flow_by_class.csv`, `network_comparison.csv`; July is the same shape scaled by 1.87
in t/d).

| Network | Entries into REPLAN | Largest entry share | km with ≥ 50 % of the flow | Median / mean / P90 segment flow | km without supply flow | Mean haul, km | Network km |
|---|---|---|---|---|---|---|---|
| `shared_ibge_P` (reference) | 1 | 100 % | 368.6 | 238.7 / 1 371.9 / 6 291.0 | 365.5 | 574.6 | 3 916.1 |
| `shared_ana_P` | 1 | 100 % | 373.1 | 210.0 / 1 347.0 / 6 249.0 | 358.7 | 571.2 | 3 885.0 |
| `shared_cpla_P` | 1 | 100 % | 375.3 | 182.1 / 1 306.6 / 6 255.7 | 369.7 | 572.0 | 3 967.5 |
| `union_ibge_P` | 4 | 86.2 % | 40.0 | 97.1 / 363.5 / 842.6 | 883.5 | 297.4 | 11 206.3 |

The three shared trees concentrate the whole flow in one trunk of about 370 km; the
union carries at most 7 260.2 kt/yr on one segment because its sources do not share a
trunk. These are **topological variants, not capacities**: the union is a
no-sharing counterfactual with about 2.9 times the length, and a shorter haul there is a
property of that construction, not a better route. No variant is ranked.

### 8.6 Hypothetical capacity sensitivity

A uniform per-segment limit is applied to every segment of a tree. It is a **sensitivity
test**, not a capacity: real capacity is unknown, no diameter or pressure is used and no
value is monetary. Nine levels, taken from the reference tree's required flow
(`capacity_levels.csv`): km-weighted quantiles 0.50, 0.75, 0.90, 0.95 of its annual
central segment flows (203.9; 1 021.3; 4 120.1; 7 320.5 kt/yr), its largest segment
flow (8 422.4, equal to its total supply) and 0.90, 0.75, 0.50, 0.25 of that
(7 580.2; 6 316.8; 4 211.2; 2 105.6 kt/yr). The same values are used for the four trees.
Two supply cases: annual central and July mean t/d. A limit in kt/yr is converted to t/d
by `× 1000 / 365`, so July is tested against the same *rate*.

Each case maximises the delivered total (no cost, no priority between plants);
unserved supply is `total − delivered`. Fraction of the located supply delivered:

| Level (kt/yr) | `shared_*` (3 trees) | `union_ibge_P` | July, `shared_*` | July, `union_ibge_P` |
|---|---|---|---|---|
| Q90 (4 120) | 48.9 % | 62.7 % | 26.2 % | 40.0 % |
| 0.50 × max (4 211) | 50.0 % | 63.8 % | 26.7 % | 40.5 % |
| 0.90 × max (7 580) | 90.0 % | 100 % | 48.1 % | 61.9 % |
| max (8 422) | 100 % | 100 % | 53.5 % | 67.3 % |

Readings, none of them a recommendation:

- In the shared trees one trunk segment limits the total, so the delivered amount
  equals the limit (`fraction = limit / total`). The union delivers more only because
  it has four entries into REPLAN, each allowed the same limit; this says nothing
  about which network is better.
- A limit equal to the largest annual flow delivers all of the annual central supply
  but only 53.5 % of the July mean (1 / 1.87): the seasonal requirement exceeds an
  annual-rate limit. This is a sensitivity of the model, not a sizing.
- The limiting set is reported two ways. *Curtailing segments* are those where the
  supply arriving exceeds the limit (for example 20 for the reference at Q90, 326.6 km).
  The *minimum cut* is read from the solver and checked by max-flow = min-cut: its
  value equals the delivered total in all 72 cases (reference at Q90 and 0.50 × max:
  the single segment `shared_ibge_P:S0180`).
- **Multiple optimal solutions.** In 66 of the 72 cases the maximum delivery is not
  unique: at a curtailing segment at least two contributors can trade places. The LP
  solution shown in `capacity_sources.csv` is then *one* optimum, with no priority
  among plants. The table also gives the minimum and maximum each source can deliver
  among all optima (for the reference at 0.50 × max, every one of the 131 sources can
  be fully served in one optimum and fully unserved in another). Flows per edge are
  compared with SciPy only in the 6 unique cases; in the others the compared
  quantities are the delivered total, the limits, the conservation residual and the
  cut value.

### 8.7 What SP-2.4 does not show

- No route choice, no feasibility, no CAPEX or OPEX, no capacity, no receiving
  capacity at REPLAN, no multimodal leg.
- The required flow of a variant that is not the reference is a property of that
  variant's topology; differences between trees are not differences of capacity.
- Source ranges, the cut and the curtailing segments depend on the hypothetical
  limit and vanish with it.
- Territorial exposure per segment is still not computed (see section 9).

### 8.8 Preparation for several routes (specification only; nothing implemented)

Section 6 and section 7 hold the design. SP-2.4 fixes what the future stage must keep
apart: (1) the reference network; (2) independent topological variants (the four
trees, never merged into one graph); (3) alternative paths *inside* one network, which
require cycles that none of the recorded trees has; (4) alternatives produced by a
change of parameters (snapshots P and W1, kept separate); (5) multimodal networks with
proven connections and terminals; (6) the choice or allocation of flows among the
alternatives. To compare alternatives later the platform needs, per alternative: built
length, distance travelled by each source, flows, bottlenecks, territorial exposure,
cost when parameters exist, route changes after a parameter change, modal
combinations, and explicit terminal and transfer costs. The present tables already
carry `network_id`, `edge_set_sha256`, `parameter_snapshot_id` and `run_id` so that
alternatives can be compared row by row.

**SP-2.5 list of missing parameters (to be completed there):** capacity of each
segment and of the entry into REPLAN; receiving capacity at REPLAN; CO₂ stream
specification and conditioning requirements; availability of each plant's stream;
unit costs with year, geography and technology; legal state of each corridor; and the
coordinates of the 11 facilities without them.

## 9. Open points

- The handover cited 22 networks; the files hold 29 arrays and 23 distinct edge
  sets. The 22 figure was not found in any SP-1b table.
- `shared_ibge_P` is a working baseline by decision of 2026-12-15, not a result of
  comparison.
- Territorial exposure per segment is not available (SP-1b reports it per network);
  it would need the local layers to be re-read in a later stage.
- SP-2.4 uses a uniform hypothetical limit; segment-specific limits would need
  evidence (SP-2.5). The comparison between trees under a uniform limit mostly
  reflects the number of entries into REPLAN.
- The edge-level and compressed solves agree on one case checked directly
  (reference, annual central); the others rest on the structural argument of 8.1 plus
  the SciPy edge-level check of every case.
- The segment table rounds lengths to 3 decimals while edges carry 4; the LP uses the
  sum of the edge lengths (differences below 0.0006 km + 7e-6 km per diagonal step), so
  the transport work differs from the SP-2.3 low_times_km by about 2 parts in 10⁶.

## 10. SP-2.5 — register of missing parameters and the purpose of the next stages (2026-12-15)

`data/supply/sp2/missing_parameters.csv` lists 31 parameters that the study needs and
does not have, or has only as a scenario. Each row carries a unique id, description,
unit, current value, status (known, estimated, hypothetical, absent, pending), evidence
class and source, reference date, geography, uncertainty or range, the effect on the
model, the stage that depends on it, a priority (P1 to P3), the entity that could supply
it and whether it **blocks** the stage or only **refines** it. No value was invented: 24
parameters are absent, 3 hypothetical, 2 estimated and 2 pending, and the cost
parameters (CAPEX, OPEX) are empty on purpose until a source with base year, technology
and geography exists.

Priority P1 (13 rows, 12 of them blocking): REPLAN receiving capacity, CO₂ stream
specification, capture fraction, supply per facility, coordinates of the 11 producers
(4.9% of the central supply), pipeline capacity, diameter, operating pressure and phase,
CAPEX, OPEX, land status, environmental and legal status of corridors, and what happens
to the CO₂ after REPLAN. Capture fraction is P1 but refining, because the three
scenarios already bracket it.

The purpose of the later stages is **not necessarily a single route**. The study aims at
alternative routes under different parameters and scenarios (the base case included),
shared trunks and branches, a comparison between them, and multimodal transfer nodes
that carry their own cost, time, infrastructure and limits (not only a geometric
connection), with different modal combinations. Five stages are kept apart:

| Stage | Content | State |
|---|---|---|
| 1 | Fixed network and required flow | done (SP-2.1 to SP-2.4) |
| 2 | Generation and comparison of alternative routes | not started; blocked by rows 008, 018 and 019; architecture designed in [alternative-routes-stage.md](../architecture/alternative-routes-stage.md) |
| 3 | Flow and capacity optimisation | not started; needs rows 001, 002, 011 to 013 and 027 |
| 4 | Multimodal expansion | not started; blocked by rows 002, 021 and 022; modes in rows 023 to 026 |
| 5 | Techno-economic evaluation and investment scenarios | not started; needs rows 015, 016, 028 and 029 |

No multimodal network exists in the code or in the data; the architecture of sections 6
and 7 is a design. The common GeoINFRA engine stays shared and each pilot keeps its own
configuration. See [ADR-0019](../decisions/ADR-0019-sp2-5-registro-de-parametros-e-etapas.md).

The register also carries an impact level and candidate sources (not verified) for each
parameter; the priority-by-impact matrix is generated into
[pilot-sp-sp2-5-matrix.md](pilot-sp-sp2-5-matrix.md) by `scripts/build_sp2_matrix.py`.
The design of stage 2 that follows from it is in
[alternative-routes-stage.md](../architecture/alternative-routes-stage.md) and
[ADR-0020](../decisions/ADR-0020-arquitetura-da-etapa-de-rotas-alternativas.md); it is a
design only, and the multimodal stage is not started.

## 11. SP-2.5 / P3 — location of the 11 producers without coordinates (2026-12-15)

Parameter SP2-P-008. Full record: [pilot-sp-sp2-5-location.md](pilot-sp-sp2-5-location.md);
rules: [ADR-0021](../decisions/ADR-0021-sp2-5-classes-de-localizacao-e-governanca-de-parametros-editaveis.md).
Nothing in sections 1 to 10 was reopened: no supply value, node, edge or network hash
changed, and the 11 producers (435.404 kt/yr central) stay in the state aggregate
balance.

All 11 CNPJ keys were resolved in the federal registry (identity and rural address
only). No official position was found. Result: **0 class A, 0 class B, 1 class C
(Clementina, diagnostic only; about 33.1 km from `shared_ibge_P`, about 5.0 km from
`union_ibge_P`), 10 class D.** A secondary-source point for Dois Córregos equals, to
four decimals, the coordinate of the inventory unit SP-IPR4-150 that is already located
and in the network; it was not attributed to the Raízen establishment. Cadastral
situation (for example Itaí, INAPTA since 2024-08-26) is kept in fields separate from
supply and is not evidence of operation.

Consequence for the table of section 10: row 008 stays blocking for any ranking or
comparison that includes the 11 producers; stage 2 may still run in its exploratory
form on the 132 located facilities. The register `missing_parameters.csv` was not
edited in this round.

## 12. SP-2.5 / P4 — territorial, environmental and legal evidence (2026-12-15)

Parameters SP2-P-018 and SP2-P-019 (and SP2-P-020 in part). Full record, evidence matrix and
open questions: [pilot-sp-sp2-5-p4-territorial.md](pilot-sp-sp2-5-p4-territorial.md). Nothing in
sections 1 to 11 was reopened and `missing_parameters.csv` (and its generated matrix) was not edited.

Official texts read (CONAMA 428/2010, 473/2015 and 508/2025; IN MMA 2/2017; Portaria
Interministerial 60/2015; CETESB Resolução 017/2026/P) support these statements only:
the 3 km band of CONAMA 428 was transitional and expired by its terms in December 2020; the
2 km figure is the trigger of a **notice to the UC manager** for projects without EIA/RIMA
(art. 5 as rewritten by Res. 508/2025), with non-binding contributions; for projects with
EIA/RIMA the manager's authorisation is required (art. 1); Portaria 60/2015 governs federal
licensing under IBAMA only (pipelines: 5 km Legal Amazon, 3 km elsewhere, table values); IN MMA
2/2017 is a method to classify cave relevance, not a buffer or a prohibition. The networks
cross 21 conservation units, 1.4 km of indigenous land and 0.1 km of quilombola territory
(scenario W1) and 2 cave-record cells. **No proven legal prohibition was established**; no
blocking rule or weight was created. Archaeology, formal APP, tenure, SIGEF and CAR were not
assessed (sources not read or not acquired).

Consequence for the table of section 10: rows 018 and 019 stay blocking for **route selection**
and the techno-economic stage; they do not block the exploratory generation of alternatives,
where the layers appear only as context with their evidence category.

## 13. SP-2.5 / P5 — supply and availability of the facilities (2026-12-15)

Parameters SP2-P-003, 004, 005, 006, 007, 009 and 010. Full record:
[pilot-sp-sp2-5-p5-supply.md](pilot-sp-sp2-5-p5-supply.md). The SP-1c supply was reviewed and
**not changed**; no capture factor, supply value, network or register row was edited, no supply
was transferred between installations, and cogeneration stays outside the base case.

Public sources give observed ethanol production only by state (ANP, no producer column) and
authorised capacity per CNPJ (not production). No per-plant production, utilisation,
availability, seasonal profile, conditioning loss or operating capture was found; planned
capture exists only as a research centre announced on 10/06/2026, with no site and no capacity.
Eighteen records carry "em recuperação judicial" in the ANP name; twelve hold 619.4 kt/y
central (7.0%). The Raízen group, 23 installations, holds 1,371.4 kt/y (15.5%) and is in an
extrajudicial recovery with unit sales reported by the press; whether any São Paulo unit
changed owner was not found. Cadastral status was obtained for 8 of 24 flagged CNPJs (the
service limited the rest) and is not used to infer operation. Supply per facility stays class
C. An enquiry to producers and to ANP was drafted and is `NOT_SENT`.

Consequence for the table of section 10: rows 003, 004, 005, 006, 007 and 009 keep their state;
none blocks the exploratory generation of alternatives; they limit flow optimisation and any
claim of an operational capture volume.

## 14. SP-2.5 acquisition register of the 31 parameters (15/12/2026)

The 31 parameters were consolidated in `data/supply/sp2/acquisition/` (register, 10 `NOT_SENT` enquiry
drafts) without changing the central register. Resolution: 3 resolved (009, 010, 014), 7 partial
(003, 006, 007, 008, 011, 019, 031), 4 depend on an external response (001, 004, 005, 027) and 17 are
absent. No parameter is `verified`. SP2-P-008 records zero A/B locations, one C and ten D, with
435.404 kt/yr outside the spatial network. Exploratory generation is not blocked by gaps that only
prevent selection or optimisation. Record: [pilot-sp-sp2-5-acquisition-plan.md](pilot-sp-sp2-5-acquisition-plan.md).

## 15. Stage 2 prototype: exploratory alternative corridors (2026-12-15, local, not committed)

Engine `src/geoinfra/alternatives.py`, run script `scripts/run_sp2_alternatives.py`, controls
table `scripts/build_sp2_alternatives_controls.py`; design in
[alternative-routes-stage.md](../architecture/alternative-routes-stage.md). Outputs are local
in `data/supply/sp2/alternatives/<run_id>/` (the CPLA scenario derives from restricted layers).
Every record is an **exploratory geometric alternative** with `mode=pipeline`: no ranking, no
preferred route, no feasibility, no capacity or money.

| Run | Scope | Result |
|---|---|---|
| `alt-sp2-v1-5src` | 6 scenarios x 5 supply nodes (evenly spaced ranks of base reference cost), k = 4, plus a 14-case sensitivity of the method settings and local comparison maps | 102 distinct routes (30 references, 72 alternatives), 12 cross-method duplicates flagged; 263 s, peak 0.64 GB |
| `alt-sp2-v1-base-131src` | base scenario `S0_P_ibge`, all 131 supply nodes, both methods | 530 distinct routes (131 references, 399 alternatives); 1181 s, peak 0.61 GB |

**Base scenario, 131 nodes (requested vs produced, reference included):** `penalised` 519 of 524
(128 sources complete, 2 stopped by the cost cap, 1 by the attempt limit); `exclusion` 517 of 524
(4 sources disconnected once the corridors were removed, 1 cost cap). Sources close to REPLAN
(shortest reference 10.7 km) get fewer alternatives because the anchor zones cover most of the path.
Reference length: median 279.6 km, maximum 544.4 km (grid basis, 8-neighbour steps).

**Diversity.** Mean of the largest overlap of an alternative with another kept one: 0.26 (limit
0.7, maximum observed 0.69), measured as the length share within 8 cells (4 km) outside the anchors.
Mean cost ratio to the reference 1.066, maximum 1.553 (cap 1.6). `exclusion` adds almost nothing
over `penalised` on this graph: 375 of its 386 alternatives repeat a `penalised` corridor, so only
11 are new. The method is kept for its disconnection signal, not as a second source of options.

**Against SP-1b.** The reference paths use only edges of `union_ibge_P` (share 1.0), so the engine
reproduces the independent least-cost paths. Against the shared tree `shared_ibge_P`, the reference
paths have 13 % of their length within 1 km of the tree and 40 % within 5 km; the alternatives 10 %
and 39 %. The tree is a minimum-total-length construction; the independent paths mostly run beside
it, not on it. Neither is a route.

**Territorial exposure (known layers only, counts and kilometres, never positions).** Mean strict-
protection exposure 1.58 km on reference paths and 1.47 km on alternatives; 51 of 131 sources have
at least one alternative with less strict-protection exposure than the reference. Indigenous land and
quilombola exposure are 0 km on average. These are cover shares of SP-1b layers, not legal blocks (P4:
no prohibition proven). Caves and palaeontological records are only counted per path, as in SP-1b.

**Scenarios (5 nodes).** Parameter variants (W1, W2, W3) and drainage variants (ANA, CPLA) each have
their own graph, snapshot and catalogue; for the farthest probe node the reference length is 544.4 km
(P/IBGE), 559.3 (W1), 558.4 (W2), 584.1 (W3), 544.0 (P/ANA) and 551.5 km (P/CPLA). A change of
parameter and a change of topology source are recorded as different `variation_kind`.

**Sensitivity of the method settings (2 probe nodes, base scenario).** Number produced stayed at 4 of 4
in all 7 settings; the penalty factor (2 to 5) did not change the result; the corridor radius (2 to 6)
and `max_overlap` (0.5 to 0.9) changed how close the kept alternatives are (largest kept overlap 0.37
to 0.65 for the nearer probe). Candidate controls with unit, base value, range, source and sensitivity
are in `parameter_controls.csv`; method values are technical hypotheses, not observed or normative.

**Limits.** Two probe nodes are not a calibration. The cost surface is the SP-1b sensitivity surface,
not calibrated. Windowed search is exact for the reference (checked against the full-grid cost in tests)
but alternatives are searched only inside the window. SP2-P-008, 018 and 019 are still absent: no
ranking, no preferred route. Visual and cartographic approval of the local maps is a separate review.

## 16. Stage 2.1: validation of the generation controls (2026-12-15, local, not committed)

Scripts `scripts/run_sp2_alternatives_validation.py` (sweep, maps) and
`scripts/build_sp2_alternatives_report.py` (quality, coverage, cost tables); pure helpers in
`src/geoinfra/alt_validation.py`; 14 new tests in `tests/test_alt_validation.py` (sampling,
diversity, connectivity, cost recomputation, repetition, control variation, stability,
reproducibility). Outputs, all local and git-ignored except the manifests, in
`data/supply/sp2/alternatives/`: `alt-sp2-v2-validation` (sweep, 58 files, manifest with hashes),
`alt-sp2-v2-report` (tables for the 131 sources), `alt-sp2-v2-maps-final` (48 maps;
`alt-sp2-v2-maps` is a first redraw with a known defect, keep or discard). Earlier runs
`alt-sp2-v1-*` are untouched (hashes in `D:\_BACKUPS\GeoINFRA\local_backup\preservacao-etapa-2-1.sha256`).

**Sample.** 24 of 131 sources, deterministic (seed 20260101; greedy balance, order-independent):
8 per tercile of distance to REPLAN, of annual central supply and of share of the reference path
on edges used by two or more references (position in the reference tree). Sectors (bearing from
REPLAN): 11 N, 11 W, 2 S, 0 E; the supply nodes are 47 N, 82 W, 2 S, 0 E, so the east is empty
by geography, not by sampling. Selection and marginals: `sample_selection.csv`, `sample_marginals.csv`.

**Design.** Scenario `S0_P_ibge`, one control at a time around the defaults (k = 4 is not swept:
generation is sequential, so k = 2 and 3 are prefixes of k = 4). 8 settings x 24 sources = 192 runs,
1111 s in total including six scenario trees and 48 maps, peak 0.59 GB, 5.2 s per source and setting.
Every run reached the 4 requested alternatives (24 of 24 in all 8 settings); 0 repeats; every path
connected, eligible and with recomputed cost equal to the stored cost; no search touched the
window border (the spatial window stays as it was).

| Setting | distinct extras | diversity vs reference (mean; min) | extra length | extra cost (mean; max) | default alts reproduced (>= 0.9) |
|---|---|---|---|---|---|
| default (penalty 3, radius 4, overlap 0.7) | 3.0 | 0.877; 0.445 | 5.2 % | 6.5 %; 19.6 % | - |
| radius 2 | 3.0 | 0.822; 0.304 | 3.5 % | 5.2 %; 20.6 % | 72 % |
| radius 6 | 3.0 | 0.920; 0.359 | 8.5 % | 9.7 %; 24.3 % | 61 % |
| penalty 2 | 3.0 | 0.869; 0.445 | 4.4 % | 5.8 %; 15.4 % | 93 % |
| penalty 5 | 3.0 | 0.877; 0.445 | 5.3 % | 6.7 %; 21.9 % | 100 % |
| max overlap 0.5 | 3.0 | 0.884; 0.521 | 5.8 % | 7.1 %; 30.6 % | 96 % |
| max overlap 0.9 | 3.0 | 0.855; 0.186 | 4.8 % | 6.3 %; 16.0 % | 97 % |
| exclusion (diagnostic) | 3.0 | 0.877; 0.445 | 5.3 % | 6.7 %; 21.9 % | 100 % |

**Reading.** (i) The corridor radius is the control that moves results: it trades diversity against
extra length and cost almost linearly and changes which corridors are produced (28-39 % of the default
alternatives are not reproduced). Nothing observed or technical fixes its value; it stays a hypothesis
and the choice is the project lead's, with this table as the evidence. (ii) Penalty is saturated from 3
(5 reproduces 3 exactly); 2 is slightly weaker. (iii) The overlap limit mostly moves the tails (lowest
diversity 0.19 at 0.9, highest extra cost 30.6 % at 0.5), not the means. (iv) Rank order of the sources
by extra cost is stable across settings (Spearman 0.90-0.997); by diversity it is stable for penalty and
overlap (0.70-0.998) and weaker for radius (0.60-0.67). (v) Values were not chosen by lowest cost.

**Methods.** `reference` stays as reference; `penalised` stays the main generator. `exclusion`
is kept as a diagnostic only: in the 24-source sweep all 72 of its alternatives follow a penalised
corridor (near-share >= 0.9 both ways), and in the 131-source base run 375 of 774 listed alternatives
are such repeats, 11 corridors in total are exclusion-only, and 4 sources disconnect. No code or result
was removed.

**Quality, 131 sources, base scenario (distinct, no repeats).** 3.05 extra alternatives per source
(2.96 from penalty); 1 source without any (N1170816, 10.7 km, anchor zones cover the path);
diversity 0.865 mean, 0.313 lowest; extra length 4.9 %, extra generalised cost 6.7 % mean and 55.3 %
at most (cap 60 %). A mean exposure of zero to indigenous or quilombola land is not an absence of
restriction: the layers available are incomplete (see the SP-1b limitations). Tables:
`quality_by_origin_131_base.csv`, `quality_summary_131_base.csv`, `executive_table_131_base.csv`
(seven columns: source, scenario, alternative, length, relative cost, diversity, exposed km summed over
strict protection, indigenous and quilombola layers, which may overlap; native forest, APA, urban,
crossings and provenance stay in the catalogues).

**Scenario differences (reference path of the 24 sources).** Cost of the base path under each graph,
above that graph's own optimum, mean (max): W1 8.2 % (20.0), W2 38.5 % (78.1), W3 8.0 % (18.1),
P/ANA 2.2 % (4.6), P/CPLA 7.1 % (11.3). Share of the new path within 8 cells of the base path:
W1 0.59, W2 0.65, W3 0.40, ANA 0.80, CPLA 0.78. W2 changes cost most; W3 changes geometry most;
the ANA drainage changes least. Costs are not comparable between graphs.

**Coverage.** Base scenario P/IBGE: alternatives for 131 sources (both methods), control sweep 24.
W1, W2, W3, P/ANA, P/CPLA: alternatives only for the 5-source prototype (penalty), reference paths
for the 24 sources of this stage; exclusion not run. `alt-sp2-v2-report/coverage_matrix.csv`.

**Expansion estimate** (measured 4.5-5.2 s per source; ~10 min per scenario for 131 sources with the
penalty method; peak 0.6 GB; the machine has 5.9 GB with 0.4-0.9 GB free, so scenarios run one at a
time). Proposed order, by effect on geometry or cost: (1) W3, W2 (~20 min); (2) W1, P/CPLA (~20 min);
(3) P/ANA (~10 min), penalty only, after the project lead fixes the corridor radius. Selected
parameter sets and justified drainage variants come from this table, not from all combinations.

**Limits.** The sweep is on one scenario and one sample; the 24-source sample does not cover the
east; the settings are hypotheses, not calibrated; no feasibility, capacity or money; SP2-P-008,
018, 019 are still absent. SVG files were checked structurally (XML, text inside the frame, no
overlapping labels: 0 of 48 flagged); there is no local browser, so the visual review remains with
the project lead.
