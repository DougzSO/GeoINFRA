# GeoINFRA — Methodology and Data Provenance Handbook

Central description of the methods in force, read from the data to the interface. Detailed reports,
decisions and registers stay where they are and are linked from here; when this file and a register
disagree, the register holds the values. Last revision: 2026-12-16.

**Companion documents.** Results with real values are generated, never typed:
[`results/sp.md`](results/sp.md) and [`results/es.md`](results/es.md) (script
`scripts/build_results_summary.py`). Case studies (Portuguese): [São Paulo](case-studies/sp.md),
[Espírito Santo](case-studies/es.md). Meeting briefing (Portuguese): [BRIEFING.md](BRIEFING.md). A test
checks that every number of those prose documents exists in `docs/results/`.

Status words used below: **implemented** (code or data exists and was checked), **partial**,
**planned** (described, not built), **proposed** (awaiting approval).

## 1. Purpose, scope and pipeline

GeoINFRA discovers geospatial infrastructure data and models multimodal logistics, starting with the
transport of CO₂ containing contaminants.

| Supports | Does not support |
|---|---|
| Finding and qualifying public data | Engineering design or route approval |
| Exploratory comparison of hypothetical corridors and system alternatives | Environmental or legal compliance statements |
| Screening of transport options with traceable parameters | Investment decisions or bankable costs |

Levels of analysis, not to be mixed: **exploratory analysis** (current), **preliminary planning** (needs
qualified supply, parameters and validated layers), **engineering** (out of scope). Pilots: **São Paulo
(SP)**, the first applied case, and **Espírito Santo (ES)**, kept as the second
([ADR-0014](decisions/ADR-0014-multi-pilot-architecture.md)).

The pipeline, in the order of this document:

| # | Stage | What it does | Main data | Status | ADR |
|---|---|---|---|---|---|
| 2 | Data | Discovers, preserves, validates and licenses sources | public services, IPR platform | implemented | 0005, 0022 |
| 3 | Supply | Estimates CO₂ per source by scenario | ANP, IPR layers | implemented (SP), hypothesis (ES) | 0025 |
| 4 | Cost surface | Grid of resistance from territorial layers | 14 SP layers, ES layers | implemented | 0016 |
| 5 | Corridors | Least-cost routes and alternatives | cost surface | implemented | 0020 |
| 6 | Graph | Compact network of nodes and edges per scenario | routes, reference pipelines | implemented | 0017, 0026, 0034 |
| 7 | Costs | Cost per segment and mode, one monetary basis | `cost-parameters.json`, CPI-U, PTAX | implemented, partial costs | 0023, 0027 |
| 8 | Optimisation | System alternatives a to e by MILP | graph, costs, pilot contract | implemented | 0024, 0028 |
| 9 | Browser engine | Same Python package under Pyodide | wheel of 4 modules | implemented, ADR proposed | 0029, 0030 |
| 10 | Interface | Parameters, Calcular, map, table, chart | pilot contract | implemented, ADR proposed | 0022, 0031–0033 |

A source moves through separate states: discovered → accessible → inspected → validated → integrated
([catalogue standard](data/catalog-standard.md)). Public availability is not technical validation.

## 2. Data

**Architecture.**

| Category | Location | In Git | Public |
|---|---|---|---|
| Raw downloads | `data/raw/` | no | no |
| Source catalogue | `site/data/catalog/sources.yaml` | yes | yes |
| Parameters, criteria, evidence | `data/assumptions/` | yes | yes (repository) |
| Small derived data and registers | `data/networks/`, `data/ttea/`, `data/lp/`, `data/supply/` | yes | yes (repository) |
| Large derived data (grids) | `data/processed/`, `data/interim/` | no | no |
| Scenario drafts | `data/scenarios/` (`local/` ignored) | partly | no |
| Execution snapshots and outputs | `data/runs/local/` | no | no |
| Portal datasets | `site/static/data/` | yes | yes (portal) |
| Generated results | `docs/results/` | yes | yes (repository) |
| Protected material | `data/private/` | **never** | **never** |

The repository is public: anything tracked is published. Raw data are never edited; repairs (for example
invalid polygons) happen in memory. Every technical value needs source, unit, reference date and scope;
SHA-256 manifests cover raw files and derived outputs.

**Raw data root (`GEOINFRA_DATA_ROOT`).** The raw downloads are outside the repository. Tracked files keep naming them
`data/raw/...`, a logical name that `src/geoinfra/paths.py` resolves to `$GEOINFRA_DATA_ROOT/raw/...`. The variable is
set per user (PowerShell: `[Environment]::SetEnvironmentVariable('GEOINFRA_DATA_ROOT', '<folder>', 'User')`, then open a
new terminal); see the README. There is no fallback folder: without the variable, tests that need raw data are skipped
and scripts that read it fail with the variable name in the error, so a run can never silently read another folder.
Raw data stay read-only, as above. Derived and intermediate products are not affected and stay under `data/`.

**Collection.** `scripts/fetch_*.py` and `scripts/snapshot_ipr_layers.py` download; `scripts/register_sp1a.py`
and `src/geoinfra/geojson_qc.py` validate and register each layer (source, endpoint, date, terms, counts,
hashes, limits). The SP-1A records are the
[layer register](../data/networks/pilot_sp/sp1a/layer_register.csv),
[raw manifest](../data/networks/pilot_sp/sp1a/raw_manifest.json) and
[validation](../data/networks/pilot_sp/sp1a/validation.json); the
[SP-1A report](research/pilot-sp-sp1a.md) has the results (grid of 1,224 × 1,839 cells, 992,426 inside the
state; two builds gave identical array hashes). Indigenous lands: of 39 IBGE and 29 DataGEO features, 15
are equivalent (IoU ≥ 0.90), 4 differ in boundary, 19 IBGE features lie outside SP, 1 is a border sliver
and 10 exist only in DataGEO ([reconciliation](../data/networks/pilot_sp/sp1a/ti_reconciliation.csv)).

**Reading rules specific to SP.** Fluvial influence vegetation is a land-cover indicator, not a
floodplain, a confirmed marsh, a flood extent or an APP. Drainage: IBGE (detailed) detects crossings, ANA
(coarser) gives Strahler order; they are not merged, and ANA reaches without order are flagged, never read
as order zero. IBGE and DataGEO indigenous lands are kept apart and not added. The DataGEO layer named
`SitiosArqueologicos` holds geological and palaeontological sites; archaeology is a gap. The landslide
layer maps local risk areas, not regional susceptibility. Gaps: land use (MapBiomas refused access), mining,
settlements, archaeology, buffer zones, APP, land tenure and easements.

### Data licences and layer policy

Consulted on 2026-12-14. Five separate things: public access, open-data policy,
an express licence, attribution and use restrictions. **Access alone does not
authorise redistribution of derivatives.**

| Source | Public access | Open-data policy | Express licence | Attribution | Restrictions / open point | Situação para o portal | Substituta liberada |
|---|---|---|---|---|---|---|---|
| CNUC (MMA) | yes | federal | CC-BY | required | none noted | liberada | não necessária |
| IBGE | yes | [Decree 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) art. 4 | none named | cite the source | terms per product not read | liberada (regime de dados abertos; termos por produto não lidos) | não necessária (é a substituta de DataGEO/CPLA) |
| ANA | yes | same decree; metadata states free access | none named (GeoBases copy of the ES drainage: `not_specified`) | cite the source | terms not read | liberada (regime de dados abertos) | não necessária (BHO 50K substitui a drenagem CPLA) |
| SRTM (terrain tiles) | yes | US public domain data | public domain | [required](https://github.com/tilezen/joerd/blob/master/docs/attribution.md): "SRTM data courtesy of the U.S. Geological Survey" | none noted | liberada | não necessária |
| GeoBases-ES | yes | not located | layer metadata declares **public domain** for the ES copies of IEMA, IPHAN, ICMBio/CECAV, ANM, INCRA and SGB layers used | cite the source | the distributor declares it for third-party data; not confirmed by the originating agency | liberada (declaração do distribuidor, sem confirmação da origem) | nenhuma registrada |
| IJSN land use (via GeoBases-ES) | yes | not located | not confirmed | cite the source | licence not located | possível restrição | nenhuma registrada |
| IEMA (GeoIema, direct) | yes | not located | not located | cite the source | layers come from several agencies | possível restrição | nenhuma registrada |
| SGB (GeoSGB, direct) | yes | not located | not located | cite the source | institutional sharing classification is not a licence | possível restrição | nenhuma registrada |
| DataGEO-SP | yes | not located | **not located** | cite the source | do not redistribute derivatives without confirmation | possível restrição | drenagem e TI: ANA BHO 50K e IBGE; floresta e risco: nenhuma registrada |
| IPR CCUS platform | yes | no | none; terms of use | required | non-commercial research ([record](data/ipr-ccus-platform.md)) | liberada pela decisão de 13/12/2026 (uso com citação; suspensão se houver objeção) | nenhuma |

**Política de camadas (decisão do responsável, 15/12/2026,
[ADR-0022](decisions/ADR-0022-modelar-dinamico-duas-camadas.md)).** Todas as camadas
podem ser reproduzidas no portal de pesquisa. As colunas "situação para o portal"
(*liberada* / *possível restrição*) e "substituta liberada" orientam o pipeline: para
cada camada com possível restrição ele gera também a variante com a substituta (backup),
selecionável por preset. **A decisão não é licença**; havendo manifestação contrária do
titular, o portal passa à variante substituta. O Data Release Gate abaixo, da plataforma
operacional futura, não é alterado. Camadas sensíveis (cavernas, patrimônio) continuam
sem publicação de posições.

**Aplicação da política ao Git (15/12/2026).** Passam a ser versionados os derivados do
SP-2 necessários ao portal: redes (`data/supply/sp2/network/`), fluxos
(`data/supply/sp2/flows/`) e, nas pastas `alt-sp2-v3-*` (W1, W2, W3, ANA, CPLA, sens-W2-r2),
rotas, tabelas e manifestos. Ficam fora do Git: (a) as colunas `cells_with_cave_record` e
`cells_with_geo_palaeo_record` (contagens de cavernas e sítios), por sensibilidade; o
`catalogue.csv` original nunca é versionado e o portal usa `catalogue_public.csv`, gerado
por `scripts/export_public_catalogue.py` sem essas colunas; (b) os arquivos de posições
(`data/supply/sp2/locations/`) e as pastas `alt-sp2-v1-*` e `alt-sp2-v2-*` (exploratórias,
substituídas pelo v3). Isto é política de portal de pesquisa, não licença (ADR-0022).

**Terra indígena em `exposed_km_indigenous` (verificado em 15/12/2026).** A coluna vem de
`indigenous_any_source`, o máximo célula a célula entre `ti_ibge` (IBGE, liberada) e
`ti_datageo` (DataGEO-SP, licença não localizada), em `scripts/run_sp1b_experiments.py`
linha 127. A coluna tem, portanto, parte restrita; a variante pública exige recalcular com
`ti_ibge` apenas.

No new derivative of a source with unclear terms is to be published. ES layers
already published rest on the GeoBases declaration where it exists; cave and
heritage data stay restricted for sensitivity regardless of licence. The portal
attribution for SRTM was added locally and is not yet published.

The SP matrix is **PROPOSED** ([reading notes](../data/assumptions/pilot-sp/README.md)):
exploratory screening only, no approved weights, not an environmental license,
legal opinion or engineering approval. It separates the legal rule read in the
text from the modelling assumption. No SP row is classified as a mandatory
exclusion: blocking a full-protection unit is a conservative screening choice,
not a demonstrated prohibition of pipelines.

**Data states (2026-12-14):** acquired, integrity checked, content validated,
usable internally and released for redistribution are recorded separately
([acquisition](research/pilot-sp-sp1b-acquisition.md)). A permissive page does
not release a layer while another official document contradicts it.

#### E.1.1 National layers of the free origin-destination product

Consulted on 2026-12-20 ([ADR-0039](decisions/ADR-0039-od-livre-fase-1.md)). One row per
layer of the national products in `site/static/data/od/`. Raw files, URLs, access dates and
SHA-256 are in `data/od/acquisition_manifest.json`. "Situação para o portal" follows the
same convention as above and **is not a licence**.

| Layer (use) | Source and file | Licence found | Attribution | Situação para o portal | Substituta liberada |
|---|---|---|---|---|---|
| SRTM (slope) | CIAT-CSI SRTM v4.1, 3 arc-second, void-filled; 53 tiles of 5° | not open: the package `readme.txt` forbids "commercial, non-free resale, or redistribution without explicit written permission from CIAT"; derived from USGS/NASA SRTM (public domain at origin) | required: Jarvis, Reuter, Nelson, Guevara (2008), CIAT | published only as a derived aggregate (mean slope per 1 km cell inside a cost multiplier); the DEM is not redistributed; reading is the author's | USGS/NASA SRTM (public domain), for example the AWS tiles used in the SP |
| IBGE BC250 2025 (country, built-up area, water bodies, roads, rail) | `bc250_gpkg_2026-03-03.zip` | none named (open-data regime, Decree 8.777/2016; terms per product not read) | cite IBGE | liberada (regime de dados abertos; termos por produto não lidos) | não necessária |
| CNUC (protected areas, APA) | MMA `shp_cnuc_2025_08.zip`; the 2026 versions are only on SharePoint, not scriptable | CC-BY (CKAN `license_id` = `cc-by`) | required: MMA, CNUC | liberada | não necessária |
| ANTAQ port installations 2025 (terminals, ports, sea network) | `Instalaesporturias06052025.zip` | CC BY-ND 3.0 on the page; file-level licence not confirmed | cite ANTAQ | CC BY-ND 3.0 na página; derivados publicados por decisão do responsável (ADR-0022); suspender se houver objeção | IBGE BC250 `hdv_complexo_portuario_p` (135 points; fewer, no private terminals) |
| ANTAQ VEN 2022 (inland waterways) | `SHP_VEN2022completo.zip` | CC BY-ND 3.0 on the page; file-level licence not confirmed | cite ANTAQ | CC BY-ND 3.0 na página; derivados publicados por decisão do responsável (ADR-0022); suspender se houver objeção | IBGE BC250 `hdv_trecho_hidroviario_l` (134 lines) |
| ANTT rail network, Declaração de Rede 2025 (evaluated only) | `shapefile-mar-2026.zip`; no CRS file | CC BY-ND 3.0 on the page; file-level licence not confirmed | cite ANTT | not published: no derived graph leaves the repository (not routable, ADR-0039); same ND decision applies if used | IBGE BC250 `fer_trecho_ferroviario_l` (the published rail graph) |
| ANTT rail terminals (container), Infra S.A. mirror, layer 28 | `geo.infrasa.gov.br` FeatureServer/28 (47 points) | `licenseInfo` empty | cite ANTT and Infra S.A. | CC BY-ND 3.0 na página da ANTT; derivados publicados por decisão do responsável (ADR-0022); suspender se houver objeção | none registered (IPR terminals below) |
| IPR rail terminals, layer 365 | IPR platform (396 points) | none; terms of use, non-commercial research | required | liberada pela decisão de 13/12/2026 (uso com citação; suspensão se houver objeção) | none registered |

Not used: Infra S.A. rail yards (layer 18, 2 110 points; downloaded, kept in `data/raw/od/`).
**Open point:** the file-level licence of every ANTT and ANTAQ file is unconfirmed; ND may
forbid derivatives. The portal rests on the author's decision, which is not a licence.

### Future operational platform: data release gate

GeoINFRA today is a **research and development environment**, not the future
operational platform. That platform needs its own data release process.

1. Its published data layer is independent of this development repository.
2. Raw data, backups, historical files and intermediate layers of this
   repository are never imported automatically.
3. `constraints.geojson`, precise cave or archaeological geometry, coordinates,
   identifiers and any derivative that allows a sensitive site to be located or
   identified are not transferred.
4. Licence, terms of use, attribution, territorial sensitivity, spatial
   precision and permission to redistribute are reassessed for every source.
5. Sensitive data are generalised or excluded before publication, with automated
   validation and inspection of the exported products.
6. A catalogue records source, provenance, version, release owner and approval
   for every published dataset.
7. No layer is publishable merely because it is in this repository or on the
   current portal.

#### Known residual exposure (decision of 2026-12-14)

The sanitised history is on `main` (`c28400b` at the time of writing) and the
portal uses the sanitised data. Content from before the rewrite can still be
retrieved from GitHub through old object identifiers. The project owner knowingly
accepts this for the development framework; no further purge or history
remediation is planned at this stage. **This acceptance is not a statement of
public domain, a redistribution licence or a permission to use the data.**

## 3. Supply

Supply is the CO₂ each source could offer; it is always a scenario, never a measurement.

**SP-1c** ([report](research/pilot-sp-sp1c.md); [ADR-0025](decisions/ADR-0025-base-de-oferta-como-parametro.md)).
State theoretical CO₂ = observed ethanol volumes × mass per volume × 0.9553 (fermentation stoichiometry),
anhydrous and hydrated separately. Potential supply applies a capture fraction (0.85, 0.95, 1.00) to the
lowest, mean and highest year of 2021-2025 (ANP); availability and conditioning are unknown and not applied.
Per plant, `Q_i = state total × h_i / Σh`, with `h_i` the authorised hydrated capacity; anhydrous capacity is
not added (ANP Resolution 987/2025, art. 7). The July factor is a separate seasonal scenario (monthly mean,
not a daily peak); cogeneration is excluded. Classes: A observed per installation, B derived from activity
data, C scenario, D insufficient (empty, never zero). Limitation: the same utilisation is assumed for every
plant, which was not observed. The base of supply is a parameter and SP-1c is the default; the "critérios
Petrobras" selection preset (more than 200 kt/year and less than 100 km from the right of way) selects zero
plants on SP-1c, because the largest plant is below the threshold. That is a result to display, not an error.
The actual figures are in [`results/sp.md`](results/sp.md).

**Supply of units without coordinates.** Eleven ANP producers have an estimate but no coordinates and stay
outside the spatial network. Locations are class A (official, unambiguous), B (official address plus
independent confirmation), C (secondary, diagnosis only) or D (not located); only A and B are candidates.
Centroids, head-office points and positions inferred from a name are never accepted
([record](research/pilot-sp-sp2-5-location.md),
[ADR-0021](decisions/ADR-0021-sp2-5-classes-de-localizacao-e-governanca-de-parametros-editaveis.md)). The review of
supply keeps four kinds of evidence apart (observed production, authorised capacity, class C estimate,
hypothesis) and never moves supply between installations without evidence
([record](research/pilot-sp-sp2-5-p5-supply.md)).

**ES.** One supply node (O3) has a hypothesised offer; the others have none registered. The period of the
offer is not stated in the source layers, so annualisation does not exist
([case study](case-studies/es.md)).

## 4. Cost surface (spatial methodology and criteria)

Decisions are **per pilot**, not universal.

| Topic | ES (8E) | SP (SP-1A) |
|---|---|---|
| Source CRS | EPSG:4674 (some EPSG:31984) | EPSG:4674; elevation EPSG:4326 |
| Processing CRS | EPSG:31984 (UTM 24S) | SIRGAS 2000 Lambert conformal conic, parallels −20.8/−24.2, centre −22.5, −48.6 |
| Cell | 250 m (500 m sensitivity) | 500 m |
| Domain | onshore ES | cell centre inside the state |
| Polygon rule | cell centre; boundary cells added for groups A/B | cover fraction, 5×5 samples per cell |
| Line rule | cells touched | cells touched |
| Slope | 1″ elevation averaged to about 120 m | same, voids kept as missing |

- **Why Lambert for SP:** the state spans two UTM zones; the conformal conic keeps one metric system with a
  small scale error (value in `grid_manifest.json`).
- **NoData is not zero.** Outside the domain: 255 (integers) or NaN. An empty cell means "nothing mapped in
  that layer", not "absence on the ground".
- **Connectivity** is never inferred from proximity ([ADR-0005](decisions/ADR-0005-connectivity-rules.md)).
- **Distances:** geodesic (GRS80) for reported lengths of source geometries; projected metres in the grid.
- **Proxies:** existing lines, vegetation classes and mean slope are indicators. They do not prove
  right-of-way, wetness or legal slope classes.

**Criteria.** Each criterion records four separate statements: **why** it exists (law, standard,
literature, hypothesis), **how** it is measured (layer, date, rule, limitation), **what** it does and
**how much** it weighs.

| Nature | Meaning | Allowed effect |
|---|---|---|
| Mandatory exclusion | Legal basis demonstrated | block |
| Legal or procedural trigger | Consultation or authorisation needed | flag; no exclusion by itself |
| Environmental or territorial constraint | Needs study, licensing or a specific solution | penalty, or block declared as a screening choice |
| Resistance or cost factor | Comparative spatial influence | penalty or reducing factor |
| Uncertain or missing information | Coverage or classification insufficient | warning; penalty only if also tested at zero |
| Scenario hypothesis | Explicit assumption | varies by scenario |

Weights are uncalibrated hypotheses. Proximity does not become prohibition; unknown does not become low
risk; a source that could not be read supports nothing. Legal rule and modelling assumption are written
separately and a block is a screening choice unless a prohibition is demonstrated. Matrices:
[`vmbe-criteria-matrix.csv`](../data/assumptions/vmbe-criteria-matrix.csv) 0.2 for ES (accepted,
[ADR-0011](decisions/ADR-0011-vmbe.md)); [`pilot-sp/criteria-matrix.csv`](../data/assumptions/pilot-sp/criteria-matrix.csv)
for SP (**proposed**, no weights; [reading notes](../data/assumptions/pilot-sp/README.md)); ES weights and
exclusions are not transferred to SP. No SP row is a mandatory exclusion. Sources: the
[legal review](research/legal-review-2026-12-14.md), [SP-1b acceptance](research/pilot-sp-sp1b-acceptance.md) and
[closure](research/pilot-sp-sp1b-closure.md) (three drainage layers kept as sensitivity alternatives; land
cover and caves are diagnostics outside the cost function).

**Exploratory cost (SP-1b), in km-equivalents.** For a step of length `ℓ` in cell `c`:
`cost = ℓ · (1 + Σ_j w_j · f_j(c)) + n_cross · p`, with `f_j` normalised factors weighted by sensitivity
levels `w_j`, and `p` a charge per crossing event. There is no co-location term. Physical km and
km-equivalents are kept apart: only physical km enter the cost in section 7
([ADR-0026](decisions/ADR-0026-grafo-compacto-de-corredores.md)). Restrictions are classed as block, penalty
or alert ([ADR-0016](decisions/ADR-0016-rede-compartilhada-restricoes.md)); sensitivity (weights, resolution,
endpoints) is mandatory before any preference statement ([VMBE](modeling/vmbe.md)).

## 5. Corridors

**Least cost.** Routes are least-cost paths on the 8-neighbour grid (Dijkstra, 1959) between a source and
the destination, over the surface of section 4 (`src/geoinfra/least_cost.py`). A shortest path is **not**
flow optimisation and **not** an investment decision.

**SP, stage 2 (exploratory alternatives).** Several geometric corridors per supply node under named
scenarios (W1-ibge, W2-ibge, W3-ibge, P-ana and a sensitivity). Each scenario is one graph with one
parameter snapshot, drainage source, eligibility mask and cost function; the recorded SP-1b trees are
references, never the search graph and never merged. Alternatives come from iterative penalisation or
exclusion of the corridor of the paths already found, accepted only if distinct (limited overlap) and not
much costlier than the reference; near-duplicates are counted and flagged. Controls were tested one at a time
on a deterministic sample of 24 of the 131 supply nodes (stage 2.1): corridor radius moves diversity and extra
cost; the other controls change little; values are hypotheses chosen by observed effect, not by lowest cost.
Record: [pilot-sp-sp2.md](research/pilot-sp-sp2.md) sections 15 and 16 and
[alternative-routes-stage.md](architecture/alternative-routes-stage.md)
([ADR-0020](decisions/ADR-0020-arquitetura-da-etapa-de-rotas-alternativas.md)). The result is not a ranking, a
preferred route or a feasibility statement.

**ES (batch 8E).** Hypothetical resistance-index corridors between emitters and candidate fields (VMBE,
matrix 0.1 → 0.2, sensitivity; [8E](research/pilot-es-lote8e.md), [method](modeling/vmbe.md)). No corridor
pair met the 90%/90% stability indicator and no cost was applied to the corridors. CAR APP areas are
self-declared and measured along corridors, outside the cost surface.

## 6. Network graph

The graph is the only input of the optimiser. Per spatial preset, `scripts/build_corridor_graph.py` writes
`graph_<preset>.json` (`corridor-graph/1`, [ADR-0026](decisions/ADR-0026-grafo-compacto-de-corredores.md)) from
`data/pilots/<id>/pilot.yaml`:

- **Nodes:** route endpoints (sources, destinations), junctions where computed routes diverge or merge and
  the points where a route enters or leaves a reference infrastructure. Each SP node is a 500 m cell
  ([ADR-0017](decisions/ADR-0017-sp2-nos-por-celula-e-familia-de-redes.md)).
- **Edges:** only from recorded routes; `km` is physical length, `km_eq` the cost-function value, stored apart.
- **Exposures** use portal layers released for the portal only; indigenous exposure uses IBGE alone.
- **Road matrix:** Dijkstra over mapped road cells; a rasterised line, not a verified road network.
- **Reference network (configuration c, [ADR-0034](decisions/ADR-0034-rede-de-referencia-ramais-tronco-ligacao.md)):**
  from the declared OSBRA and GASBOL, a minimum-km tree over the right-of-way cells from the cell closest to
  the destination, a trunk node every `node_spacing_km` (10 by default), a computed final link and one branch
  per source by a multi-source least-cost search from the trunk. Branches are used only from the plant to the
  trunk. No connection is ever inferred from proximity.

Required flow per segment is the supply accumulated upstream; it is not a capacity.

## 7. Costs

`src/geoinfra/costs/` computes cost per segment and mode from `data/assumptions/cost-parameters.json`
([ADR-0027](decisions/ADR-0027-motor-de-custos-por-modal.md)). Each parameter has a unit, an origin and an
ABNT reference; origins are `LITERATURA`, `HIPÓTESE`, `USUÁRIO` or `OBSERVADO`. A result lists the origins of
the parameters that entered it: `[LITERATURA]` if at least one LITERATURA parameter entered, `[HIPÓTESE]` if at
least one HIPÓTESE entered; the seals leave only when every parameter is USUÁRIO or OBSERVADO. Absent
parameters are shown as "não incluído", never as zero.

- **Pipeline** follows McCollum e Ogden (2006): capacity classes (K = 6 by default) price at the class upper
  bound, so the discretisation only overestimates. Annualised cost per km of class `k`:
  `c_k = CAPEX_k · (CRF + OM)`, with capital recovery factor CRF and operation and maintenance fraction OM
  (both parameters). Flow outside 1,000 to 20,000 t/d is computed and flagged "fora do domínio da fonte".
- **Truck and rail** use unit rates per kt·km plus handling; the 2017 base year and cost factors of Stolaroff
  et al. (2021) enter as HIPÓTESE.
- **Monetary basis** ([ADR-0023](decisions/ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md)): comparison across
  bases only after a declared, editable deflator and exchange rate (US CPI-U from the BLS, annual mean PTAX
  from the BCB, stored with SHA-256 in `data/assumptions/cost-indices.json`); the original value always stays
  visible; the default target is USD of 2024, the last complete year. Brazil location factor 1.0, HIPÓTESE.
  These are US-index conversions of literature costs, not Brazilian project costs.
- **Brazilian gas-pipeline comparison line** ([ADR-0043](decisions/ADR-0043-referencia-brasileira-de-gasoduto.md),
  `ACCEPTED`): US$ 79.67 per metre-inch (ANP NT 015/2019-SIM, July 2019, 11 gas pipelines, declared costs, standard
  deviation 28.16) turned into cost per km for an **illustrative** diameter, inflated with the CPI-U, and set beside the
  model pipeline in `docs/results/m7/`. It is not a location factor, not a CO2 cost, has no default diameter and enters
  neither the engine nor the tornado.
- **Truck liquefaction** ([ADR-0038](decisions/ADR-0038-escopo-por-modal-e-liquefacao.md)): option on by
  default, 5.3 EUR/t of 2009 (Zero Emissions Platform, 2011), a value of the **ship** chain in Europe applied
  to the truck, labelled "transferência de contexto" (origin LITERATURA), with no scale effect. It is deflated
  in euros by the euro area HICP (Eurostat) and converted with the ECB annual USD/EUR rate of the target year
  (series and SHA-256 in `cost-indices.json`).
- **Declared scope per mode** (`level1.scope`): pipeline lacks compression and conditioning; truck lacks
  conditioning, hub loading and unloading and terminals (and liquefaction when the option is off); rail also
  lacks liquefaction, unloading, re-conditioning and the branch at the destination. Items missing in one
  compared mode and not in all are reported as "escopo não equivalente". Totals are therefore partial and
  not equivalent between modes.
- The earlier TTEA module (batch 9, [ADR-0009](decisions/ADR-0009-ttea-basis-and-boundary.md)) stays intact; a test
  reproduces its results.

## 8. Optimisation: alternatives a, b, c, d, e

`src/geoinfra/netopt.py` takes the graph, the road matrix, the cost parameters and the pilot contract; it
names no pilot ([ADR-0028](decisions/ADR-0028-alternativas-de-sistema-por-milp.md)).

| Config. | Name | Idea |
|---|---|---|
| a | independent routes | shortest path per source, no sharing |
| b | shared network | one network; sources join and share capacity classes |
| c | trunk on the right of way with branches | branch from each plant to OSBRA/GASBOL, trunk along it, computed link to the destination (ADR-0034) |
| d | mixed | network plus truck or rail legs to the destination or a hub (needs modes and a matrix) |
| e | truck only | road legs only (needs a road matrix) |

A configuration whose mode is not enabled in the pilot is not generated; the reason is kept in
`omitted_configurations`. ES enables the road mode to UTGC Cacimbas (HIPÓTESE, ADR-0036). SP enables the road mode
with the REFINERY (REPLAN) as a road destination (HIPÓTESE, [ADR-0035](decisions/ADR-0035-sp-modal-rodoviario-hipotese.md)),
so d and e run; the truck cost includes the liquefaction option above and excludes terminals. d reports a
chosen modal only when every compared mode has a declared scope, and its relative MIP gap is capped at 1e-7
(ADR-0038). Rail is not enabled in SP (no rail
terminal with a source). With the parametrised costs, d sends every SP plant by truck (one modal); the results
document says why and warns that the cost scopes differ.

**MILP** (`scipy.optimize.milp`, HiGHS, Huangfu e Hall, 2018). Binary `y[e,k]` chooses at most one class `k` per
edge `e`; flow `f_e ≤ Σ_k cap_k · y[e,k]`; mass balance at every node; one decision per source (pipeline, truck
or rail leg, or exclusion). Objective:

`min Σ_e km_e · Σ_k c_k · y[e,k] · (1 − r · 1[e on the reference]) + Σ legs + π · U`

where `r` is the reduction for a shared right of way (0 by default, HIPÓTESE, with the warning "exige acordo
com o operador; não é direito de passagem", [ADR-0024](decisions/ADR-0024-faixas-osbra-gasbol-corredores-alternativos.md)),
`U` the supply not served and `π` the shortfall penalty per kt (a hypothesis; the page default is 1,000,000 per kt).
Without the penalty, delivery is an equality and may be infeasible, which the page reports with a reason and a
suggestion. Chains without branching are contracted to one decision, and flow arcs against the destination are
pruned when the candidate network is a forest.

**Outputs.** `level1` (cost by part, delivered, decisions, km by class, trunk and branch km, territorial
exposure), `level2` (per source: decision, shared and direct cost, cost per tonne), GeoJSON of the used edges,
`seal` (SHA-256 of parameters and graph, origins) and warnings. The shared cost is allocated by `flow_km`
(tonne·km with perfect mixing) or `flow`. An independent check rebuilds the mass balance from the decisions and
recomputes the cost; `balance.closed` is false if anything fails.

**LCOT** (levelised cost of CO₂ transport) is the annualised transport cost of the system divided by the CO₂
delivered: `LCOT = (network cost + direct legs) / (delivered kt · 1000)`, in currency per tonne. It excludes the
shortfall penalty and the items not included, and it excludes capture, so it is not comparable between an
alternative that delivers everything and one that does not. The CAPEX/OPEX split shown in the results is derived:
`CAPEX_annualised = C_net · CRF / (CRF + OM)` and `OPEX = C_net · OM / (CRF + OM) + legs`.

**Reproducibility.** For fixed inputs, two runs give the same values (checked by a test). The c configuration
has co-optimal networks; two HiGHS builds may choose different ones within the gap, so the parity test compares
status, delivered kt and objective, not edge by edge.

## 9. Browser engine

The same `src/geoinfra` package runs in the browser under Pyodide in a module Web Worker
([ADR-0029](decisions/ADR-0029-motor-no-navegador-pyodide.md)), through the single entry point
`geoinfra.engine.run_json`. The wheel is minimal and deterministic (no geospatial data); the page fetches the
pilot contract, the graph and the matrix. Parity with native Python is tested on reference cases (relative
tolerance 1e-9) in CI. Only pilots with `run_in_portal: true` are compiled to
`site/static/modelar/engine/pilots/<id>.json` (`scripts/build_modelar_engine.py`). ES runs as a labelled
demonstration with configuration a only ([ADR-0030](decisions/ADR-0030-es-no-portal-como-demonstracao.md)).
Limitation: the first visit downloads the Pyodide runtime and SciPy; a failure to load is shown, not hidden.
A browser smoke test (Playwright) opens every SP preset and ES and fails on page errors or unreadable rows.

## 10. Interface

The `dynamic` view ([ADR-0031](decisions/ADR-0031-modelar-visao-dinamica.md)) builds its parameter panel from
the pilot contract (`data/pilots/<id>/pilot.yaml`, validated by `schemas/pilot.schema.json`). Parameter classes:
instant (redisplay), fast and preset (need **Calcular**). An edited value becomes `USUÁRIO`. The page shows the
LCOT as the main number in the table and chart (annual cost on a toggle), the modal of every alternative and
segment, the analysed and non-enabled modes read from the contract, context layers
([ADR-0033](decisions/ADR-0033-camadas-de-contexto-na-visao-dinamica.md)) and selection presets filtering the SP-1c table by
supply and straight-line distance ([ADR-0032](decisions/ADR-0032-presets-de-criterios-de-selecao.md)); the presets do not
change the calculation. Long texts sit in a collapsed block, "Sobre este caso de estudo". Results are screening
alternatives; the lines are schematic straight segments, not routes. The static portal (ES inventory and
corridors view) filters precomputed results and recalculates nothing.

Initial state and links ([ADR-0037](decisions/ADR-0037-ligacoes-aos-troncos-e-carga-sem-calculo.md)):

- **Nothing is calculated on load**, in every pilot. All network configurations (a to e) start unmarked, the page
  says "Marque uma ou mais configurações e clique em Calcular." and **Calcular** stays disabled until one is
  marked. "Restaurar padrão" goes back to that state and calculates nothing.
- **Links to the trunks** come only from the "Troncos" selection of the criteria. No trunk marked, no link. With
  one trunk marked, each plant drawn solid (estimate present, inside the criteria, not excluded by the run on
  display) is linked to that trunk; with both marked, each plant is linked once, to the nearer of the two by
  straight-line distance, so both trunks can appear. A link is a straight segment to the nearest mapped point of
  the trunk (SP-1b): it is not a route, a branch or a connection, and no connectivity is inferred from it. There is
  no "schematic ties" layer in the contract or in the layer list; the links are the `portal.trunk_links` block.
- The pipeline traces (OSBRA, GASBOL) are their own context layer (`ctx_corridors`), independent of the selection.

The ADRs of this chain are accepted by the project owner, except ADR-0029, ADR-0030 and ADR-0031, which stay
proposed until the browser check is recorded in them.

## 10A. Free origin-destination (any two points in Brazil)

Status: screening tool, **not validated** ([ADR-0039](decisions/ADR-0039-od-livre-fase-1.md) for the data,
[ADR-0040](decisions/ADR-0040-od-livre-fase-2-view-od.md) for the view; evaluation in
[od-livre.md](architecture/od-livre.md)). The Modelar tab **Origem e destino livres** takes an origin and a
destination (two map clicks or typed lon/lat, EPSG:4674) and a flow in kt/a (**mandatory, no default**) and returns,
for each modal combination, the alternative of lowest LCOT. Nothing is calculated on load. The example results are in
[`results/od.md`](results/od.md) and in the "Resultados derivados" layer of the Explorar page (section 10A.9).

### 10A.1 Data

All national products are derived, light files in `site/static/data/od/`; the raw files stay in `data/raw/od/`
(outside Git, immutable) with URL, institution, access date and SHA-256 in `data/od/acquisition_manifest.json`.

| Use | Source (access: 20 Dec 2026) |
|---|---|
| Slope | SRTM v4.1, 3 arc-second, void-filled (JARVIS *et al.*, 2008; original mission in FARR *et al.*, 2007) |
| Roads, rail, water bodies, built-up area, country | IBGE BC250, version 2025 (IBGE, 2025) |
| Protected areas | CNUC, August 2025 (BRASIL, 2025) |
| Indigenous land and quilombola territories | IBGE, Censo 2022, WFS (access: 27 Dec 2026) |
| Port installations, sea ports | ANTAQ, installations of 6 May 2025 (ANTAQ, 2025) |
| Inland waterways (evaluated; not used by the view) | ANTAQ, VEN 2022 (ANTAQ, 2022) |
| Rail terminals | IPR platform (PUCRS, 2024) and the container-terminal mirror of Infra S.A. (INFRA S.A., 2026) |
| Rail network evaluated and **not** used | ANTT, Declaração de Rede 2025 (ANTT, 2026) |

Licences, attribution and release state per layer: [E.1.1](#e11-national-layers-of-the-free-origin-destination-product).
SRTM of CIAT forbids redistribution without permission: only an aggregate derivative (mean slope per 1 km cell,
inside a multiplier) is published, and the layer has a public-domain replacement (USGS/NASA SRTM).

### 10A.2 Cost surface

A 1 km national grid (Albers equal-area, GRS80; 4 608 × 4 608 cells, in 256 × 256 blocks of `uint8` in gzip, each
with a SHA-256 in the index). Cell multiplier, same function as the SP pilot with preset **W1**
(all weights 1.0; **HIPÓTESE**, defined for SP and not calibrated for Brazil):

`m = 1 + w_apa·apa + w_urban·urban + w_water·water + w_slope·min(slope%/45, 1) + w_restricted·restricted`

with each factor the fraction of the cell covered (4 × 4 sampling). `restricted` is 0 or 1
([ADR-0042](decisions/ADR-0042-areas-restritas-na-superficie-od.md)): 1 when half of the cell or more is inside
indigenous land or a quilombola territory (IBGE, Censo 2022) or a CNUC unit of any category other than APA, and
no existing duct, railway or road of the BC250 crosses the cell. `w_restricted` = 30 (**HIPÓTESE**: the value tested
for indigenous and quilombola land in the pilots). It is a penalty, not a block and not a legal verdict. Step rule: 8 neighbours, length times the mean
multiplier of the two cells. Differences from SP, all declared: no crossing charge for rivers, roads and rail;
built-up area from BC250 (not the 2022 urbanised areas of SP); the APA category of CNUC weighs as in SP and the
other categories enter as restricted; SRTM of CIAT instead
of the AWS tiles; cells without SRTM pixels get slope 0. A national result is a 1 km screening and is not compared
cell by cell with the 500 m pilots. The surface is **not yet validated** against the SP surface.

### 10A.3 Graphs and what "connected" means

Road graph (IBGE BC250) and rail graph (IBGE BC250): a node is a line end or a vertex whose coordinate is identical
in two or more source lines; degree-2 nodes of the same class are merged. **Nothing is connected by proximity.**
Only the largest component is published; what falls outside it is recorded in the ADR. The ANTT rail network comes
in station-to-station segments with gaps (its largest component is a small fraction of the network), so it is not
routable without inferring links, which the project forbids; the published rail graph is the IBGE one. The sea
network is made of 5 km sea cells within 450 km of the coast, and a matrix of distances between sea ports; it is a
distance, not a route, and carries no draught.

### 10A.4 Access rules: terminal and port

A terminal or port is "near" an endpoint when it lies within a **straight-line** distance (default 100 km,
**HIPÓTESE**, editable). This is a filter, not proof of connection or of CO₂ handling. The leg between the point and
the network (or the terminal) that is not on the network is declared and **billed as truck**, up to a maximum access
distance (default 50 km, **HIPÓTESE**). A combination with no eligible terminal or port is reported with its reason
(for example, no sea port within the distance of the destination); it is never silently dropped or replaced.

### 10A.5 Transhipment

Each change of modal pays a handling transfer of 2.0 USD/t (TRANSFER-HANDLING; STOLAROFF *et al.*, 2021;
loading only; unloading, time and waiting are not covered). Liquefaction (LIQ-ZEP, ZERO EMISSIONS PLATFORM, 2011)
enters once per chain that has any non-pipeline leg, and can be switched off (ADR-0038).

### 10A.6 Combinations and choice of candidates

Five combinations: pipeline; truck; truck + rail + truck; truck + ship + truck; pipeline + ship + truck. For each
one the search finds up to five candidates, orders them by a heuristic (rates of the cost JSON; pipeline = 0.25 times
the truck rate, **only to order**) and keeps the three first; the alternative shown is the one of lowest LCOT priced
by the cost engine. Pipeline: least-cost path on the 1 km grid (Dijkstra; DIJKSTRA, 1959), only inside a window (box
of origin and destination plus a margin, default 100 km) and only with the blocks it needs. Truck: BC250 road
graph. Rail: BC250 rail graph.

### 10A.7 Ship cost

ZEP (2011), Table 1: 2.5 Mt/a, Europe, EUR 2009/t, **without liquefaction**; the values at 180, 500, 750 and 1 500 km
are interpolated linearly. Outside 180 to 1 500 km the extreme segment is extrapolated and the result is marked
"out of domain"; a flow outside 2.5 to 20 Mt/a is flagged and never rescaled. The context is European and was **not
calibrated for Brazil**. Not included: conditioning, loading and unloading at the port, port fees and terminals.

### 10A.8 Split of work and parity

JavaScript only finds routes and distances. Every cost comes from `geoinfra.costs` in Pyodide
([section 9](#9-browser-engine); PYODIDE, 2024), with parity against native Python tested to a relative tolerance of
1e-9 (`tests/test_od_pricing.py`). Tests: `tests/js/od.test.cjs` (window, access, combinations) and the browser
smoke test `tests/smoke/test_od_smoke.py` (three pairs). All of this is structural validation, not engineering
validation.

### 10A.9 Derived results and how to read them

`scripts/build_od_examples.py` drives the real page for three example pairs (inside SP; SP to ES; coast to
interior) with an illustrative flow and writes `docs/results/od.md`, `od.csv` and
`site/static/data/derived/od-examples.geojson`. `scripts/build_derived_pilots.py` writes
`site/static/data/derived/pilots.geojson` with the default alternatives of SP (preset W1-ibge) and ES. The Explorar
page shows both under **Resultados derivados**, in dashed violet lines that never reuse the colours of observed
data, with a badge in every popup and a link back to the Modelar. They are **derived screening results**: no value
in them is an observation of infrastructure, a route, or a CO₂-ready asset. The BRIEFING and the case studies take
their numbers from `docs/results/` only (tested).

### 10A.9A Real points near the route

After Calcular, the map shows known real points near the origin, the destination and the route
([ADR-0044](decisions/ADR-0044-pontos-reais-no-mapa-da-rota.md), `ACCEPTED`): 1,521 IPR/PUCRS emitting units (layers 2
to 6, snapshot of 13/12/2026) and the 1,556 terminals the engine already uses, in `site/static/data/od/context.json`.
A point is shown when it is within 10 km in a straight line of an end or within 2 km of the route drawn (both
HIPÓTESE, editable, outside the cost calculation). An emitting unit is a gross emission point, **not** a capturable
supply, and no emission value is published (IPR-EMIS-001); a point near the route is **not** connected to it.

### 10A.10 Limitations

- Result in 1 km, W1, no crossing charge; not validated against the 500 m SP surface.
- Restricted areas are avoided by a high cost weight, not forbidden (10A.2); reusing a corridor assumes, without
  checking, that right-of-way can be obtained there.
- Ship: distance in a 5 km sea network, no draught, no real route; cost from a European table.
- The straight-line terminal filter does not prove connection or CO₂ handling; the access leg is billed as truck.
- Rail is the IBGE network only; ANTT is not routable, and its licence (CC BY-ND 3.0 on the page) is unconfirmed at
  file level.
- The cost is partial and its scope differs between modals (compression and conditioning for pipeline; conditioning,
  loading, unloading and terminals for truck, rail and ship). The LCOT does not include capture.
- `terminals.json.gz` contains `NaN` (invalid JSON); the client tolerates it. Regenerating it needs authorization.
- Costs come from international literature, converted by US indices; they are not validated Brazilian costs.

## 11. Pilots

### 11.1 São Paulo

**Question:** how to move CO₂ from interior sugar-cane mills to the REPLAN refinery through collection
branches and a trunk along existing pipelines. Case study: [sp.md](case-studies/sp.md); values:
[results/sp.md](results/sp.md).

| Element | State |
|---|---|
| Sources | IPR layers allocated by ANP capacity; 11 ANP producers without coordinates kept outside the network ([SP-1c](research/pilot-sp-sp1c.md)) |
| Destination | REPLAN point; no receiving facility demonstrated |
| OSBRA, GASBOL | geographic references; no reuse and no right of way proven ([ADR-0024](decisions/ADR-0024-faixas-osbra-gasbol-corredores-alternativos.md)) |
| Alternatives | b, c, d and e are the usual ones in SP (sections 6 to 8); none is marked when the page opens |
| Territorial layers | 14 layers downloaded and validated (SP-1A) |
| Criteria matrix | proposed, no approved weights |
| Grid | 500 m, individual arrays |

Earlier SP-2 work that the engine builds on: the mass balance (annual, monthly, July; low and high are the
extremes of a five-year series, not an interval) and the network graph by cell
([ADR-0017](decisions/ADR-0017-sp2-nos-por-celula-e-familia-de-redes.md)); the transport LP on each exported tree,
checked with `scipy.optimize.linprog` (a development-only dependency), which reproduces the required flow and a
transport work and is a sensitivity test, not a capacity
([ADR-0018](decisions/ADR-0018-sp2-lp-em-grafo-comprimido-e-scipy-como-conferencia.md)); the register of the 31
parameters the study lacks, none invented, with acquisition states and ten enquiry drafts not sent
([ADR-0019](decisions/ADR-0019-sp2-5-registro-de-parametros-e-etapas.md),
[plan](research/pilot-sp-sp2-5-acquisition-plan.md)); the territorial and legal evidence in four categories, where a
cartographic intersection is never converted into an impediment
([record](research/pilot-sp-sp2-5-p4-territorial.md)). Details: [pilot-sp-sp2.md](research/pilot-sp-sp2.md).

### 11.2 Espírito Santo

Case study: [es.md](case-studies/es.md); values: [results/es.md](results/es.md). Sources are emitters and candidate
fields are destinations; all corridors are `HYPOTHETICAL`. `S_perm` is diagnostic only
([ADR-0013](decisions/ADR-0013-s-perm-diagnostic-scenario.md)).

| Batch | Content | Report |
|---|---|---|
| 8A | assets and pipeline topology; no confirmed CO₂ connection | [network](research/pilot-es-network.md) |
| 8B | connectivity classes, first hypothetical corridors | [8B](research/pilot-es-lote8b.md) |
| 8C, 8D | restriction groups, classification reasons | [8C](research/pilot-es-lote8c.md), [8D](research/pilot-es-lote8d.md) |
| 8E | VMBE, matrix 0.1 → 0.2, sensitivity | [8E](research/pilot-es-lote8e.md), [8E-2](research/pilot-es-lote8e2.md) |
| 9 | TTEA | [report](research/pilot-es-lote9.md) |
| 10A, 10B | LP core; pilot LP blocked for lack of evidence | [10B](research/pilot-es-lote10b-evidencias.md) |

## 12. Scenario and execution management

- **Parameter registry:** [`parameter-registry.json`](../data/assumptions/parameter-registry.json), read by the
  engine ([specification](architecture/parametrizacao.md),
  [ADR-0012](decisions/ADR-0012-parametrizacao-e-mapa-reativo.md)). Pilot values are never shared implicitly.
- **Scenarios:** incomplete ones stay `draft` ([workflow](modeling/scenario-workflow.md),
  [lifecycle](architecture/scenario-lifecycle.md)).
- **Immutable execution (P1):** `pilot_id → scenario_id → run_id → parameter snapshot → source snapshot →
  outputs`; `python scripts/geoinfra_run.py run --scenario S_ref`, then `verify` and `compare`. Only ES routing
  is runnable this way; the Modelar engine is separate.
- **Parameter research is closed:** the parameters stay as registered; absent ones appear as "não incluído".

## 13. Reproducibility, traceability and limitations

- **Versioning:** data versions (`sp-0.3`, `8E`), Git commits, ADRs.
- **Hashes:** raw files, derived outputs, array content and, in every result, the SHA-256 of parameters and graph.
- **Results:** `python scripts/build_results_summary.py` regenerates `docs/results/` and, when the private inputs
  exist, `data/private/sp/briefing-petrobras.md` (never versioned). The test `tests/test_results_docs.py`
  regenerates twice and compares with the committed files.
- **Solver version:** the committed tables in `docs/results/` were produced with SciPy 1.17.1 (HiGHS through
  `scipy.optimize.milp`), and `pyproject.toml` requires `scipy>=1.17.1,<2` in the `dev` and `optimize` extras.
  With SciPy 1.17.0 the same inputs returned a non-zero MIP gap (8.73e-08) for a case that 1.17.1 reports as exact,
  so the reproduction test failed outside the project environment (`.venv`). The test now treats a reported gap
  below 1e-12 as zero (floating-point noise of the solver build, `stable()` in `scripts/build_results_summary.py`)
  and still compares every larger gap. A version above 1.17.1 is not guaranteed to give identical tables: if the
  test fails after an upgrade, regenerate the results and record the new version here.
- **Provenance:** every technical value needs source, unit, reference date and scope; no invented CAPEX, OPEX,
  fluid specification or asset property.
- **Uncertainty:** licences of several public layers are not verified; reference dates are missing for some;
  scales reach 1:250,000; the costs are literature values in converted USD.
- **Prohibited inferences:** proximity as connection; an existing pipeline as CO₂ readiness; gross emission as
  capturable supply; an empty cell as free land; public data as validated data.
- **Disclosure:** no precise cave or heritage locations in public outputs; protected material stays in
  `data/private/`.

| Method | Code | Inputs | Outputs | Tests |
|---|---|---|---|---|
| IPR snapshot | `scripts/snapshot_ipr_layers.py`, `arcgis_snapshot.py` | IPR services | `data/raw/ipr_ccus/` | `test_arcgis_snapshot.py` |
| SP inventory | `scripts/build_sp0.py` | IPR, CNUC | `data/networks/pilot_sp/`, portal | `test_pilots.py` |
| SP grid | `scripts/build_sp1a_grid.py`, `grid.py` | SP-1A, CNUC | `data/processed/pilot_sp/grid500/` | `test_grid.py`, `test_pilot_sp_matrix.py` |
| ES corridors | `scripts/build_hypothetical_corridors.py`, `vmbe_v8e.py` | ES layers | `data/networks/pilot_es_hypothetical/` | `test_vmbe.py`, `test_screening.py` |
| Corridor graph | `scripts/build_corridor_graph.py`, `corridor_graph.py` | routes, `pilot.yaml` | `site/static/data/modelar/<id>/graph_*.json` | `test_corridor_graph.py` |
| Costs | `src/geoinfra/costs/` | `cost-parameters.json`, indices | per-segment costs | `tests/costs/` |
| Alternatives | `netopt.py`, `engine.py` | graph, matrix, contract | alternatives (`netopt/1`) | `test_netopt.py`, `test_engine_parity.py` |
| Results | `scripts/build_results_summary.py` | engine, graphs | `docs/results/` | `test_results_docs.py` |
| Browser check | `site/static/js/modelar-*.js` | page, engine | page | `tests/smoke/`, `tests/js/` |
| Execution | `execution.py`, `geoinfra_run.py` | registry, sources | `data/runs/local/` | `test_execution.py` |

`scripts/` paths are relative to the repository root; other modules are in `src/geoinfra/`.

## 14. References

AGÊNCIA NACIONAL DE TRANSPORTES AQUAVIÁRIOS (ANTAQ). *Instalações portuárias* [arquivo digital Instalaesporturias06052025.zip]. Brasília, DF: ANTAQ, 2025. Disponível em: https://www.gov.br/antaq/pt-br/central-de-conteudos/Instalaesporturias06052025.zip/@@download/file. Acesso em: 20 dez. 2026.

AGÊNCIA NACIONAL DE TRANSPORTES AQUAVIÁRIOS (ANTAQ). *Vias interiores economicamente navegadas, 2022* [arquivo digital SHP_VEN2022completo.zip]. Brasília, DF: ANTAQ, 2022. Disponível em: https://www.gov.br/antaq/pt-br/central-de-conteudos/SHP_VEN2022completo.zip/@@download/file. Acesso em: 20 dez. 2026.

AGÊNCIA NACIONAL DE TRANSPORTES TERRESTRES (ANTT). *Malha ferroviária*: declaração de rede 2025 [shapefile de março de 2026]. Brasília, DF: ANTT, 2026. Disponível em: https://www.gov.br/antt/pt-br/assuntos/ferrovias/declaracao-de-rede/declaracao-de-rede-2025/shapefile-mar-2026. Acesso em: 20 dez. 2026.

BRASIL. Decreto nº 8.777, de 11 de maio de 2016. Institui a Política de Dados Abertos do Poder Executivo
federal. *Diário Oficial da União*, Brasília, DF, 12 maio 2016. Disponível em:
https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm. Acesso em: 14 dez. 2026.

BRASIL. Ministério do Meio Ambiente. *Cadastro Nacional de Unidades de Conservação (CNUC)*: polígonos, agosto de 2025 [arquivo digital shp_cnuc_2025_08.zip]. Brasília, DF: MMA, 2025. Disponível em: https://dados.mma.gov.br/dataset/44b6dc8a-dc82-4a84-8d95-1b0da7c85dac/resource/6ba9a557-87e8-4882-acb7-b3e0f0ea192d/download/shp_cnuc_2025_08.zip. Acesso em: 20 dez. 2026.

BRASIL. Banco Central do Brasil. *Taxa de câmbio, dólar americano (venda), PTAX, média anual dos valores
diários* (SGS, série 1). Brasília, DF: BCB, 2005-2024. Disponível em:
https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados. Acesso em: 15 dez. 2026.

DIJKSTRA, E. W. A note on two problems in connexion with graphs. *Numerische Mathematik*, Berlin, v. 1,
n. 1, p. 269-271, 1959.

FARR, T. G. *et al.* The Shuttle Radar Topography Mission. *Reviews of Geophysics*, Washington, DC, v. 45,
n. 2, art. RG2004, 2007. DOI: 10.1029/2005RG000183.

HUANGFU, Q.; HALL, J. A. J. Parallelizing the dual revised simplex method. *Mathematical Programming
Computation*, Berlin, v. 10, n. 1, p. 119-142, 2018. DOI: 10.1007/s12532-017-0130-5.

INFRA S.A. *Terminais de contêiner*: camada 28 do serviço geoespacial da ANTT [serviço de feições]. Brasília, DF: Infra S.A., 2026. Disponível em: https://geo.infrasa.gov.br/server/rest/services/Hosted/Terminais_de_Conteiner/FeatureServer/28. Acesso em: 20 dez. 2026.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA (IBGE). *Base Cartográfica Contínua do Brasil, escala 1:250.000 (BC250)*: versão 2025, GeoPackage [arquivo digital bc250_gpkg_2026-03-03.zip]. Rio de Janeiro: IBGE, 2025. Disponível em: https://geoftp.ibge.gov.br/cartas_e_mapas/bases_cartograficas_continuas/bc250/versao2025/geopackage/bc250_gpkg_2026-03-03.zip. Acesso em: 20 dez. 2026.

JARVIS, A.; REUTER, H. I.; NELSON, A.; GUEVARA, E. *Hole-filled seamless SRTM data V4*. Cali: International Centre for Tropical Agriculture (CIAT), 2008. Disponível em: https://srtm.csi.cgiar.org/. Acesso em: 20 dez. 2026.

McCOLLUM, D.; OGDEN, J. *Techno-economic models for carbon dioxide compression, transport, and storage &
correlations for estimating carbon dioxide density and viscosity*. Davis: Institute of Transportation
Studies, University of California, 2006. (Research Report UCD-ITS-RR-06-14). Disponível em:
https://itspubs.ucdavis.edu/download_pdf.php?id=1047. Acesso em: 13 dez. 2026.

EUROPEAN CENTRAL BANK. *Euro foreign exchange reference rates*: US dollar/euro, annual average (série
EXR.A.USD.EUR.SP00.A). Frankfurt am Main: ECB, 2005-2024. Disponível em:
https://data-api.ecb.europa.eu/service/data/EXR/A.USD.EUR.SP00.A. Acesso em: 16 dez. 2026.

EUROPEAN UNION. Eurostat. *HICP - annual data*: all-items, euro area (prc_hicp_aind). Luxembourg: Eurostat,
2005-2024. Disponível em: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_aind.
Acesso em: 16 dez. 2026.

PUCRS. Instituto do Petróleo e dos Recursos Naturais. *Plataforma GIS CCUS Brasil*. Porto Alegre: IPR, 2024.

PYODIDE. *Pyodide: Python for the browser*. Disponível em: https://pyodide.org/. Acesso em: 16 dez. 2026.

STOLAROFF, J. K. *et al.* Transport cost for carbon removal projects with biomass and CO2 storage.
*Frontiers in Energy Research*, Lausanne, v. 9, art. 639943, 2021. DOI: 10.3389/fenrg.2021.639943. Disponível
em: https://doi.org/10.3389/fenrg.2021.639943. Acesso em: 13 dez. 2026.

UNITED STATES. Bureau of Labor Statistics. *Consumer Price Index for All Urban Consumers (CPI-U), U.S. city
average, all items* (série CUUR0000SA0). Washington, DC: BLS, 2005-2024. Disponível em:
https://api.bls.gov/publicAPI/v1/timeseries/data/. Acesso em: 15 dez. 2026.

VIRTANEN, P. *et al.* SciPy 1.0: fundamental algorithms for scientific computing in Python. *Nature Methods*,
London, v. 17, n. 3, p. 261-272, 2020. DOI: 10.1038/s41592-019-0686-2.

ZERO EMISSIONS PLATFORM. *The costs of CO2 transport*: post-demonstration CCS in the EU. Brussels: ZEP,
2011. Disponível em: https://carbonmanagementeurope.org/document/the-costs-of-co2-transport/. Acesso em:
13 dez. 2026.

There is no ABNT source for the design of configuration c: the motivating study is internal and is not cited.

## 15. Document map

| Kind | Documents |
|---|---|
| Decisions | [`decisions/`](decisions/) (ADR-0006 is revised by ADR-0007) |
| Free origin-destination | [ADR-0039](decisions/ADR-0039-od-livre-fase-1.md), [ADR-0040](decisions/ADR-0040-od-livre-fase-2-view-od.md), [evaluation](architecture/od-livre.md), [results](results/od.md) |
| Results, case studies, briefing | [`results/`](results/sp.md), [`case-studies/`](case-studies/sp.md), [`BRIEFING.md`](BRIEFING.md) |
| Data sources | [source register](data/source-register.md), [multimodal audit](data/multimodal-source-audit.md), [IPR](data/ipr-ccus-platform.md), [pending](data/pending-source-investigations.md), [licensing](governance/licensing.md) |
| Contracts | [domain model](modeling/domain-model.md), [asset model](data/geospatial-asset-model.md), [asset scenarios](architecture/asset-centric-scenarios.md) |
| Economics | [assumption register](economics/assumption-register.md) |
| Legal and literature files | [`references/`](references/README.md) |
| Historical, not the current plan | [research plan](archive/research-plan.md), [early roadmap](research/roadmap-and-open-questions.md), [architecture overview](architecture/overview.md) |

Source information lives in `sources.yaml` (one record per publisher), the SP-1A layer register (canonical for
layer detail) and the ES `layers_inventory.csv` files; current project state is in [`STATUS.md`](../STATUS.md).
