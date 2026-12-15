# Stage 2 architecture: generation and comparison of alternative routes

Status: design of 2026-12-15; steps 2.0 to 2.2 implemented as an exploratory prototype
on 2026-12-15 (section 10), local only, not committed. It follows from the
SP-2.5 matrix ([pilot-sp-sp2-5-matrix.md](../research/pilot-sp-sp2-5-matrix.md)) and
decision [ADR-0020](../decisions/ADR-0020-arquitetura-da-etapa-de-rotas-alternativas.md).
The multimodal stage (4) is **not** started and is not designed here beyond the
interface it will need.

## 1. Purpose and limits

The study does not look for a single route. Stage 2 should produce several
**exploratory** route alternatives under different parameter sets and scenarios (the
base case included), show which trunks and branches they share, and compare them on
stated metrics. It does not choose a route, size a pipeline, allocate flow, price
anything or declare feasibility.

Stages stay separate: 1 fixed network and required flow (done), **2 alternatives (this
document)**, 3 flow and capacity optimisation, 4 multimodal expansion, 5
techno-economic evaluation.

## 2. What the matrix allows

Blocking for stage 2: SP2-P-008 (coordinates of the 11 producers), 018 (land and
right-of-way status) and 019 (environmental and legal status of corridors). Refining
for stage 2: 014 (route length basis), 020 (reuse of OSBRA or GASBOL strips) and 030
(cost sharing of shared trunks).

| Can be done now, labelled exploratory | Cannot be claimed until the parameter exists |
|---|---|
| Generate alternatives from named methods on the 132 located facilities | That an alternative is feasible, permitted or preferred (018, 019) |
| Compare length, overlap, shared-trunk length, territorial exposure from SP-1b | Any ranking that includes the 11 unplaced producers (008) |
| Show how required flow concentrates on each alternative (SP-2.4 logic) | Capacity, delivery limits, sizing (011, 012, 013, 001) |
| Record parameter snapshots and reproduce runs | Cost, energy or any monetary comparison (015, 016) |

## 3. Components and interfaces

All components are generic and live in the common engine. Each pilot supplies
configuration only (inputs, scenario sets, thresholds, labels).

| Component | Role | Input | Output |
|---|---|---|---|
| Scenario set | Named parameter snapshots and constraint sets | `parameter_snapshots.json`, pilot configuration | `scenario_id` list; one `parameter_snapshot_id` each |
| Corridor graph builder | Builds one graph per scenario from recorded corridors of that scenario | network variants and SP-2.3 nodes | corridor graph with `network_id` on each edge |
| Generation method | Named, documented way to produce alternatives | corridor graph, scenario | route alternatives with method and reason |
| Route catalogue | Stores alternatives with the record of SP-2 section 6 | alternatives | `route_id` records, evidence state, "exploratory, not a route" |
| Comparator | Computes metrics between alternatives of the same scenario | catalogue, required flow | comparison tables |
| Report | Tables and text with limits | comparator output | local tables, published aggregates |

Rules inherited from SP-2: no connectivity from proximity; no merging of the recorded
trees; cycles only where two corridors of one scenario meet; one snapshot per graph;
immutable runs identified by a hash of inputs, code and settings (as in SP-2.4).

## 4. Generation methods (named, none by exhaustive enumeration)

1. **Parameter sweep:** the same graph solved under each weight or constraint set in
   the scenario set (as W1 against P was compared in SP-1b).
2. **Penalised re-solve:** after a path is found, its edges receive a stated
   penalty and the path is searched again, to expose the next distinct corridor.
3. **Corridor exclusion test:** a named segment or class of segments is removed to
   see where the path moves.

Each alternative carries the method, its settings and a written reason. A method that
needs a parameter marked `absent` in the register is not run.

## 5. Comparison metrics

Per alternative: physical length (grid basis, 014); overlap with the base case (shared
length and share of required flow on shared trunks); count of shared trunks and
branches; territorial exposure from SP-1b fields (counts only for caves); number of
entries into REPLAN; concentration of required flow (the SP-2.4 quantities). No metric
is monetary and none is a capacity.

## 6. Steps and exit criteria

| Step | Content | Parameter gate | Exit criterion |
|---|---|---|---|
| 2.0 | Contract: data model, catalogue schema, scenario set file, validation | none | schema and tests; no new data |
| 2.1 | Corridor graph per scenario from existing networks | none | cycles only inside one scenario; each edge keeps `network_id`; tests on toy graphs |
| 2.2 | Generation methods on the toy graphs, then the SP graph | none (exploratory) | each alternative has method, reason and snapshot; reproducible hash |
| 2.3 | Comparator and report | 014 refining | metrics reproduce SP-2.4 on the base case |
| 2.4 | Publication of aggregates | CPLA decision for derived tables | local/published split documented |
| 2.5 | Ranking or "preferred" status | 008, 018, 019 present | not allowed before these exist |

## 7. Interface prepared for later stages (not implemented)

- Stage 3 reads the catalogue and adds capacity and delivery constraints once 001,
  011 to 013 exist.
- Stage 4 will add a `mode` to each edge and explicit transfer nodes with their own
  cost, time, infrastructure and limits (SP-2 section 7). Stage 2 only keeps the
  catalogue free of assumptions that every edge is a pipeline: the record has a `mode`
  field fixed to `pipeline`.

## 8. Publication and data

Outputs derived from the CPLA/DataGEO layers stay local until redistribution is
authorised, as in `data/supply/sp2/README.md`. Aggregate figures may be published.

## 9. Open decisions for the project lead

1. Whether the catalogue is generic code in `src/geoinfra` (recommended, one engine
   for SP and ES) or pilot scripts first.
2. Which scenario sets define the base case and the sensitivities (the W1 and P
   snapshots are the only ones recorded).
3. Whether stage 2 starts before the P1 blocking parameters arrive (it can, with
   exploratory labels; ranking cannot).

## 10. Implementation record (2026-12-15, local, not committed)

Decisions taken by the project lead for this round: the engine is generic and lives in
`src/geoinfra/alternatives.py` (open decision 1 closed); the base scenario is the
configuration and parameter snapshot that produced `shared_ibge_P` (open decision 2: P
is `ps-32d224143f94`, W1 is `ps-5cddd9b5d7ae`, both read from
`data/supply/sp2/network/parameter_snapshots.json`; W2 and W3 get local ids and the central
register is not touched); generation starts before the P1 parameters arrive, with
exploratory labels (open decision 3).

**Graph.** One graph per scenario, never the merged trees. It is the implicit 8-neighbour
grid of 500 m cells (2.25 million cells) described by four per-direction step-cost arrays
(`geoinfra.exploratory.step_weights`); no node or edge object is built, so NetworkX is not
used. A graph is identified by `graph_id`, a hash of the parameter snapshot and drainage
source, the eligibility mask, the cost function, the data versions and the mode; these
components are also kept separately (`parameter_snapshot_id`, `eligibility_mask_id`,
`data_version_id`) in `scenario_graphs.csv`. The four SP-1b trees are only read, for
comparison. Reproduction check: every reference path of the base scenario uses only edges
of `union_ibge_P` (share 1.0; also 1.0 for W1, ANA and CPLA against their own unions).

**Methods.** The reference is the least-cost path, taken from one search from REPLAN
(`shortest_tree`), so all 131 supply nodes get it at once. Alternatives per source come from
windowed searches around the reference: `penalised` (cost of steps near a found path is
multiplied) and `exclusion` (those steps are removed). Both are iterative; a candidate is
accepted only if at most `max_overlap` of its length (outside the anchor zones at source and
REPLAN) lies within `overlap_radius` cells of a kept alternative and its cost does not exceed
`max_cost_ratio` times the reference, measured with the unpenalised weights. Rejected
near-duplicates are counted. Alternatives of the two methods that follow each other almost
exactly (near-share at least 0.9 both ways) are flagged `duplicate_of` and left out of the
executive table. Plain K-shortest-path enumeration (Yen) was not implemented: on an
8-neighbour grid its next simple paths are expected to differ from the first by single-cell
deviations (an expectation, not measured here).
The parameter sweep (method 1 of section 4) is the scenario set itself: each scenario is
its own graph and catalogue.

**Scenario set.** `S0_P_ibge` (base); parameter variants `S1_W1_ibge`, `S2_W2_ibge`,
`S3_W3_ibge` (same drainage source); drainage variants `S4_P_ana`, `S5_P_cpla` (same
parameters, different topology source); method variants are the second method inside S0.
The variation kinds are recorded and are not mixed.

**Memory.** Peak working set 0.61 to 0.64 GB for the whole process, including the SP-1b
arrays (free RAM at start 1.9 GB). Per source, the search runs on a window around the
reference (margin at least 30 cells or 30 % of the path span, doubled if a path touches the
window border; no run touched it).

**Not done:** ranking, preferred route, multimodal links, transfer costs, CAPEX/OPEX, UI
controls, publication of maps. The 11 unplaced producers get no branch.

Results and numbers: [pilot-sp-sp2.md](../research/pilot-sp-sp2.md), section 15.

### 10.1 Validation of the controls (stage 2.1, 2026-12-15)

Of the controls in `parameter_controls.csv`, the ones varied (`radius`, `penalty`, `max_overlap`;
`k` is a prefix; `overlap_radius`, `max_cost_ratio`, `anchor`, `duplicate_share` are fixed) were
swept one at a time on 24 stratified sources; results and the reading are in
[pilot-sp-sp2.md](../research/pilot-sp-sp2.md) section 16. Decisions that follow: `penalised`
is the main generator; `exclusion` is diagnostic only (it added no corridor in the sweep);
penalty above 3 has no effect; the corridor radius is the only control that changes results and its
value is an open decision (hypothesis, not calibrated); the spatial window is unchanged. New module
`geoinfra.alt_validation` holds the pure sampling, summary and stability functions. Expansion to the
131 sources in five scenarios is prepared (~10 min per scenario, penalty only) but not run.
