# São Paulo pilot — SP-1b preparatory diagnostics (2026-12-14)

One criterion at a time. **No weights, no combined surface, no cost, no route.**
Reproduce with `python scripts/diagnose_sp1b.py` (needs the local SP-1A arrays).
Tables: [`data/networks/pilot_sp/sp1b/`](../../data/networks/pilot_sp/sp1b/);
check maps stay local in `data/processed/pilot_sp/sp1b/maps/` because some
source terms are unclear.

## Array validation

40 arrays: digest, shape, NoData outside the domain only and value range all
pass. Domain (SP34): 992,426 cells, 248,106.5 km².

## Exploratory criteria

| Row | Indicator | Result | Limit |
|---|---|---|---|
| SP04 | APA cover | 29,817 km² (12.0 %); touched cells are mostly fully covered | zoning not read |
| SP13 | dense urban | 7,557 km² (3.0 %); median cover in touched cells 0.52 | no safety distance |
| SP14 | sparse urban | 1,776 km² (0.72 %); median 0.16 | small fragments |
| SP15 | vacant lots | 279 km² (0.11 %); median 0.20 | small fragments |
| SP16 | water bodies | 5,460 km² (2.2 %) | no depth; not an exclusion |
| SP17 | drainage | present in 304,566 cells (30.7 %) | presence is not a crossing count |
| SP23 | mean slope | median 5.7 %, P90 17.8 %, P99 38.7 %; 8.1 % of cells at 20 % or more | 500 m mean; no legal class |
| SP26 | road / rail | 15.6 % / 1.1 % of cells | cartographic lines |
| SP28 | OSBRA / GASBOL | 333 km and 545 km inside the state; 0.25 km apart at the closest | schematic traces; no right-of-way or capacity |

Crossings along the published traces (distinct intersection points; they
describe the drawing, not a surveyed pipeline):

| Trace | Watercourses | Roads | Railways (per 100 km) |
|---|---|---|---|
| OSBRA | 67 (20.1) | 74 (22.2) | 5 (1.5) |
| GASBOL | 146 (26.8) | 125 (22.9) | 4 (0.7) |

Share of the state within 10 km of a trace: OSBRA 2.7 %, GASBOL 4.4 %. These
distances are descriptive, not buffers.

## Warnings only

| Row | Result | Why only a warning |
|---|---|---|
| SP11 | 15 cells with a geological or palaeontological point | not archaeology; no positions mapped |
| SP21 | 6,037 km², spread in 156,816 cells | vegetation proxy, not flood mapping |
| SP22 | 403 km² | mostly coastal; legal reading open |
| SP24 | 7.4 km² in 307 cells | local mapping, mostly urban |

## Interactions and inconsistencies

- SP21 co-occurs with drainage in 61 % of its cells: penalising both would count
  streams twice.
- Water bodies with drainage: 47 % of water cells. Dense urban with roads: 37 %.
- IBGE water and the vegetation inventory overlap in 1,328 cells; water and
  urban in 124; urban classes among themselves in 1. Small, but not exclusive
  classes.
- Drainage sources differ strongly: IBGE only 212,295 cells, both 92,271, ANA
  only 16,783 (different scales). The crossing source must be chosen.
- Indigenous lands (SP07, not authorised): DataGEO-SP only 1,561 cells, both
  2,101, IBGE only 24.

Co-occurrence is at cell level and is not shared area.

## Drainage: IBGE and ANA

Reproduce with `python scripts/compare_sp1b_drainage.py` and
`python scripts/compare_sp1b_coverage.py`; tables:
`drainage_comparison.csv` (tabela local: `drainage_comparison.csv`),
`drainage_coverage.csv` (tabela local: `drainage_coverage.csv`).

### Products

| | IBGE BC250, drainage reaches | ANA BHO 2017 50K |
|---|---|---|
| Date | 2023 | 2017 base, version of 2018-06-22 |
| Scale | 1:250,000 | derived from the multiscale base, denominator 1,000,000 |
| Selection | mapped reaches | only courses with catchment of 50 km² or more |
| Purpose | general continuous cartography | water-resources management, ottocoded flow topology |
| Publisher note | — | marked outdated, replaced by BHAE |
| Terms | open federal data; no product-specific licence located | "access to the data is free" |

ANA facts: [official metadata record](https://metadados.snirh.gov.br/geonetwork/srv/api/records/4fd91f0d-f34f-4fca-a961-c2dcb3e0446e),
read on 2026-12-14. The IBGE technical document for BC250 2023 could not be
downloaded in this review; its row rests on the layer register. "50K" is the
catchment threshold, not a 1:50,000 scale.

### Comparison

| Aspect | IBGE | ANA |
|---|---|---|
| Features read | 85,243 | 5,701 (complete against the service ID list) |
| Mean feature length (segmentation) | 3.3 km | 18.1 km |
| Length inside the state / density | 130,004 km / 0.52 km per km² | 47,455 km / 0.19 km per km² |
| Cells on a line, per 50 km tile (min–median–max, 97 tiles) | 30 – 55 – 77 % | 14 – 21 – 26 % |
| Hierarchy and names | none; name in 45,395; no width | Strahler order (35 reaches without); river name in 5,143 |
| Coincident (within 100 m of the other) | 26.7 % | 74.6 % |
| Divergent (100 to 500 m) | 13.1 % | 21.5 % |
| Exclusive (farther than 500 m) | 60.2 % | 3.9 % |
| Crossings on the OSBRA / GASBOL trace | 67 / 146 | 27 / 49 |
| Grid steps with a crossing | 738,783 | 260,651 (202,943 shared) |

ANA orders 5 to 7 match IBGE lines less (75 % to 37 % within 250 m) because 80 %
to 88 % of their length lies on IBGE water-body cells: IBGE maps large rivers and
reservoirs as polygons. With IBGE lines such a river adds no crossing charge and
is priced only through water cover.

### Decision ([ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md))

The sources are not merged and every result names its variant. For **detecting
crossings**, IBGE is the main source: finer scale and no catchment threshold,
which leaves out of ANA streams that a line would still cross. ANA stays as a
sensitivity variant and as the only hierarchy. This does not validate either
source for design; BHAE and APP hydrography remain to be assessed.
