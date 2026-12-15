# São Paulo pilot — shared collection network (SP-1b)

Date: 2026-12-14. Rules:
[ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md).

**Exploratory results, not routes.** No path here is legally, environmentally or
technically viable by being computed, no corridor is preferred, and nothing is
sized. The network is not existing or approved infrastructure.

**Later round:** a third drainage layer (CPLA 2013) was run with the same
configuration; see the [closure report](pilot-sp-sp1b-closure.md) §1.

## Formulation

- **Nodes:** 152 source units with CO2 above zero (of 161) and the REPLAN point,
  on the 500 m grid with 8 neighbours.
- **Step cost** (km-equivalent): `d · (1 + mean(P_i, P_j)) + Σ k_x · e_x`
  ([units](pilot-sp-sp1b-weighting-proposal.md)). No co-location factor.
- **Objective:** activate the cheapest set of steps that connects every source
  to REPLAN, each counted once. Without capacities or flows this is the minimum
  Steiner tree.
- **Method:** heuristic (Takahashi–Matsuyama, minimum spanning tree of the
  chosen cells, pruning). **Not exact.** The guarantee is at most about twice the
  optimum; the real gap is unknown.
- **Comparison:** union of the independent least-cost paths (a shortest-path
  tree).
- **Reference P:** urban, water and slope `w = 1`; river, road, rail `k = 0.5`;
  APA is an alert and not priced. **W1** adds APA `w = 1`, as in the first
  round. All levels are sensitivity values, not calibrated weights.

## Union against shared network (P)

| | IBGE union | IBGE shared | ANA union | ANA shared |
|---|---|---|---|---|
| Unique length, km | 11,206 | 3,916 | 11,553 | 3,885 |
| Steps serving 2 or more sources, km | 4,310 | 2,824 | 4,966 | 2,809 |
| Steps serving one source, km | 6,896 | 1,092 | 6,587 | 1,076 |
| Serving 5 / 10 / 25 or more, km | 2,142 / 1,205 / 173 | 1,709 / 1,309 / 825 | 2,130 / 1,214 / 137 | 1,689 / 1,294 / 821 |
| Junctions | 144 | 60 | 147 | 63 |
| Segments shared / exclusive | 147 / 146 | 148 / 61 | 148 / 148 | 146 / 64 |
| Sources connected / disconnected | 152 / 0 | 152 / 0 | 152 / 0 | 152 / 0 |
| **Source path to REPLAN, median / maximum km** | 274 / 544 | **531 / 1,067** | 269 / 544 | **531 / 1,072** |
| Cost, km-eq (comparable within a drainage) | 14,061 | 5,003 | 14,038 | 4,806 |
| Steps meeting an IBGE / ANA line | 1,596 / 984 | 589 / 359 | 3,123 / 840 | 1,029 / 290 |
| Road / rail crossing steps | 1,420 / 67 | 529 / 42 | 1,420 / 61 | 523 / 40 |

"Trunk" has no physical definition without flows; the thresholds by number of
sources are reporting levels. No diagonal crossing without a node occurs.

W1 gives nearly the same shared network (3,917 km IBGE). Its union of paths,
10,418 km, reproduces cell for cell the alternative D of the first round: taking
the co-location factor out changes nothing where it was 1.

## Length against path length

The shared network halves neither cost nor risk for each source: it saves
construction length by making CO2 travel about twice as far. `path_weight` (λ)
trades one against the other (0 = heuristic above, 1 = shortest paths); no value
is preferred without flow data.
Table (tabela local: `network_tradeoff.csv`).

| λ (IBGE) | Unique km | Median path km | Maximum path km |
|---|---|---|---|
| 0 | 3,916 | 531 | 1,067 |
| 0.1 | 3,980 | 397 | 799 |
| 0.25 | 4,123 | 347 | 692 |
| 0.5 | 4,575 | 305 | 644 |
| 0.75 | 5,527 | 282 | 565 |
| 1 | 11,206 | 274 | 544 |

ANA behaves alike (λ = 0.1: 3,951 km, median 397 km).

## Territorial exposure (P, not in the cost)

| Category | IBGE union / shared, km | ANA union / shared, km |
|---|---|---|
| APA (alert) | 903 / 107 | 838 / 116 |
| Park, biological reserve, ecological station | 37.7 / 21.0 | 60.3 / 16.5 |
| RPPN | 3.2 / 2.0 | 2.5 / 0.3 |
| Other sustainable-use units | 3.9 / 0 | 6.1 / 0 |
| Indigenous land, any stage | 0 / 0 | 0 / 0 |
| Quilombola, any stage | 0 / 0 | 0 / 0 |
| Native forest classes | 785 / 303 | 899 / 319 |
| Savanna classes | 172 / 29 | 194 / 23 |
| Fluvial influence vegetation | 284 / 103 | 365 / 111 |

- **Common-mode exposure:** in the shared network, 131 of 152 sources (90 % of
  CO2) depend on stretches passing park-type cells, against 44 in the union,
  although the length is smaller.
- **By legal stage**
  (table (tabela local: `network_exposure_stage.csv`)): under
  W1 only 1.4 km of regularised indigenous land (IBGE union) and 0.1 km of
  decreed quilombola territory (ANA union).
- Cave records: units passing a record cell are 19 in the IBGE union and 0 in
  the shared network. Zero is not absence.

## Exclusion test (hypothesis, not an adopted block)

Removing every cell with park-type units, RPPN, indigenous or quilombola land
(except source cells) keeps all 152 sources connected and changes the shared
length from 3,916 to 3,919 km (IBGE) and 3,885 to 3,887 km (ANA). One or two
sources still touch such cells because their own cell has them.

## Sensitivity (shared network)

- 15 one-at-a-time changes (IBGE): 3,870 to 4,093 km; 87 to 100 % of the
  network within 5 km of the reference, 79 to 100 % within 2.5 km, 39 to 99 %
  in the same cells.
- 200 random draws (weights including APA, charges, slope form, drainage), 5th
  to 95th percentile: length 3,874 to 4,155 km; median path 459 to 585 km;
  park-type 7 to 59 km; indigenous 0 to 18.5 km; native forest 283 to 437 km.
- Cell level: of 94,906 cells used at least once, 182 are used in 90 % or more
  of draws and 79 % in less than 10 %.
- IBGE against ANA: 41 % same cells, 84 % within 2.5 km, 97 % within 5 km.
- Union against shared: 10 %, 35 %, 51 %.

Tables: `network_scenarios.csv` (tabela local: `network_scenarios.csv`),
`network_overlap.csv` (tabela local: `network_overlap.csv`),
`network_sensitivity.csv` (tabela local: `network_sensitivity.csv`),
`network_manifest.json` (tabela local: `network_manifest.json`).

## Map inspection (visual, 2026-12-14)

Local maps in `data/processed/pilot_sp/sp1b/maps_network/` (`map_sp1b.py`).
Seven maps were opened and looked at.

| Check | Result |
|---|---|
| Legend, scale bar, CRS note, state boundary | present; the domain and quilombola legend entries were corrected |
| Connectivity | every source drawn on the network; no isolated piece seen |
| Overlaps | reference pipelines are partly hidden under paths; the exposure map does not show which category lies under the black line |
| NoData | white outside the domain; inside, empty means "nothing mapped", not "no restriction" |
| Shape | the shared trunk winds through sources, matching the long paths; straight 45° and axis stretches come from the 8-neighbour grid |
| Source geometry | straight edges of southern protected areas exist in the CNUC polygons (axis-parallel sides of 10 to 20 km), so they are not a rasterisation artefact; not checked against the legal acts |

This is a working inspection, not a cartographic approval. The maps are not fit
for publication.

## Limitations

No flow, capacity, diameter, pressure, phasing, booster stations or cost in
money. Paths above 1,000 km have no engineering meaning. One delivery point; no
receiving facility demonstrated. Gross emissions without reference year. 500 m
cells; one crossing event of each type per step; watercourse width unknown.
Buffer zones, APP, land use, archaeology, mining, settlements and tenure are
missing ([gaps](pilot-sp-data-gaps.md)). No specialised legal review.
