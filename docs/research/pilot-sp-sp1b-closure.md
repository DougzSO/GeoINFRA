# SP-1b closure: additional data, three drainages and diagnostics (2026-12-14)

Exploratory results. Nothing here is a route, an approved corridor, an
engineering solution or a recommended investment. No weight, legal state or
block changed. Nothing derived from these layers is published.

Inputs: [acquisition](pilot-sp-sp1b-acquisition.md). Previous network results:
[network report](pilot-sp-sp1b-network.md). Tables are in
[data/networks/pilot_sp/sp1b](../../data/networks/pilot_sp/sp1b/README.md).

## 1. Drainage: three variants

Sources are not merged: no documented harmonisation rule exists.

| Measure | IBGE BC250 | ANA 2013 | CPLA 2013 |
|---|---|---|---|
| Line features | 85,243 | 5,701 | 465,087 |
| Length in the state (km) | 130,004 | 47,455 | 287,864 |
| Density (km/km²) | 0.524 | 0.191 | 1.16 |
| Mean part length (km) | 3.32 | 18.13 | 0.619 |
| Parts shorter than 10 m | 26 | 0 | 512 |
| Groups connected by a shared vertex | 438 | 78 | 3,403 |
| Length in the largest group | 50.9% | 51.2% | 35.3% |
| Share of cells on a line, median 50 km tile | 55.4% | 20.7% | 80.6% |
| Grid steps with a crossing | 738,783 | 260,651 | 1,371,677 |

Share of one layer's length within 250 m of another: IBGE near CPLA 96.5%,
ANA near CPLA 94.1%, CPLA near IBGE 59.1%, CPLA near ANA 21.7%, IBGE near ANA
33.9%, ANA near IBGE 88.9%. CPLA largely contains the other two and adds many
short headwater segments.

Longer is not better. CPLA has one attribute (a feature identifier): no width,
order or regime. Its groups are more fragmented, its stated scale is unconfirmed
and its definition of a watercourse is not documented.

### Effect on the network (policy P, all 152 sources connected)

| Drainage | Method | Built km | Median source path km | P90 km | Max km | Junctions | Shared km |
|---|---|---|---|---|---|---|---|
| IBGE | union | 11,206 | 274 | 469 | 544 | 144 | 4,310 |
| IBGE | shared | 3,916 | 531 | 873 | 1,067 | 60 | 2,824 |
| IBGE | λ = 0.1 | 3,980 | 397 | 682 | 799 | 67 | 2,761 |
| ANA | union | 11,553 | 269 | 464 | — | 147 | — |
| ANA | shared | 3,885 | 531 | 868 | — | 63 | — |
| ANA | λ = 0.1 | 3,951 | 397 | 652 | — | 68 | — |
| CPLA | union | 10,981 | 276 | 482 | 552 | 144 | 4,622 |
| CPLA | shared | 3,967 | 537 | 862 | 1,068 | 68 | 2,864 |
| CPLA | λ = 0.1 | 4,041 | 405 | 698 | 823 | 70 | 2,901 |

Full columns: `drainage3_network.csv`. Totals barely move (CPLA shared network
about 1.3% longer than IBGE) while geometry does: the same cells are shared in
39–41% of cases between pairs with IBGE, rising to 83–84% within 2.5 km and
94–97% within 5 km (`drainage3_overlap.csv`). Crossing counts depend strongly on
the layer used to count them: the IBGE shared network has 589 steps crossing an
IBGE line, 359 an ANA line and 1,491 a CPLA line; the CPLA shared network has
742, 341 and 673.

Sensitivity with CPLA, one parameter at a time: built length 3,870–4,174 km,
median source path 512–593 km. Removing the candidate blocks as a test keeps all
sources connected (shared 3,967.5 → 3,969.9 km; union 10,981 → 11,065 km).

### Build length against source travel distance (CPLA, `drainage3_tradeoff.csv`)

| λ | Built km | Median km | P90 km | Max km |
|---|---|---|---|---|
| 0 | 3,968 | 537 | 862 | 1,068 |
| 0.1 | 4,041 | 405 | 698 | 823 |
| 0.25 | 4,159 | 340 | 599 | 690 |
| 0.5 | 4,598 | 312 | 545 | 657 |
| 0.75 | 5,470 | 284 | 517 | 588 |
| 1 | 10,981 | 276 | 482 | 552 |

λ = 0.1 stays a compromise variant, not an adopted solution. Choosing λ needs
flows and capacities, which do not exist yet.

### Recommendation

**Keep the three layers as sensitivity alternatives.** The evidence does not
show that any of them is more accurate. IBGE BC250 stays the working reference
because it is the one used so far and has a stated scale and terms; this is
continuity, not a claim of precision
([ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md) §4).
Choosing a main layer needs a check against imagery or a layer with width and a
documented scale.

## 2. Land cover (IBGE 2020, diagnostic only)

Cells of about 1 km on an IBGE Albers lattice, one dominant class each. They
were not resampled as 500 m information and are not in the cost function.
Share of shared-network length:

| Class | IBGE | ANA | CPLA |
|---|---|---|---|
| Agriculture | 72.6% | 73.6% | 75.0% |
| Mosaic in forest area | 10.9% | 11.9% | 10.5% |
| Managed pasture | 7.9% | 6.9% | 6.2% |
| Forest vegetation | 2.4% | 2.5% | 2.8% |
| Silviculture | 1.9% | 1.4% | 1.4% |
| Artificial area | 1.5% | 1.4% | 1.5% |
| Other (grassland classes, water) | 2.9% | 2.3% | 2.6% |

Where the resolution prevents a reliable reading: 11.7–12.9% of the length is in
mixed mosaic classes and about half (48.8–50.2%, some 1,930–1,960 km) is in a
cell next to a different class. All methods: `landcover_exposure.csv`.

Comparison with the vegetation inventory already in the grid (500 m cell
centres): where the inventory has more than half forest, IBGE gives forest in
64.5%, forest mosaic in 20.0% and agriculture in 6.2%; where it has none, IBGE
gives forest in 0.8%, forest mosaic in 12.9% and agriculture in 56.5%
(`landcover_vegetation_agreement.csv`). The two sources differ in method and
date; neither validates the other.

## 3. Caves (counts only)

No position, name or identifier is in the repository.

| Measure | DataGEO | CANIE |
|---|---|---|
| Records in the state | 689 | 861 |
| Matched in the other source within 10 m | 565 | 578 |
| Within 100 m | 635 | 662 |
| Within 500 m | 674 | 735 |
| Only in this source beyond 500 m | 15 | 126 |
| Records at a repeated position | 6 | 1 |
| With another record within 100 m | 265 | 377 |

Status differs in vocabulary: DataGEO has 648 "Não Validado", 31 "Validação
Preliminar" and 10 "Validado"; CANIE has levels 1 (829), 2 (27) and 3 (5),
whose meaning was not verified. In CANIE, 687 of 861 records have six or more
coordinate decimals and 16 have three or fewer; decimals do not measure field
accuracy. Neither source gives a relevance class or an influence area. The
difference of 172 records cannot be split between new occurrences, versions,
coverage and query criteria with what was acquired.

Exposure: only the IBGE union has network cells with a cave record (2, in both
sources); every other variant has none. No buffer was applied, so this does not
show that the networks are clear of influence areas. Blocks and weights are
unchanged.

## 4. APP and buffer zones

- **APP: still not measurable.** CPLA brings no width, order or regime. A
  drainage axis is not an APP limit, and Law 12,651 ties the width to the
  watercourse width. No definitive APP is drawn.
- **Buffer zones: gap.** No vector layer was found in the DataGEO, ICMBio or
  IBGE catalogues. No generic buffer was created.
- Vassununga: search results indicate a plan approved by
  [Resolução SIMA 004/20](https://semil.sp.gov.br/legislacao/2022/07/resolucao-sima-004-20/),
  and a
  [Fundação Florestal plan page](https://fflorestal.sp.gov.br/planos-de-manejo/planos-de-manejo-planos-concluidos/plano-de-manejo-pe-vassununga/)
  lists buffer-zone maps. A
  [draft resolution](https://sigam.ambiente.sp.gov.br/sigam3/Repositorio/511/Documentos/Minuta_Resolucao_PEV_CTBio%2031.10.19.pdf)
  says the files are on DataGEO; none was found. The final text and polygon
  were **not verified**. The other units were not verified: the Fundação
  Florestal site refused automated access.

Protected units crossed by the shared network (`protected_units_crossed.csv`,
CNUC 2025_08), IBGE: Cantareira 5.5 km, Aguapeí 3.9, Fazenda do Carmo 3.6,
Porto Ferreira 3.5, RPPN Vista Bonita 2.0, Alberto Löfgren 1.7, Cabeceiras do
Aricanduva 1.7, Vassununga 1.1. CPLA adds EE Jataí (2.7) and EE Itapeti (0.7)
and does not cross Vassununga. These are intersections, not legal findings.

## 5. Restriction policy

[ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md) stands: legal
prohibition only when confirmed, conservative planning set-back and conditional
alert otherwise. Intersection alone creates no block; APA has no generic block;
open legal questions stay conditional.

## 6. Maps

Six local maps were generated (not versioned, not published): drainage sources,
shared network by drainage, length/distance trade-off, land cover, cave counts
by 25 km tile and protected areas over the network. They were opened and
inspected. Known limits: at state scale CPLA and IBGE drainage are hard to tell
apart; small divergences between the three networks are barely visible; small
conservation units barely show. This is not a cartographic approval.

## 7. Terms of the acquired layers

| Layers | Class |
|---|---|
| CPLA and ANA drainage (DataGEO) | public consultation, no redistribution licence located; internal use |
| IBGE BC250 and land cover | open-data declaration, attribution required, no named licence |
| ICMBio CANIE caves | source page allows reuse with citation; open-data plan 2021-2023 says confidential; restricted until CECAV confirms |

A note from SEMIL about the 2017 base is evidence of public consultation, not a
redistribution licence. Sources and the data states are in the
[acquisition report](pilot-sp-sp1b-acquisition.md). No layer is content
validated or released for redistribution by the project.

## 7.1 Remaining gaps

| Gap | State |
|---|---|
| MapBiomas | GeoTIFF access not available in the mode consulted |
| FBDS | not acquired; licence not clarified |
| IPHAN | service consulted was unavailable |
| Buffer zones | no general vector layer; management plans to be read one by one |
| APP | no adequate river width |
| Capturable flows | not characterised |
| Pipeline engineering | no capacity, diameter, pressure or sizing parameters |

## 8. Transition to SP-1c

SP-1b cannot close these; SP-1c needs a decision or an input for each.

| Needed | Why | State |
|---|---|---|
| Purpose of SP-1c | sets which of the rows below are blocking | to be written by the owner |
| Flows per source, with basis, unit and year | λ, capacity and diameter depend on it | emissions basis pending (SP-2) |
| Criterion between built length and travel distance | picks λ or replaces it | depends on flows |
| Legal reading of candidate blocks and alerts | turns conditional alerts into states | not reviewed |
| APP width or a documented substitute | crossings and riparian areas | no source |
| Buffer zones of priority units | exclusion or conditioning | gap; manual retrieval of plans |
| Drainage check (imagery or surveyed base) | choose a main layer | not done |
| Archaeology (IPHAN) | heritage screening | not acquired |
| Licence position of DataGEO-SP and CANIE | before publishing anything derived | open |

Cost work (SP-3) starts only with qualified parameters; none is assumed.

## Update from SP-2.3 (2026-12-15)

The three local network files hold 29 recorded arrays, 23 of them distinct edge sets;
they are catalogued, with roles, parameter snapshots and hashes, in
`data/supply/sp2/network/network_registry.csv` and described in
[pilot-sp-sp2.md](pilot-sp-sp2.md) section 5. No SP-1b file or result was changed. The
alternatives A to C of the first round are not trees (C) or differ from the union in 3
to 9 % of edges, and stay historical.
