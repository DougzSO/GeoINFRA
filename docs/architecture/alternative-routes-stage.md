# Stage 2 architecture: generation and comparison of alternative routes

Status: design, 2026-12-15. Nothing here is implemented. It follows from the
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
