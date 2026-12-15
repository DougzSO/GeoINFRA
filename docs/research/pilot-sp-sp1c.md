# SP-1c — CO₂ supply qualification and SP-2 preparation (2026-12-14)

Boundary: **sources → REPLAN**. No storage, consumer or destination after REPLAN
was selected. No optimisation, flow or cost was computed. SP-1b results are
unchanged. Data: [data/supply/sp1c/](../../data/supply/sp1c/README.md).

## Summary

- Observed ethanol production in São Paulo, 2021-2025 (ANP): **11.9 to 13.7
  million m³/y**. This is ethanol, not CO₂.
- Theoretical gross fermentation CO₂ of that production: **8.8 to 10.1 Mt/y**
  (class B, state total).
- Potential supply: **7.4 / 8.9 / 10.1 Mt/y** (low, central, high), before
  capture availability and conditioning losses, which are unknown.
- Per installation (class C): the state total split by authorised hydrated
  capacity, in 143 installations; 29 have no estimate (class D).
- The published inventory value of 21.3 Mt/y was withdrawn from the portal: it
  **adds anhydrous to hydrated capacity**, counting part of the same ethanol
  twice.
- Cogeneration stays outside the base case.
- No public evidence of CO₂ receiving capacity at REPLAN.

## 1. Source inventory

172 installations: 161 from the inventory and 11 authorised by ANP that are not
in it. By process: 163 ethanol, 5 biodiesel, 3 biomethane, 1 other. Stable id,
name, municipality, coordinates, capacities and match are in `facilities.csv`.

| Match between inventory and ANP | Installations |
|---|---|
| municipality and capacity | 133 |
| capacity only | 4 |
| municipality only | 3 |
| inventory not matched (ambiguity stays unmatched) | 21 |
| ANP only, without coordinates | 11 |

Findings:

- 138 of 146 inventory capacity pairs equal ANP authorisations of 2021-2022, so
  the inventory capacities date from about 2022.
- Four records share the COFCO name with distinct capacities (separated by CNPJ);
  two records (Rio Pardo, Avaré) share identical coordinates; Cocal biomethane is
  0.26 km from the Cocal Narandiba mill. They were flagged, not merged.
- ANP lists some plants twice during transfers between companies; the
  superseded registration is dropped.

## 2. Emissions coverage

| Published value (inventory) | Installations | kt CO₂/y | Class | Note |
|---|---|---|---|---|
| fermentation | 146 | 21,318 | C | 127.09 t per m³/d of anhydrous + hydrated capacity |
| cogeneration | 134 | 7,819 | D | 1.443 t per installed kW; method not documented |
| other (biomethane) | 3 | 26 | D | total only |

The two factors were reconstructed from the data; the inventory does not state
an emission year. These published values are kept for provenance and are not
used.

**Double counting.** ANP Resolution 987/2025, art. 7 §2
([copy](https://www.legisweb.com.br/legislacao/?id=482161)), states that when
anhydrous ethanol is made from hydrated ethanol, the monthly total of both may
not exceed the authorised hydrated capacity. In October 2026 the SP totals were
59,885 m³/d (anhydrous) and 110,775 m³/d (hydrated).

## 3. Supply method and scenarios

### Theoretical gross CO₂

`C6H12O6 → 2 C2H5OH + 2 CO2`, so 0.9553 t of CO₂ per t of ethanol. The mass per
volume follows the ANP fuel specification (Resolution 907/2022, limits read in
[secondary sources](https://www.lex.com.br/resolucao-anp-no-907-de-18-de-novembro-de-2022/)):

| Product | t ethanol per m³ | t CO₂ per m³ |
|---|---|---|
| anhydrous | 0.786 (791.5 kg/m³, 99.3% by mass) | 0.751 |
| hydrated | 0.756 (808.2 kg/m³, 93.55% by mass) | 0.722 |

The anhydrous factor agrees with the [NETL](https://www.osti.gov/servlets/purl/1480985/)
value of 0.756. The relation does not depend on fermentation yield. CO₂ from
other steps and from cogeneration is not included.

| Year | Anhydrous m³ | Hydrated m³ | Gross CO₂ kt | Days at hydrated capacity |
|---|---|---|---|---|
| 2021 | 5,350,208 | 6,775,292 | 8,911 | 110.1 |
| 2022 | 5,556,317 | 6,397,278 | 8,792 | 108.5 |
| 2023 | 6,107,030 | 7,629,710 | 10,096 | 126.5 |
| 2024 | 5,465,527 | 8,245,722 | 10,059 | 126.4 |
| 2025 | 5,049,170 | 6,882,358 | 8,762 | 109.3 |

### Annual scenarios

| Scenario | Gross kt | Capture | Potential supply kt | Located plants | Not located |
|---|---|---|---|---|---|
| low (lowest year) | 8,762 | 0.85 | 7,448 | 7,082 | 366 |
| central (mean) | 9,324 | 0.95 | 8,858 | 8,422 | 435 |
| high (highest year) | 10,096 | 1.00 | 10,096 | 9,600 | 496 |

Capture range: [IPCC SRCCS](https://www.ipcc.ch/site/assets/uploads/2018/03/srccs_summaryforpolicymakers-1.pdf)
for capture units in general; 1.00 follows NETL. Availability and conditioning
have no basis and are **not applied**, so potential supply is a ceiling and not
available or transportable CO₂. The earlier high scenario (14.2 Mt) was
withdrawn: it exceeded every observed year.

### Allocation per installation

`Q_i = state total × h_i / Σh`

- `h_i`, **effective capacity**: authorised hydrated ethanol capacity (m³/d,
  ANP, 12/2025), used as the proxy for distillation capacity. Anhydrous capacity
  is not added. Five producers have more anhydrous than hydrated capacity
  (flagged); dehydrating purchased ethanol produces no fermentation CO₂.
- `Σh` = 109,450 m³/d, all 143 São Paulo producers of that month, with no
  duplicate registration. Shares add to 1, so no production is created.
- Numerator and denominator are the whole state: production of 2021-2025 and the
  12/2025 capacity list. Plants that opened or closed in the period are not
  represented.
- Uniform utilisation is a hypothesis with no per-plant evidence. Uncertainty
  per plant is not quantified.

| Group | Installations | With estimate | Low kt | Central kt | High kt |
|---|---|---|---|---|---|
| inventory, matched to ANP | 140 | 132 | 7,082 | 8,422 | 9,600 |
| inventory, not matched | 21 | 0 | 0 | 0 | 0 |
| ANP only, not located | 11 | 11 | 366 | 435 | 496 |
| **total** | **172** | **143** | **7,448** | **8,858** | **10,096** |

The 29 class D records: 20 ethanol, 5 biodiesel, 3 biomethane, 1 other. Five of
them had only an inventory capacity; estimating them too would count the same
plants as the ANP-only producers.

Central scenario: median 49 kt/y; 17 installations at or above 100 kt/y; the ten
largest hold 17% and the thirty largest 40%.

### July: seasonal scenario (separate)

State production concentrates from April to November. July is a seasonal scenario of
higher potential supply, about 1.87 times the annual mean monthly supply (the
five-year state profile). The July value in kt/month is an estimated monthly supply;
the value in t/d is the equivalent mean daily rate of that month, not a measured
daily peak. `sp2_supply.csv` gives the central rate in t/d (column
`july_peak_central_t_per_d`, a historical name: the value is a monthly mean). The same
state share is applied to every plant because individual monthly profiles are not
available, so it is not a forecast for any plant. It is a test of capacity, not an
annual quantity and not a design capacity.

### Cogeneration

Outside the base case. A later independent stream needs its own source, year,
method and factors.

## 4. Quality and provenance

See `quality_matrix.csv`. No installation has class A or B. Class B exists only
for the state total. Class C is every per-plant estimate.

## 5. REPLAN

Details in `replan.csv`.

- **Documented:** location of the refinery; a CCS hub in the Paraná Basin under
  study by Petrobras that could serve Replan
  ([Eixos, 27/10/2025](https://eixos.com.br/empresas/petrobras-estuda-hub-de-armazenamento-de-carbono-na-bacia-do-parana/));
  Paulínia on the Logum ethanol network
  ([6-K, November 2026](https://www.sec.gov/Archives/edgar/data/0001119639/000129281426005388/pbr20261123_6k4.htm)).
- **Not found:** CO₂ receiving, conditioning, compression or storage capacity.
- **Not read:** Business Plan 2026-2030.

REPLAN is a **geographic reference destination**. It is not geological storage,
and proximity is not capacity. Results on it must not be presented as
operational flow.

### To extend the boundary (no destination selected)

| Need | For utilisation | For geological storage |
|---|---|---|
| demand or injection capacity (t/y and t/h) | yes | yes |
| CO₂ specification (purity, water, contaminants) | yes | yes |
| delivery pressure and temperature | yes | yes |
| time profile against the harvest; buffer storage | yes | yes |
| site and tie-in coordinates | yes | yes |
| reservoir characterisation, containment, monitoring | — | yes |
| regulatory title and liability | yes | yes |

## 6. Management plans

**PE Vassununga.** Plan approved by
[Resolução SIMA 04 of 27/01/2020](https://smastr16.blob.core.windows.net/legislacao/sites/262/2022/07/2020resolucao_sima_004_2020.pdf):

- park of 2,069.23 ha; zoning and buffer zone at 1:50,000; art. 2 says the
  digital files are on DataGEO;
- four internal zones; buffer zone in three sectors (annex II);
- item XXI: public-utility works for sanitation, transport, telecommunications
  and energy may be licensed only after showing that there is no locational
  alternative and that they are socio-environmentally viable, preferably in
  existing strips of the same kind that cross the unit.

This is a **conditional constraint, not a prohibition**. A CO₂ pipeline is not
named. The shared network (IBGE) crosses about 1.1 km of the park. No buffer
vector layer was found in the DataGEO capabilities probed (938 layers), only the
park limit and vegetation. PDF maps were not digitised. The full plan was
downloaded and not analysed.

**Other units on the shared network** (not verified against their plans):

| Unit | Located | Status |
|---|---|---|
| PE Porto Ferreira | [plan PDF](https://sigam.ambiente.sp.gov.br/sigam3/repositorio/524/documentos/PM%20Porto%20Ferreira.pdf) | not read; approval act not identified |
| PE do Aguapeí | [plan, zoning volume](https://smastr16.blob.core.windows.net/fundacaoflorestal/2012/01/PEAguapei/Volume_principal_anexos/4_Planejamento_zoneamento_programas_referencias.pdf) | not read; approval act not identified |
| PE Alberto Löfgren | plan approved by CONSEMA Deliberação 24/2010 (search summary) | not read |
| PE da Cantareira | current approval act not found | gap |
| PNM Fazenda do Carmo, PNM Cabeceiras do Aricanduva | not searched | gap |
| RPPN Vista Bonita | not found | gap |

The Fundação Florestal site refuses automated access; those pages need a manual
visit.

## 7. Licences

- **DataGEO.** [SEMIL](https://semil.sp.gov.br/sma/) states that the rules and
  restrictions are to be checked in each item. The 2017 note on hydrography is
  not a redistribution licence. The
  [cession term](https://semil.sp.gov.br/sma/cessao-de-dados/) is for requested
  products and limited to São Paulo public bodies.
- **CANIE.** Unchanged: the ICMBio page allows reuse with citation; the Open Data
  Plan 2021-2023 marks the base as restricted. No coordinate or derivative that
  locates caves is published.
- **ANP.** Federal open data (Decree 8777/2016); the site footer states CC BY-ND
  3.0; no dataset-specific licence was found.
- Queries to CPLA and CECAV are drafted outside the repository, status
  **NOT_SENT**. Until answered, no raw geometry or spatial derivative of the
  DataGEO or CANIE layers is published, and the SP-1b tables that depend on them
  stay local.

## 8. SP-2 readiness

| Input | State | SP-2 use |
|---|---|---|
| source locations | 161 of 172 | 11 ANP-only need coordinates |
| annual supply per plant | class C, three levels | illustrative; central is the base case |
| state total and balance | class B | `sp2_balance.csv` |
| July (seasonal, monthly mean) | state factor | separate test |
| cogeneration | no method | excluded |
| network | SP-1b fixed candidate network | topology only, not a route; `in_sp1b_network` marks the 152 SP-1b units (CO₂ total > 0 in the inventory), and SP-1b holds a family of 29 recorded networks, not one (see [pilot-sp-sp2.md](pilot-sp-sp2.md) §5) |
| destination | REPLAN, capacity unknown | reference sink, no limit |
| edge capacities, operating specification | not defined | SP-2 design choices |

Without receiving capacity, SP-2 results are not operational flows.

**Quantitative:** ANP authorised capacities; state ethanol production; seasonal
shares. **Calculated:** state theoretical CO₂. **Illustrative:** potential
supply, per-plant CO₂, flows, bottlenecks and anything that depends on REPLAN
receiving them.

## Approved decisions (2026-12-14)

Per-plant allocation by effective capacity; central scenario as the annual base,
low and high as sensitivity; July as a separate seasonal scenario (monthly mean); cogeneration
excluded; REPLAN as a reference destination without proven capacity.

## Done criteria

| Criterion | State |
|---|---|
| sources individualised | met |
| observed, theoretical and potential quantities separated | met |
| mass balance of the allocation | met, tested |
| base years, units and processes | met |
| capture factors traceable or unknown | met |
| REPLAN role and limits | met; business plan not read |
| data use conditions | recorded; CPLA and CECAV pending |
| SP-2 inputs organised | met |

**SP-1c closed** for the exploratory scope.
