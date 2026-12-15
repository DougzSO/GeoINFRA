# SP-2.5 / P4 — territorial, environmental and legal evidence (2026-12-15)

Scope: parameters SP2-P-018 (land and right-of-way), SP2-P-019 (environmental and legal
status of corridors) and SP2-P-020 (reuse of existing strips); it also touches SP2-P-014
and SP2-P-031. Nothing in SP-1b, SP-1c or SP-2.1 to SP-2.4 was reopened: the spatial
tables were only read, no network, supply value, hash or register row changed, and
`data/supply/sp2/missing_parameters.csv` and its generated matrix are untouched.

This is a record of evidence for planning. **It is not a legal opinion**, it does not turn
a cartographic intersection into an impediment, and it creates no blocking rule and no
weight. Documents and page captures are outside Git, in
`D:\Douglas\GeoINFRA_data\sp2_5_docs\p4_territorial\` (`_provenance.csv`: URL, date, size,
SHA-256, status of each acquisition, failures included).

Reading grade: **L1** official text read in full or in the cited parts; **L2** official
page or service read, content partial; **L3** only a search-engine summary, or not read.

## 1. What the networks actually cross (SP-1b tables, read only)

Source: `data/networks/pilot_sp/sp1b/protected_units_crossed.csv`, `network_exposure_stage.csv`,
`cave_exposure.csv`, `cave_comparison.csv`. Method "union"; the three drainage variants
(IBGE, ANA, CPLA) together.

| Feature | Crossed | Note |
|---|---|---|
| Protected units | 21 distinct units: 9 state ecological stations, 4 state parks, 2 municipal natural parks, 1 biological reserve, 5 RPPN (2 federal, 3 state) | Crossed length per unit 0.1 to 15.4 km; largest: EE Jataí 15.4, EE Santa Bárbara 12.7, PE Aguapeí 9.0 |
| Management-plan field (CNUC attribute, not checked against the act) | 12 "Sim", 5 "Não", 4 "Sem informação" | The field is an attribute of the source, not proof of an approved plan |
| Buffer zones | no vector layer found | Delimitation exists only inside plans for some units |
| Indigenous land | scenario W1 only: 1.4 km, phase "Regularizada" | ibge union |
| Quilombola territory | scenario W1 only: 0.1 km, phase "DECRETO" | ana union and shared |
| Caves | 2 network cells with a record (DataGEO and CANIE), ibge union; 0 elsewhere | DataGEO: 689 records in the state, 648 "Não Validado"; CANIE: 861 records, 829 "Nível 1"; position accuracy not guaranteed |
| Archaeology, APP (formal), land tenure, SIGEF, CAR | not acquired | No exposure can be stated |

## 2. Official texts read (L1) and what they permit saying

| Act | Read | What the text says (and does not) |
|---|---|---|
| CONAMA 428/2010 (consolidated copy, 185,715 B) | arts 1 to 5 | **Art. 1 (projects with EIA/RIMA):** licence "só poderá ser concedido após autorização" of the body that manages the UC (RPPN: the body that created it) when the project may affect the UC or its buffer zone (ZA). **Art. 3:** the manager decides by authorising, requiring studies, declaring the alternative incompatible, or refusing; the applicant may request review and present alternatives. This is an authorisation step with a reasoned outcome, not a map-based prohibition. **Art. 1 §2** (3 km band for projects with EIA/RIMA, UC without ZA, excluding RPPN, APA and consolidated urban areas) ran for 5 years from the act (2010), then for 5 more years from Res. 473/2015 (11/12/2015), that is, to December 2020 by the text. Res. 508/2025 does not touch art. 1. Whether anything replaced it is **not established by the texts read**. |
| CONAMA 473/2015 | whole (1,935 B of text) | Only extends the §2 of art. 1 and item III of art. 5 by 5 years from 11/12/2015. |
| CONAMA 508/2025 (DOU 30/07/2025, p. 214) | whole | Rewrites art. 5 of Res. 428 (projects **not** subject to EIA/RIMA): the licensing body must give **ciência** (notice) to the UC manager, before the first licence and within 15 days of receiving the studies, when the project may cause direct impact on a UC, lies in its ZA, or lies within **2,000 m** of a UC whose ZA has not been established (no end date any more; item III does not apply to consolidated urban areas, APA and RPPN; for RPPN, notice goes to the creating body and the owner). The manager's technical contributions must relate directly to the impacts, come within 30 days (extendable by up to 30), are **not binding**, and the absence or lateness of the manager's reply **does not stop** the licensing (§§6 to 9). Studies must observe the act that created the UC and its management plan, if any (§5). |
| Portaria Interministerial 60/2015 (DOU 25/03/2015, p. 71 to 72; official copy from the Ministry of Health site) | art. 1, art. 2 (partly), Annex I table | Sets administrative procedures for FUNAI, Fundação Cultural Palmares, IPHAN and the Ministry of Health **in licensing under the competence of IBAMA** (federal licensing). It is not a general rule for state licensing and gives no automatic application to a licensing run by CETESB. Annex I, "Distância (KM)" for linear projects (pipelines): **5 km in the Legal Amazon, 3 km elsewhere**. The article that ties these distances to a presumption of influence was not located in this round, so they are recorded as table values only. |
| IN MMA 2/2017 (DOU 01/09/2017, p. 161) | arts 1 to 4 | Defines the **method to classify the degree of relevance** of caves (maximum, high, medium, low) from attributes weighed at local and regional focus. It is a classification method. It defines **no buffer and no prohibition**. The consequences of each degree (Decreto 99.556/1990) were not read in this round. |
| CETESB Resolução 017/2026/P (DOE-SP 02/04/2026) | whole (9,104 characters) | Adapts CETESB procedures to arts 6, 7, 17 and 42 to 46 of Lei 15.190/2025 and settles doubts on Leis 15.190 and 15.300/2025 (licence validity, renewal, interveners' deadlines). It says **nothing** about conservation units, caves, indigenous or quilombola land, pipelines or CO2. |

Correction of the earlier draft: the 3 km regime is the old transitional regime of the
CONAMA 428 art. 1 §2 and expired by its own terms in December 2020; the 2 km figure
belongs to art. 5, item III, as rewritten by Res. 508/2025, and it triggers a **notice to
the manager**, not an authorisation and not a prohibition.

## 3. Data sources and terms of use

Only what was read is stated. Public availability of a service is not a licence to
redistribute.

| Source | Read | Declared terms | Coverage and limits |
|---|---|---|---|
| CNUC polygons, MMA open-data portal, resource 2025_08 (page, 26,463 B) | L2 | The resource page shows "Licença: Creative Commons Atribuição"; updated 3 Sep 2025; zip + shp | Boundaries come from the managing bodies; scales 1:5,000 to 1:100,000 (SNIRH metadata, L3); the licence of the CSV table is a separate resource and **is not taken as covering the geometries of other releases or of the units' managers' own services**; per-geometry rights not checked |
| FUNAI "Download: Dados Geoespaciais" (page, 413,363 B) | L2 | "Licença de uso: o conteúdo ... poderá ser reproduzido desde que citada a fonte, excetuando os casos especificados em contrário e os conteúdos replicados de outras fontes"; data updated monthly by CGGEO; page modified 09/09/2024 | A FUNAI audit report (Jan 2023, L3) points to distortions in the public consultation area; the layer was not downloaded |
| IPHAN: registry page and GeoServer (page 775,371 B; WFS capabilities 107,774 B) | L2 | The official page says the SICG geospatial data can be accessed and downloaded at `geoserver.iphan.gov.br`; the WFS capabilities declare **empty** Fees and AccessConstraints, which is silence, not permission | Layers include `SICG:sitios` and `SICG:sitios_pol`; no layer was downloaded; the legacy CNSA legend PDF could not be resolved (host name failed) |
| SIGEF / Acervo Fundiário (INCRA) and CAR (SFB) via dados.gov.br | **not read** (the pages are an empty client-side shell, 9,632 B) | "Creative Commons Attribution" appears only in search-engine summaries (L3) | Not verified; CAR and SIGEF geometry are not to be treated as available for redistribution |
| ICMBio/CECAV (CANIE, caves) | publication and 2023-24 yearbook read | The yearbook says an open-data portal of caves exists (base of 14/07/2017); SP-1b had already kept CANIE as **restricted** until CECAV confirms | Unchanged |
| Fundação Florestal (state UC plans) | L2: plans page read but its list loads by script and shows no unit | Not applicable | Plan and ZA status of the 21 crossed units is **not confirmed** here; search summaries (L3) say the EE Jataí plan was concluded on 05/04/2024, that PE Itapetinga's plan was approved by Resolução SMA 119/2018 and that the Cantareira plan was approved in 2009 |

## 4. Evidence matrix

Categories: **1** proven legal prohibition; **2** conservative planning distance;
**3** alert or condition; **4** information absent or not confirmed.

| Theme | Evidence | What it lets us state | Features reached | Cat. | Licence status | Validation pending |
|---|---|---|---|---|---|---|
| UC: project with EIA/RIMA | CONAMA 428 art. 1, 3 | Licence depends on the manager's authorisation, which can be refused or conditioned | 21 UCs crossed (union); 12 with a plan field "Sim" | **3** | CC BY on CNUC polygons (resource level) | Whether a CO2 pipeline needs EIA/RIMA is not established; ZA and plan of each unit; SP criteria |
| UC: project without EIA/RIMA | CONAMA 508 (art. 5) | Notice to the manager; contributions non-binding | same 21 UCs; RPPN get notice to the creating body and owner | **3** | as above | Same |
| UC: 3 km band | CONAMA 428 art. 1 §2, Res. 473 | Transitional band that expired in Dec 2020 by its text | not applicable as a current rule | **4** | n/a | Whether any norm replaced it |
| UC: category restrictions (EE, REBIO, parks) | not read (Lei 9.985, acts creating each UC, plans) | Nothing is stated here | 9 EE, 1 REBIO, 4 state parks, 2 municipal parks | **4** | n/a | Acts of creation and plans |
| Indigenous / quilombola land | PI 60/2015 art. 1, Annex I (federal, IBAMA licensing) | In federal licensing the pipeline distance is 3 km (5 km Legal Amazon); no rule for state licensing was read | W1: 1.4 km indigenous, 0.1 km quilombola | **3** (federal case); **4** (state case) | FUNAI: attribution; INCRA/IBGE not read | Which licensing authority applies; FUNAI and Palmares positions |
| Caves | IN MMA 2/2017 arts 1 to 4 (method) | Relevance is classified by method; a point in a database proves neither a cave's relevance nor a prohibition | 2 network cells with records; 689 and 861 records in the state | **4** (relevance unknown) | CANIE restricted; DataGEO licence not located | Relevance classification by a study; CECAV position |
| Archaeology | IPHAN page and GeoServer (service only) | A federal registry exists; nothing is crossed because nothing was downloaded | none assessed | **4** | no declared terms | Layer access, then screening |
| APP and native vegetation | Lei 12.651 art. 8 (summary only, L3) | Not stated | land-cover tables only | **4** | n/a | Formal APP layer; position on public utility for CO2 pipelines |
| Land tenure, easements, settlements | SIGEF and CAR not read | Nothing | none | **4** | not verified | Source terms; easement basis for CO2 pipelines (SP2-P-018, SP2-P-031) |
| State licensing | CETESB Res. 017/2026 | Procedural only; no CO2, pipeline, UC or cave rule | whole corridor | **4** | official, public | Applicability of the above to CETESB licensing |

No row is in category 1: **no proven legal prohibition was established by the texts read**
(that needs the specific act of each unit, a cave relevance study or a land title).
Category 2 is empty because no distance adopted for planning was chosen here; any such
choice needs its own decision record.

## 5. Consequence for each stage of the study

- **Exploratory generation of alternative routes** is **not blocked** by anything above.
  Layers may be shown as context with their category and reading grade, with no exclusion
  and no weight.
- **Comparison** may report exposure (length, count of features, category) as separate
  indicators, never as a feasibility verdict or a combined score, and must say which
  layers are absent (archaeology, APP, tenure).
- **Route selection** needs what is still open: manager and ZA position for the crossed
  units, whether EIA/RIMA applies, the licensing authority (federal or state), FUNAI,
  Palmares and IPHAN positions, cave relevance, and land basis.
- **Flow optimisation** takes no legal constraint from this record. A penalty or an
  exclusion would need a documented basis and a decision record first.

## 6. Questions that remain without an answer

1. Does a CO2 pipeline in SP need EIA/RIMA, and who licenses it (state or IBAMA)?
2. Did any norm replace the expired 3 km band, and how does CETESB apply art. 5 of
   CONAMA 428 as amended?
3. Which of the 21 crossed units have an approved plan and a delimited ZA?
4. Is a CO2 pipeline "public utility" for intervention in APP, and what easement basis
   applies (SP2-P-018, SP2-P-031)?
5. Terms of SIGEF, CAR, IPHAN SICG and DataGEO for use and redistribution; CANIE status.
6. The operative article of Portaria 60/2015 on the Annex I distances, and the effect of
   the degree of cave relevance (Decreto 99.556/1990).

## 7. Institutional enquiries prepared (status: NOT_SENT)

None was sent. The drafts will be consolidated in the register of enquiries; candidates
justified by the results: ICMBio/CECAV (CANIE terms and cave positions near the two
crossed cells); Fundação Florestal (plan and ZA of the crossed state units); CETESB
(applicability of CONAMA 428 and criteria for CO2 pipelines); FUNAI (terms and phase
of the crossed land); IPHAN (SICG layer terms). No recipient address was invented; each
needs to be confirmed from the institution's own page before any sending.
