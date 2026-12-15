# São Paulo pilot — first exploratory connection experiments (SP-1b)

Date: 2026-12-14. Authorised by
[ADR-0015](../decisions/ADR-0015-sp1b-exploratorio.md).

> **Historical round: these results use a co-location factor that was not
> validated** and was removed on 2026-12-14. Alternatives A, B and C depend on it
> or on an imposed trunk. Current results:
> [shared network](pilot-sp-sp1b-network.md).

**These paths are not routes.** They show how a least-cost model behaves under
arbitrary sensitivity values with several restrictions left out. They do not
indicate legal, environmental or engineering viability, no corridor is
preferred, and nothing here supports an investment decision.

## What was run

- 152 units with reported CO2 above zero (of 161) to one REPLAN point, on the
  500 m grid. Emissions are gross, without reference year; they only weight the
  exposure shares.
- Cost: [dimensional form](pilot-sp-sp1b-weighting-proposal.md), in km-eq.
- Alternatives:

| Alternative | Construction |
|---|---|
| A | trunk restricted to OSBRA reference cells, branches by least cost |
| B | the same with GASBOL |
| C | for each unit, the cheaper of A and B; no junction assumed |
| D | no imposed trunk |

- Reference scenario W1: every included factor `w = 1`, every crossing
  `k = 0.5`, `m = 1`, linear slope. W0 sets penalties and charges to zero; W2
  raises urban and APA to 4; W3 raises slope to 4 and crossings to 2; W4 sets
  `m = 0.5`.
- 15 one-at-a-time changes, and 200 random draws (seed 20261214) over weights,
  charges, multiplier, slope form and drainage source.

"Network km" is the union of the individual paths. It is **not** an optimised
network: no junction cost, flow, capacity, diameter or phasing is modelled.

## Reference scenario (W1)

| Drainage | Alternative | Network km | Median / maximum unit path km | River / road / rail crossing steps | km beside OSBRA / GASBOL |
|---|---|---|---|---|---|
| IBGE | A | 10,456 | 285 / 563 | 1,510 / 1,365 / 62 | 0.7 / 9.9 |
| IBGE | B | 10,378 | 284 / 562 | 1,519 / 1,350 / 65 | 10.4 / 4.3 |
| IBGE | C | 10,427 | 284 / 562 | 1,521 / 1,353 / 65 | 9.7 / 7.5 |
| IBGE | D | 10,418 | 282 / 559 | 1,521 / 1,357 / 62 | 11.5 / 6.4 |
| ANA | A | 10,598 | 280 / 556 | 760 / 1,324 / 54 | 1.2 / 16.6 |
| ANA | B | 10,718 | 279 / 555 | 777 / 1,357 / 58 | 19.0 / 8.3 |
| ANA | C | 10,810 | 279 / 555 | 776 / 1,353 / 58 | 17.6 / 11.9 |
| ANA | D | 10,723 | 277 / 552 | 768 / 1,333 / 57 | 16.2 / 12.0 |

A crossing step is a grid step that meets a mapped line, not an engineering
crossing.

## Main findings

1. **Without a co-location discount, the four alternatives are nearly the same.**
   At `m = 1` branches reach each trunk close to REPLAN: A runs 0.7 km beside
   OSBRA and B 4.3 km beside GASBOL.
2. **The identity of A and B comes from an arbitrary factor.** Under IBGE
   drainage, A runs 345 km beside OSBRA at `m = 0.75`; B runs 36 km beside
   GASBOL at `m = 0.75` and 557 km at `m = 0.5`. The multiplier implies no
   right-of-way, capacity or existing CO2 infrastructure, and no evidence
   supports any of its values.
3. **Cell-level paths are unstable; the broad pattern less so.** See below.
4. **Restrictions left out of the cost can absorb paths.** Raising APA and urban
   weights (W2) removes paths from APA cells and raises the length in park,
   biological reserve and ecological station cells from 56 to 71 km (D, IBGE),
   because those units are not priced.
5. **Crossing results depend on the drainage source** (about 1,520 river steps
   with IBGE, 770 with ANA).

## Dependence on the chosen values

Alternative D, IBGE W1 against each variant: mean share of each network lying
within a tolerance of the other
(table (tabela local: `experiment_overlap.csv`); reproduce
with `python scripts/measure_sp1b_overlap.py`).

| Variant | Same cell | 2.5 km | 5 km |
|---|---|---|---|
| W0 (distance only) | 6 % | 50 % | 69 % |
| W2 / W3 | 72 % / 40 % | 87 % / 71 % | 93 % / 84 % |
| One factor at 0 or 4 | 38–92 % | 75–95 % | 84–96 % |
| One crossing charge at 0 or 2 | 28–94 % | 68–96 % | 82–98 % |
| Slope classes instead of linear | 42 % | 84 % | 93 % |
| ANA instead of IBGE | 29 % | 72 % | 87 % |

The tolerances are reporting aids, not buffers. The network is dense, so some
overlap at 5 km would occur by chance; these shares are not evidence that a
corridor is robust.

Across the 200 draws of D, of 303,611 cells used at least once, 204 were used in
90 % or more and 252,123 (83 %) in less than 10 %. Network length ranged from
9,310 to 11,390 km (5th to 95th percentile), most associated with the river and
road charges (rank correlation −0.60 and −0.43): charges make paths merge.

W0 gives a much longer union (about 20,400 km) although unit paths are shorter:
on a grid, many paths have equal length and they do not merge. Do not compare
its union length or covered areas with the other scenarios.

## Territorial exposure

W1, alternative D. Exposure is **not** in the cost. "Units" counts paths passing
a 500 m cell that contains any of the category, which is not proof that the path
crosses the feature. Length is weighted by the cell cover share.

| Category | IBGE: km / units / CO2 share | ANA: km / units / CO2 share |
|---|---|---|
| Park, biological reserve, ecological station | 55.6 / 32 / 24 % | 78.0 / 43 / 31 % |
| RPPN | 3.3 / 11 / 10 % | 1.1 / 9 / 6 % |
| Natural monument, wildlife refuge | 0 / 0 / 0 % | 0 / 0 / 0 % |
| Other sustainable-use unit | 3.9 / 1 / 1 % | 6.1 / 19 / 17 % |
| Indigenous land (either source) | 1.4 / 1 / <1 % | 0 / 0 / 0 % |
| Quilombola territory | <0.1 / 2 / <1 % | 0.1 / 2 / <1 % |
| Native forest classes | 761 / 152 / 100 % | 878 / 152 / 100 % |
| Savanna classes | 179 / 127 / 90 % | 166 / 129 / 90 % |
| Fluvial influence vegetation | 266 / 152 / 100 % | 333 / 152 / 100 % |

Across the draws, length in park-type cells ranged from about 19 to 78 km,
indigenous land from 0 to 1.2 km, quilombola from 0 to 0.3 km and native forest
from about 620 to 980 km.

Cave records and geological sites are reported only as counts of units: none in
W1; up to 35 (caves) and 1 (sites) in other runs. A zero does not mean absence:
both sources are incomplete and archaeology has no data.

## Hypotheses, gaps and undecided restrictions

**Hypotheses:** every unit connects; one delivery point; factors add linearly;
crossing charge independent of width; no junction in C.

**In the cost:** APA, urban areas, water bodies, mean slope, river, road and
railway crossings, OSBRA/GASBOL multiplier (A, B), state boundary.

**Undecided, exposure only:** SP01–SP03, SP05, SP07, SP08, SP10, SP19, SP20.
**Not treated at all:** surroundings of indigenous and quilombola lands (SP09),
drainage hierarchy (SP18), co-location with roads and railways (SP27).
**Warnings not used:** SP11, SP21 (counted), SP22, SP24.
**No data:** buffer zones, archaeology, regional geotechnics and flooding,
agricultural land use, mining, settlements, APP, land tenure and easements
(SP06, SP12, SP25, SP29–SP33).

**Acceptance criteria not met:** items 2, 4 and 10 of the
[acceptance document](pilot-sp-sp1b-acceptance.md). Licences of the DataGEO-SP
layers are not established; no path geometry or map is published.

## Outputs

| File | Content |
|---|---|
| `experiment_scenarios.csv` (tabela local: `experiment_scenarios.csv`) | scenarios and one-at-a-time changes |
| `experiment_draws.csv` (tabela local: `experiment_draws.csv`) | 200 draws, A, B and D |
| `experiment_sensitivity.csv` (tabela local: `experiment_sensitivity.csv`) | ranges and rank correlations |
| `experiment_units_W1.csv` (tabela local: `experiment_units_W1.csv`) | per unit: length, cost, exposure flags |
| `experiment_manifest.json` (tabela local: `experiment_manifest.json`) | seed, levels, input hashes |

Reproduce with `python scripts/compare_sp1b_drainage.py` and then
`python scripts/run_sp1b_experiments.py` (about one hour). Check maps and network
cells stay in `data/processed/pilot_sp/sp1b/` (local).

## Next technical decisions

1. Legal treatment (block, penalty or flag) of the undecided rows, with status
   filters for indigenous and quilombola layers.
2. Drainage: validate a matching rule, or keep both variants.
3. Co-location: find evidence for a value, or drop `m` and keep OSBRA and GASBOL
   as map references only.
4. Replace the union of individual paths with a network construction that
   represents shared trunks, junctions and flows.
5. Choose the data gaps to close first (APP, buffer zones, archaeology, land use).
