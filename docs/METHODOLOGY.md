# GeoINFRA — Methodology and Data Provenance Handbook

Central description of the methods in force. Detailed reports, decisions and
registers stay where they are and are linked from here; when this file and a
register disagree, the register holds the values. Last revision: 2026-12-14
(SP-1A).

Status words used below: **implemented** (code or data exists and was checked),
**partial**, **planned** (described, not built), **proposed** (awaiting approval).

## A. Purpose and scope

GeoINFRA discovers geospatial infrastructure data and models multimodal
logistics, starting with the transport of CO2 containing contaminants.

| Supports | Does not support |
|---|---|
| Finding and qualifying public data | Engineering design or route approval |
| Exploratory comparison of hypothetical corridors | Environmental or legal compliance statements |
| Screening of transport options with traceable parameters | Investment decisions or bankable costs |

Levels of analysis, not to be mixed: **exploratory analysis** (current),
**preliminary planning** (needs qualified supply, parameters and validated
layers), **engineering** (out of scope).

Pilots: **São Paulo (SP)** is the first applied case; **Espírito Santo (ES)** is
preserved as the second ([ADR-0014](decisions/ADR-0014-multi-pilot-architecture.md)).

## B. Conceptual workflow

| # | Stage | Status | Where |
|---|---|---|---|
| 1 | Source discovery and acquisition | implemented | `scripts/fetch_*.py`, `scripts/snapshot_ipr_layers.py` |
| 2 | Raw data preservation | implemented | `data/raw/`, SHA-256 manifests |
| 3 | Validation and quality assessment | implemented per batch | `scripts/register_sp1a.py`, `src/geoinfra/geojson_qc.py` |
| 4 | Spatial harmonisation and transformation | implemented per pilot | `scripts/build_*.py`, `src/geoinfra/grid.py` |
| 5 | Spatial criteria and constraints | ES implemented; SP proposed | criteria matrices |
| 6 | Network and corridor modelling | ES screening; SP exploratory only | `least_cost.py`, `exploratory.py`, `network_design.py` |
| 7 | Transport cost modelling (TTEA) | partial, no Brazilian parameters | `src/geoinfra/ttea.py` |
| 8 | Optimisation and scenario analysis | LP on synthetic data only; MILP planned | `src/geoinfra/lp.py` |
| 9 | Immutable execution and provenance | implemented for ES routing | `src/geoinfra/execution.py` |
| 10 | Visualisation and publication | implemented (static portal) | `site/` |

A source moves through separate states: discovered → accessible → inspected →
validated → integrated ([catalogue standard](data/catalog-standard.md)).
Public availability is not technical validation.

## C. Data architecture

| Category | Location | In Git | Public |
|---|---|---|---|
| Raw downloads | `data/raw/` | no | no |
| Source catalogue | `site/data/catalog/sources.yaml` | yes | yes |
| Parameters, criteria, evidence | `data/assumptions/` | yes | yes (repository) |
| Small derived data and registers | `data/networks/`, `data/ttea/`, `data/lp/` | yes | yes (repository) |
| Large derived data (grids) | `data/processed/`, `data/interim/` | no | no |
| Scenario drafts | `data/scenarios/` (`local/` ignored) | partly | no |
| Execution snapshots and outputs | `data/runs/local/` | no | no |
| Portal datasets | `site/static/data/` | yes | yes (portal) |
| Protected material | `data/private/` | **never** | **never** |
| Canonical roadmap | outside the repository | no | no |

The repository is public: anything tracked is published. Raw data are never
edited; repairs (for example invalid polygons) happen in memory.

## D. Spatial methodology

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

- **Why Lambert for SP:** the state spans two UTM zones; the conformal conic
  keeps one metric system with a small scale error (value in `grid_manifest.json`).
- **NoData is not zero.** Outside the domain: 255 (integers) or NaN. An empty
  cell means "nothing mapped in that layer", not "absence on the ground".
- **Connectivity** is never inferred from proximity
  ([ADR-0005](decisions/ADR-0005-connectivity-rules.md)).
- **Distances:** geodesic (GRS80) for reported lengths of source geometries;
  projected metres inside the grid.
- **Proxies:** existing lines, vegetation classes and mean slope are indicators.
  They do not prove right-of-way, wetness or legal slope classes.
- **Sensitivity** (weights, resolution, endpoints) is mandatory before any
  preference statement ([VMBE](modeling/vmbe.md)).

## E. Criteria methodology

| Nature | Meaning | Allowed effect |
|---|---|---|
| Mandatory exclusion | Legal basis demonstrated | block |
| Legal or procedural trigger | Consultation or authorisation needed | flag; no exclusion by itself |
| Environmental or territorial constraint | Needs study, licensing or a specific solution | penalty, or block declared as a screening choice |
| Resistance or cost factor | Comparative spatial influence | penalty or reducing factor |
| Uncertain or missing information | Coverage or classification insufficient | warning; penalty only if also tested at zero |
| Scenario hypothesis | Explicit assumption | varies by scenario |

Each criterion records four separate statements: **why** it exists (law,
standard, literature, hypothesis), **how** it is measured (layer, date, rule,
limitation), **what** it does, and **how much** it weighs. Weights are always
uncalibrated hypotheses. Proximity does not become prohibition; unknown does not
become low risk. A source that could not be read supports nothing.

| Matrix | Scope | Status |
|---|---|---|
| [`vmbe-criteria-matrix.csv`](../data/assumptions/vmbe-criteria-matrix.csv) 0.2 | ES | accepted ([ADR-0011](decisions/ADR-0011-vmbe.md)) |
| [`vmbe-v0.1/`](../data/assumptions/vmbe-v0.1/) | ES, history | preserved |
| [`pilot-sp/criteria-matrix.csv`](../data/assumptions/pilot-sp/criteria-matrix.csv) | SP | **proposed**, no weights |

ES weights and exclusions are not transferred to SP.

**Common rules for both pilots:** legal rule and modelling assumption are
written separately; a block is a screening choice unless a prohibition is
demonstrated; a legal distance applies only to the statuses the text names;
missing data are unknown, never low risk; sensitive locations are not
published. The ES matrix in this format is
[`pilot-es/criteria-matrix.csv`](../data/assumptions/pilot-es/criteria-matrix.csv)
([notes and errata](../data/assumptions/pilot-es/README.md)); it changes no 8E
value or route. Still different: ES has accepted weights and computed
corridors on a 250 m grid; SP is proposed, unweighted, on a 500 m grid.

**Review status (2026-12-14):** primary sources and open legal questions are in
the [source review](research/legal-review-2026-12-14.md); each row carries one
review state. Acceptance criteria for the next step:
[SP-1b](research/pilot-sp-sp1b-acceptance.md).

**SP-1b closure (2026-12-14):** three drainage layers (IBGE, ANA, CPLA) are
kept as sensitivity alternatives without merging; IBGE 2020 land cover (about
1 km) and caves (counts only) are diagnostics, outside the cost function
([closure](research/pilot-sp-sp1b-closure.md)).

**SP-1b preparation (2026-12-14):** the ten exploratory rows and the four
warnings were examined one at a time ([diagnostics](research/pilot-sp-sp1b-diagnostics.md)).
A [weighting and sensitivity design](research/pilot-sp-sp1b-weighting-proposal.md)
awaits approval. No weight, combined surface or route exists.

## E.1 Data licences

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

## Future Operational Platform — Data Release Gate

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

### Known residual exposure (decision of 2026-12-14)

The sanitised history is on `main` (`c28400b` at the time of writing) and the
portal uses the sanitised data. Content from before the rewrite can still be
retrieved from GitHub through old object identifiers. The project owner knowingly
accepts this for the development framework; no further purge or history
remediation is planned at this stage. **This acceptance is not a statement of
public domain, a redistribution licence or a permission to use the data.**

## F. Network and transport modelling

| Method | Answers | Status |
|---|---|---|
| Spatial routing (least cost, 8 neighbours) | Where could a line go between two points? | ES screening; SP exploratory experiments, partial |
| Network construction (trunks and branches) | Which topology connects many sources? | SP exploratory heuristic, not exact ([data contract](modeling/network-topology.md)) |
| Flow optimisation (LP) | How much flows on each arc of a given network? | [synthetic only](modeling/lp-transport.md), [ADR-0010](decisions/ADR-0010-lp-core-and-synthetic-validation.md) |
| Investment optimisation (MILP) | What should be built? | planned |
| TTEA | What does each mode cost per tonne? | partial ([ADR-0009](decisions/ADR-0009-ttea-basis-and-boundary.md), [report](research/pilot-es-lote9.md)); no barge; comparison across monetary bases allowed only after declared, editable deflator and exchange rate, original base always shown ([ADR-0023](decisions/ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md)); implemented for screening in `geoinfra.costs` ([ADR-0027](decisions/ADR-0027-motor-de-custos-por-modal.md)) |
| Simulation | How does the system behave over time? | planned |

A shortest or cheapest path is **not** flow optimisation and **not** an
investment decision.

## G. Scenario and execution management

- **Parameter registry:** [`parameter-registry.json`](../data/assumptions/parameter-registry.json),
  read by the engine ([specification](architecture/parametrizacao.md),
  [ADR-0012](decisions/ADR-0012-parametrizacao-e-mapa-reativo.md)). Pilot values
  are never shared implicitly.
- **Scenarios:** incomplete ones stay `draft`
  ([workflow](modeling/scenario-workflow.md),
  [lifecycle](architecture/scenario-lifecycle.md)).
- **Immutable execution (P1):** identity `pilot_id → scenario_id → run_id →
  parameter snapshot → source snapshot → outputs`.
  `python scripts/geoinfra_run.py run --scenario S_ref`, then `verify` and
  `compare`. Only the ES pilot is runnable.
- **Diagnostic scenarios:** `S_perm` is diagnostic only, never an operational
  alternative ([ADR-0013](decisions/ADR-0013-s-perm-diagnostic-scenario.md)).
- The static portal filters precomputed results; it does not recalculate. The dynamic
  layer is described in the next section (implemented as screening, ADR-0028 to ADR-0031 PROPOSED).
- **Parameter origin:** every parameter is `LITERATURA`, `HIPÓTESE`, `USUÁRIO` or `OBSERVADO`
  ([ADR-0023](decisions/ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md)). Seal rule:
  a result lists the origins of the parameters that entered it; `[LITERATURA]` appears if at
  least one LITERATURA parameter entered, `[HIPÓTESE]` if at least one HIPÓTESE entered, and
  the seals leave only when every parameter used is USUÁRIO or OBSERVADO. Absent parameters
  are shown as "não incluído", never as zero.

## Dynamic modelling

Decided on 2026-12-15 (ADR-0022 to ADR-0025 ACCEPTED by the project owner). Implemented the same day as
steps M1 to M6 (subsections below); ADR-0028 to ADR-0031 are still PROPOSED.

1. **Two layers** ([ADR-0022](decisions/ADR-0022-modelar-dinamico-duas-camadas.md)). Heavy
   layer: local batch Python producing precomputed spatial presets. Light layer: Pyodide in
   a Web Worker running the same `src/geoinfra` package, with no second implementation.
   Parameter classes: instant, fast (Calcular button), heavy (batch only, shown as presets).
   Whatever can be static is precomputed; the rest runs on demand.
2. **Money and origin** ([ADR-0023](decisions/ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md)).
   Cross-base comparison after declared, editable deflator and exchange rate; original value
   always visible; Brazil location factor 1.0, origin HIPÓTESE. Editing a value and clicking
   Calcular turns that parameter into USUÁRIO; each result lists the origins that entered it.
3. **Shared rights-of-way** ([ADR-0024](decisions/ADR-0024-faixas-osbra-gasbol-corredores-alternativos.md)).
   OSBRA and GASBOL corridors are explicit alternatives; "cost reduction for shared
   right-of-way" defaults to 0%, HIPÓTESE, editable; warning "exige acordo com o operador;
   não é direito de passagem".
4. **Supply basis** ([ADR-0025](decisions/ADR-0025-base-de-oferta-como-parametro.md)). Default
   SP-1c. The "critérios Petrobras" preset (at least 200 kt/a, within 100 km of the
   right-of-way) selects **zero** plants on SP-1c, whose largest plant has 194.2 kt/a; this
   is a result to display, not an error.
5. **Layer policy:** see E.1 (columns "situação para o portal" and "substituta liberada").
6. **Parameter research is closed.** No new search; the 31 parameters stay as registered and
   absent ones appear as "não incluído".
7. Limits: literature costs are not Brazilian validated costs; no route approval, no
   feasibility claim, no resistance-surface recalculation in the browser.

### Pilot contract

Each pilot has `data/pilots/<id>/pilot.yaml`, validated by `schemas/pilot.schema.json`:
grid, sources, destinations, reference infrastructure, spatial presets, layers, modes and
`criteria_presets`. Only pilots with `run_in_portal: true` are compiled to
`site/static/modelar/engine/pilots/<id>.json` (`scripts/build_modelar_engine.py`); the ES pilot
runs as a labelled screening demonstration ([ADR-0030](decisions/ADR-0030-es-no-portal-como-demonstracao.md)).
The corridor graph is compact and exportable per spatial preset
([ADR-0026](decisions/ADR-0026-grafo-compacto-de-corredores.md)): physical `km` and
`km_eq` are stored apart. Harmonised money and the origin seal follow
[ADR-0023](decisions/ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md); the legal and layer
policy follows [ADR-0022](decisions/ADR-0022-modelar-dinamico-duas-camadas.md).

### Costs

`src/geoinfra/costs/` computes cost per segment and mode from
`data/assumptions/cost-parameters.json` ([ADR-0027](decisions/ADR-0027-motor-de-custos-por-modal.md)).
Each parameter has a unit, an origin (`LITERATURA`, `HIPÓTESE`, `USUÁRIO`, `OBSERVADO`) and an ABNT
reference. Pipeline cost follows McCollum and Ogden (2006); the 2017 base year and cost factors of
Stolaroff et al. (2021) enter as HIPÓTESE. Items without a source (compression, conditioning,
terminals, hub loading and unloading) are "não incluído", never zero, so totals are partial.
Flow outside 1,000 to 20,000 t/d is computed and flagged "fora do domínio da fonte". Conversion
across bases uses the US CPI-U (BLS) and the annual mean PTAX (BCB), stored with SHA-256 in
`data/assumptions/cost-indices.json`; the default target base is 2024, the last complete year.
These are US-index conversions of literature costs, not Brazilian project costs.

### Netopt

`src/geoinfra/netopt.py` builds system alternatives a to e (independent routes, shared network,
trunk on the existing right-of-way with branches, mixed, truck only) and chooses per source with a
small MILP (HiGHS) ([ADR-0028](decisions/ADR-0028-alternativas-de-sistema-por-milp.md)).
Capacity classes (K = 6 by default) price at the class upper bound, so the discretisation only
overestimates. On the SP base of 131 sources the routes-only configuration solves in 0.17 s;
the shared-network configuration did not solve within 60 s. The right-of-way configuration (c)
uses the reference network of [ADR-0034](decisions/ADR-0034-rede-de-referencia-ramais-tronco-ligacao.md):
a ramal from each plant to the right of way, a trunk along OSBRA/GASBOL with nodes every N km
(default 10) and a computed link to the destination; on W1-ibge about 70 % of the reference-edge
km are used by the trunk, and it solves in 5 to 13 s (b stays under 2 s). There is no ABNT source for
this design: the motivating study is internal and is not cited. Right-of-way sharing uses the OSBRA and GASBOL
corridors as explicit alternatives, with the cost reduction defaulting to 0 %
([ADR-0024](decisions/ADR-0024-faixas-osbra-gasbol-corredores-alternativos.md)).

### Browser engine, dynamic view and selection presets

The same `src/geoinfra` package runs in the browser through Pyodide 314.0.8 in a module Web
Worker ([ADR-0029](decisions/ADR-0029-motor-no-navegador-pyodide.md)): 7 of 7 reference cases agree
with Python (maximum difference 5.4e-15), 0.35 s per run of configuration a on the SP base, about
23.0 MB downloaded on the first visit (97 % Pyodide and SciPy). The `dynamic` view builds its
parameter panel from the pilot contract
([ADR-0031](decisions/ADR-0031-modelar-visao-dinamica.md)); results list the origin seals,
"não incluído" and "fora do domínio" warnings and are screening alternatives, not routes.
Selection presets ([ADR-0032](decisions/ADR-0032-presets-de-criterios-de-selecao.md)) filter the
SP-1c supply table by supply and straight-line distance; the base of supply is a parameter
([ADR-0025](decisions/ADR-0025-base-de-oferta-como-parametro.md)). The benchmark report is
[pilot-sp-benchmark-petrobras.md](research/pilot-sp-benchmark-petrobras.md).

### Cost and index references

- McCOLLUM, D.; OGDEN, J. *Techno-economic models for carbon dioxide compression, transport, and
  storage & correlations for estimating carbon dioxide density and viscosity*. Davis: Institute of
  Transportation Studies, University of California, 2006. (Research Report UCD-ITS-RR-06-14).
  Disponível em: https://itspubs.ucdavis.edu/download_pdf.php?id=1047. Acesso em: 13 dez. 2026.
- STOLAROFF, J. K. et al. Transport cost for carbon removal projects with biomass and CO2
  storage. *Frontiers in Energy Research*, Lausanne, v. 9, art. 639943, 2021.
  DOI: 10.3389/fenrg.2021.639943. Disponível em: https://doi.org/10.3389/fenrg.2021.639943.
  Acesso em: 13 dez. 2026.
- UNITED STATES. Bureau of Labor Statistics. *Consumer Price Index for All Urban Consumers
  (CPI-U), U.S. city average, all items* (série CUUR0000SA0). Washington, DC: BLS, 2005-2024.
  Disponível em: https://api.bls.gov/publicAPI/v1/timeseries/data/. Acesso em: 15 dez. 2026.
- BRASIL. Banco Central do Brasil. *Taxa de câmbio, dólar americano (venda), PTAX, média anual
  dos valores diários* (SGS, série 1). Brasília, DF: BCB, 2005-2024. Disponível em:
  https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados. Acesso em: 15 dez. 2026.

## H. Pilot methodology

### H.1 São Paulo

**Question:** how to move CO2 from interior sugar-cane mills to the REPLAN
refinery through hypothetical collection lines and trunk pipelines.

| Element | State |
|---|---|
| Sources | 161 biofuel units (IPR layers), plus 11 ANP producers without coordinates; supply estimated in SP-1c ([report](research/pilot-sp-sp1c.md)) |
| Destination | REPLAN point; no receiving facility demonstrated |
| OSBRA, GASBOL | geographic references only; no reuse or right-of-way |
| Alternatives | union of independent paths against a shared network; OSBRA and GASBOL are geographic references only ([ADR-0016](decisions/ADR-0016-rede-compartilhada-restricoes.md)) |
| Branches and trunks | exploratory shared network; nothing sized or validated |
| Territorial layers | 14 layers downloaded and validated (SP-1A) |
| Criteria matrix | proposed |
| Base grid | 500 m, individual arrays; no approved weights |

SP-1A records:

| Record | File |
|---|---|
| SP-1A report | [`pilot-sp-sp1a.md`](research/pilot-sp-sp1a.md) |
| Criteria matrix and reading notes (proposed) | [`pilot-sp/`](../data/assumptions/pilot-sp/README.md) |
| Source catalogue (one record per publisher) | [`sources.yaml`](../site/data/catalog/sources.yaml) |
| Layer register (source, endpoint, date, terms, counts, hashes, limits) | [`layer_register.csv`](../data/networks/pilot_sp/sp1a/layer_register.csv) |
| File-level hashes | [`raw_manifest.json`](../data/networks/pilot_sp/sp1a/raw_manifest.json) |
| Geometry and integrity checks | [`validation.json`](../data/networks/pilot_sp/sp1a/validation.json) |
| Indigenous land cross-check | [`ti_reconciliation.csv`](../data/networks/pilot_sp/sp1a/ti_reconciliation.csv) |
| Grid definition, inputs, array hashes | [`grid_manifest.json`](../data/networks/pilot_sp/sp1a/grid_manifest.json) |
| Coverage per array | [`grid_summary.csv`](../data/networks/pilot_sp/sp1a/grid_summary.csv) |

Results of SP-1A (2026-12-14):

- Grid of 1,224 × 1,839 cells; 992,426 inside the state (about 248,100 km²).
  Arrays are stored in `data/processed/pilot_sp/grid500/` (local, rebuild with
  `python scripts/build_sp1a_grid.py`; check maps with `scripts/map_sp1a.py`).
- Two complete builds gave identical array hashes, except the conservation unit
  arrays that were corrected between them.
- Indigenous lands: of 39 IBGE and 29 DataGEO features, 15 are equivalent
  (IoU ≥ 0.90), 4 differ in boundary, 19 IBGE features lie outside SP, 1 is a
  border sliver and 10 exist only in DataGEO (declared or delimited phases).

Reading rules specific to SP:

- **Fluvial influence vegetation** is a land-cover indicator. It is not a
  floodplain, a confirmed marsh, a flood extent or an APP.
- **Drainage:** IBGE (detailed) detects crossings; ANA (coarser) gives Strahler
  order. They are not merged. ANA reaches without order are flagged in
  `ana_order_missing`, never read as order zero.
- **Indigenous lands:** IBGE and DataGEO are kept separately; counts are not
  added.
- **Sites layer:** the DataGEO layer named `SitiosArqueologicos` holds
  geological and palaeontological sites. Archaeology is a gap.
- **Landslide layer:** mapped local risk areas, not regional susceptibility.
- **Licences:** see [E.1](#e1-data-licences); DataGEO-SP layers have none.
- **Check maps:** visually inspected by the project owner (2026-12-14).
- **Gaps:** land use (MapBiomas refused access), mining, settlements,
  archaeology, buffer zones, APP, land tenure and easements.

Exploratory cost (SP-1b, not approved), in km-equivalents: step length times one
plus normalised factors weighted by sensitivity levels, plus a charge per
crossing event. There is no co-location term. The shared network is a heuristic
Steiner construction; its parameter for path length against built length is in
the [network report](research/pilot-sp-sp1b-network.md). Restrictions are
classed as block, penalty or alert
([ADR-0016](decisions/ADR-0016-rede-compartilhada-restricoes.md)); no criterion
is an adopted block. Drainage variants:
[diagnostics](research/pilot-sp-sp1b-diagnostics.md).

#### SP-1c — CO₂ supply

State theoretical CO₂ = observed ethanol volumes × mass per volume × 0.9553
(fermentation stoichiometry), anhydrous and hydrated separately. Potential supply
applies a capture fraction (0.85, 0.95, 1.00) to the lowest, mean and highest
year of 2021-2025; availability and conditioning are unknown and not applied.
Per plant, `Q_i = state total × h_i / Σh`, with `h_i` the authorised hydrated
capacity; anhydrous capacity is not added (ANP Resolution 987/2025, art. 7). The
July factor is a separate seasonal scenario (monthly mean, not a daily peak). Cogeneration is excluded. Classes: A
observed per installation, B derived from activity data, C scenario, D
insufficient (empty, never zero). REPLAN is a reference destination without a
documented CO₂ receiving capacity. See
[pilot-sp-sp1c.md](research/pilot-sp-sp1c.md).

#### SP-2 — balance, network graph and required flow

Mass balance (annual, monthly, and July as kt/month and as mean t/d = kt × 1000 / 31,
which is 1.87 times the annual mean daily rate) with the 11 facilities without
coordinates kept as a separate parcel; low and high are the extremes of a five-year
series, not an interval. Network graph: a node is the 500 m grid cell found with the
SP-1b `Model.cell`; edges come only from the recorded SP-1b arrays (29 arrays, 23
distinct edge sets, all non-historical ones trees), with physical length from the
grid step and weighted km-equivalents kept out of the graph. `shared_ibge_P` is a
working baseline, not a preferred network; the networks are not merged, and a
corridor graph with cycles is possible only among networks of one scenario. Required
flow per segment is the supply accumulated upstream; it is not a capacity. Route
alternatives and the multimodal design:
[pilot-sp-sp2.md](research/pilot-sp-sp2.md) sections 6 and 7;
[ADR-0017](decisions/ADR-0017-sp2-nos-por-celula-e-familia-de-redes.md).

SP-2.4 solves the transport problem on each exported tree with the project solver
(`src/geoinfra/lp.py`, on the segment-compressed tree) and checks every case
independently at edge level with `scipy.optimize.linprog`, a development-only
dependency. Because each network is a tree, the LP chooses no route: it reproduces the
required flow and a transport work (flow × km). A maximum-delivery test under
hypothetical uniform per-segment limits, derived from the reference tree's own flow
distribution, shows where delivery would be limited, which sources are exposed and
that the optimum is usually not unique; it is a sensitivity test, not a capacity, a
sizing or a ranking of networks. Results: [pilot-sp-sp2.md](research/pilot-sp-sp2.md)
section 8;
[ADR-0018](decisions/ADR-0018-sp2-lp-em-grafo-comprimido-e-scipy-como-conferencia.md).

SP-2.5 records, in `data/supply/sp2/missing_parameters.csv`, the parameters the study
still lacks (31 rows, none invented) and fixes the order of the later stages: fixed
network and required flow (done), alternative routes, flow and capacity optimisation,
multimodal expansion with transfer nodes of their own, and techno-economic evaluation.
The aim is not a single route; see [pilot-sp-sp2.md](research/pilot-sp-sp2.md) section 10
and [ADR-0019](decisions/ADR-0019-sp2-5-registro-de-parametros-e-etapas.md). The priority-by-impact matrix is [pilot-sp-sp2-5-matrix.md](research/pilot-sp-sp2-5-matrix.md); the design of the alternative-routes stage is [alternative-routes-stage.md](architecture/alternative-routes-stage.md) ([ADR-0020](decisions/ADR-0020-arquitetura-da-etapa-de-rotas-alternativas.md)); the multimodal stage is not started.

**Stage 2.1 validation (2026-12-15).** The generation controls of the alternative-route stage were
tested one at a time on a deterministic sample of 24 of the 131 supply nodes, stratified by bearing,
distance to REPLAN, supply and position in the reference tree. The corridor radius moves diversity
and extra cost; penalty above 3 and the overlap limit change little; exclusion adds no corridor beyond
penalisation and stays diagnostic. Values remain hypotheses chosen by observed effect, not by lowest
cost, and nothing is calibrated. Evidence and limits: [pilot-sp-sp2.md](research/pilot-sp-sp2.md), section 16.

SP-2.5 / P3 locates, where evidence allows, the 11 ANP producers that have a supply
estimate but no coordinates. A position is class A (official, unambiguous), B (official
address plus independent confirmation), C (secondary or incomplete, diagnosis only) or
D (not located); only A and B are candidates for the spatial graph. Centroids,
head-office points and positions inferred from a name are never accepted, the original
coordinate is never moved to fit a network, and a candidate point that coincides with an
already located unit is not attributed. Proximity to the recorded networks is a spatial
distance, never a connection. The same decision records the governance of future
user-editable parameters. Record: [pilot-sp-sp2-5-location.md](research/pilot-sp-sp2-5-location.md),
[ADR-0021](decisions/ADR-0021-sp2-5-classes-de-localizacao-e-governanca-de-parametros-editaveis.md).

SP-2.5 / P4 records territorial, environmental and legal evidence in four categories: proven
legal prohibition, conservative planning distance, alert or condition, and information absent
or not confirmed. Each statement carries the reading grade of its source (official text read,
page or service read, or only a summary). A cartographic intersection is never converted into
an impediment, no blocking rule or weight is created without a documented basis, and the
public availability of a geographic service is not taken as a licence to redistribute. The
record is not a legal opinion. Record: [pilot-sp-sp2-5-p4-territorial.md](research/pilot-sp-sp2-5-p4-territorial.md).

SP-2.5 / P5 reviews the supply of the installations without altering it. Four kinds of evidence
are kept apart: observed production (so far only by state), authorised capacity, a class C
estimate and a hypothesis. A cadastral status, a judicial recovery or a change of owner is
registered as a fact about a legal entity and is never used alone to infer that a plant
closed or continues; supply is never moved from one installation to another without evidence;
the capture factors are not changed and cogeneration stays outside the base case. What only
the producers could provide is listed and an enquiry is drafted, not sent. Record:
[pilot-sp-sp2-5-p5-supply.md](research/pilot-sp-sp2-5-p5-supply.md).

SP-2.5 / acquisition register consolidates the 31 parameters in a table independent of the central
register, which is not changed. Each parameter carries an acquisition state (`verified`,
`candidate_not_verified`, `not_found`, `requires_request`) and a resolution (resolved, partial, absent,
external response). None is `verified`. The requirements for generating alternatives, comparing them,
selecting a route and optimising flows are kept apart, so a gap that only blocks selection or an
operational conclusion does not block exploratory generation. SP2-P-008 records the P3 result (no
class A or B location) and the 435.404 kt/yr stays outside the spatial network. Ten enquiry drafts are
`NOT_SENT`. Record: [pilot-sp-sp2-5-acquisition-plan.md](research/pilot-sp-sp2-5-acquisition-plan.md).

SP-2 / stage 2 (exploratory alternatives) generates several geometric corridors per supply node under
named scenarios. Each scenario is one graph with one parameter snapshot, drainage source, eligibility
mask and cost function; the recorded SP-1b trees are references, never the search graph and never merged.
Alternatives come from iterative penalisation or exclusion of the corridor of the paths already found,
accepted only if distinct (limited overlap) and not much costlier than the reference; near-duplicates
are counted and flagged, not presented as separate solutions. Change of parameter, of drainage source and
of method are recorded as different kinds of variation. The result is not a ranking, a preferred route or
a feasibility statement: that needs SP2-P-008, 018 and 019. Record:
[pilot-sp-sp2.md](research/pilot-sp-sp2.md) section 15 and
[alternative-routes-stage.md](architecture/alternative-routes-stage.md).

### H.2 Espírito Santo

| Batch | Content | Report |
|---|---|---|
| 8A | assets and pipeline topology; no confirmed CO2 connection | [network](research/pilot-es-network.md) |
| 8B | connectivity classes, first hypothetical corridors | [8B](research/pilot-es-lote8b.md) |
| 8C, 8D | restriction groups, classification reasons | [8C](research/pilot-es-lote8c.md), [8D](research/pilot-es-lote8d.md) |
| 8E | VMBE, matrix 0.1 → 0.2, 66 corridors, sensitivity | [8E](research/pilot-es-lote8e.md), [8E-2](research/pilot-es-lote8e2.md), [method](modeling/vmbe.md) |
| 9 | TTEA | [report](research/pilot-es-lote9.md) |
| 10A, 10B | LP core; pilot LP blocked for lack of evidence | [10B](research/pilot-es-lote10b-evidencias.md) |

Sources are emitters and candidate fields are destinations; all corridors are
`HYPOTHETICAL`. No corridor pair met the 90%/90% stability indicator, and no
cost was applied to them. CAR APP areas are self-declared and measured along
corridors, outside the cost surface. `S_perm` is diagnostic only.

## I. Reproducibility and limitations

- **Versioning:** data versions (`sp-0.3`, `8E`), Git commits, ADRs.
- **Hashes:** raw files, derived outputs and, for grids, array content.
- **Provenance:** every technical value needs source, unit, reference date and
  scope; no invented CAPEX, OPEX, fluid specification or asset property.
- **Execution identifiers:** P1 `run_id` with sealed inputs.
- **Uncertainty:** licences of several public layers are not verified;
  reference dates are missing for some; scales range up to 1:250,000.
- **Prohibited inferences:** proximity as connection; existing pipeline as CO2
  readiness; gross emission as capturable supply; empty cell as free land;
  public data as validated data.
- **Disclosure:** no precise cave or heritage locations in public outputs;
  protected material stays in `data/private/`. The published history was
  rewritten; old pre-8D objects with ES cave and site positions can still be
  served by GitHub (see the data release gate).

### Traceability

| Method | Code | Inputs | Outputs | Tests |
|---|---|---|---|---|
| IPR snapshot | `scripts/snapshot_ipr_layers.py`, `arcgis_snapshot.py` | IPR services | `data/raw/ipr_ccus/` | `test_arcgis_snapshot.py` |
| SP inventory | `scripts/build_sp0.py` | IPR, CNUC | `data/networks/pilot_sp/`, portal | `test_pilots.py` |
| SP layers | `scripts/fetch_sp1a.py`, `register_sp1a.py` | public services | `data/raw/sp1a/`, registers | none (checked at run time) |
| SP grid | `scripts/build_sp1a_grid.py`, `grid.py` | SP-1A, CNUC | `data/processed/pilot_sp/grid500/` | `test_grid.py`, `test_pilot_sp_matrix.py` |
| ES corridors | `scripts/build_hypothetical_corridors.py`, `vmbe_v8e.py` | ES layers, `v8E/parameters.json` | `data/networks/pilot_es_hypothetical/` | `test_vmbe.py`, `test_screening.py` |
| Execution | `execution.py`, `geoinfra_run.py` | registry, sources | `data/runs/local/` | `test_execution.py` |
| TTEA | `ttea.py`, `run_ttea.py` | `data/ttea/` | TTEA outputs | `test_ttea.py` |
| LP | `lp.py`, `build_lp_scenarios.py` | synthetic and candidate sets | `data/lp/` | `test_lp.py`, `test_lp_scenarios.py` |

`scripts/` paths are relative to the repository root; other modules are in
`src/geoinfra/`.

## Document map and known overlaps

| Kind | Documents |
|---|---|
| Decisions | [`decisions/`](decisions/) (ADR-0006 is revised by ADR-0007) |
| Data sources | [source register](data/source-register.md), [multimodal audit](data/multimodal-source-audit.md), [IPR](data/ipr-ccus-platform.md), [pending](data/pending-source-investigations.md), [licensing](governance/licensing.md) |
| Contracts | [domain model](modeling/domain-model.md), [asset model](data/geospatial-asset-model.md), [asset scenarios](architecture/asset-centric-scenarios.md) |
| Economics | [assumption register](economics/assumption-register.md) |
| Legal and literature files | [`references/`](references/README.md) |
| Historical, not the current plan | [research plan](research/research-plan.md), [early roadmap](research/roadmap-and-open-questions.md), [architecture overview](architecture/overview.md) |

Overlaps to consolidate later (nothing was deleted):

1. Source information lives in `sources.yaml` (catalogue), `source-register.md`
   (2026-12-04 summary), `pilot_sp/sources.csv`, the SP-1A layer register and ES
   `layers_inventory.csv` files. `sources.yaml` holds one record per publisher;
   the SP-1A layer register is canonical for layer detail and its `source_id`
   values are catalogue ids.
2. `roadmap-and-open-questions.md` predates the external canonical roadmap;
   current state is in [`STATUS.md`](../STATUS.md).
3. ES layer inventories exist for both `baseline_8B/` and the current version.
