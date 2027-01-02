# ruff: noqa: E501 (curated evidence text is kept as long literal strings)
"""SP-2.5: build the acquisition register of the 31 parameters and the enquiry register.

Reads data/supply/sp2/missing_parameters.csv (read only) and adds the acquisition layer
curated in this file. Writes data/supply/sp2/acquisition/acquisition_register.csv and
consultations_register.csv. The central register is never written. Nothing here is a value:
no number is invented, and no enquiry is sent (every enquiry is NOT_SENT).

Acquisition states (primary): verified, candidate_not_verified, not_found,
requires_request, internally_available, restricted. Resolution: resolved, partial, absent,
external_response. See docs/research/pilot-sp-sp2-5-acquisition-plan.md for the definitions.
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CENTRAL = ROOT / "data" / "supply" / "sp2" / "missing_parameters.csv"
OUT_DIR = ROOT / "data" / "supply" / "sp2" / "acquisition"
REGISTER_OUT = OUT_DIR / "acquisition_register.csv"
CONSULT_OUT = OUT_DIR / "consultations_register.csv"

STATES = (
    "verified", "candidate_not_verified", "not_found", "requires_request",
    "internally_available", "restricted",
)  # fmt: skip
RESOLUTIONS = ("resolved", "partial", "absent", "external_response")

INHERITED = [
    "param_id", "name", "value_status", "evidence_class", "priority", "impact_level",
    "dependent_stage", "blocking_or_refining", "responsible_entity",
]  # fmt: skip
CURATED = [
    "current_value_or_state", "evidence_available", "source_and_url", "reading_grade",
    "licence_and_restrictions", "what_is_blocked", "candidate_sources",
    "validation_method", "next_action", "acquisition_state", "secondary_states",
    "resolution", "evidence_refs",
]  # fmt: skip
COLUMNS = INHERITED + CURATED

P1 = "D:p1_replan"
P2 = "D:p2_co2_stream"
P3 = "D:p3_locations"
P4 = "D:p4_territorial"
P5 = "D:p5_supply"
R_P3 = "repo:docs/research/pilot-sp-sp2-5-location.md"
R_P4 = "repo:docs/research/pilot-sp-sp2-5-p4-territorial.md"
R_P5 = "repo:docs/research/pilot-sp-sp2-5-p5-supply.md"
R_SP1C = "repo:docs/research/pilot-sp-sp1c.md"
R_SP2 = "repo:docs/research/pilot-sp-sp2.md"

NOT_RESEARCHED = "Not researched in SP-2.5 P1 to P5; only the candidate sources of the central register exist"


def _row(st: str, res: str, **kw: str) -> dict[str, str]:
    base = {
        "secondary_states": "",
        "source_and_url": "",
        "reading_grade": "",
        "licence_and_restrictions": "",
    }
    base.update(kw)
    base.update({"acquisition_state": st, "resolution": res})
    return base


CANDIDATE_GRADE = "candidate; not read"
NR_LIC = "not checked"
COST_VAL = "Source with base year, technology, geography and unit; two independent sources if possible"

OVERLAY: dict[str, dict[str, str]] = {
    "SP2-P-001": _row(
        "requires_request",
        "external_response",
        current_value_or_state="absent; no public value",
        evidence_available="P1: no public source gives receiving capacity, pressure, temperature, inlet specification, flow or intermediate storage at REPLAN. A Paraná Basin storage hub is under study (press, 27/10/2025, REPLAN cited as a potential emitter). The Petrobras/SGB cooperation term concerns saline-aquifer storage, not receipt at a refinery. The only approved pilot is in Rio de Janeiro.",
        source_and_url="p1_replan: OGCI Rio de Janeiro CCS hub; MME CCUS workshop (Petrobras experience; ANP regulation); SGB-Petrobras cooperation term 0050.0124843.23.9 (URLs not recorded in the P1 provenance file)",
        reading_grade="P1 research; read depth not recorded; no value found",
        licence_and_restrictions="public institutional documents; terms not checked",
        what_is_blocked="Delivery limit at the sink: the required flow at the destination cannot be read as a capacity requirement; flow optimisation (stage 3), the techno-economic stage and any route selection that depends on a receiving point",
        candidate_sources="Petrobras/REPLAN (formal enquiry); ANP facility authorisations [candidates, not verified]",
        validation_method="Written statement from the operator with date, scope and conditions",
        next_action="Enquiry C-01 (NOT_SENT). Keep exploratory runs with REPLAN as a geographic reference only",
        evidence_refs=f"{P1}; {R_SP2}",
    ),
    "SP2-P-002": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no specification adopted",
        evidence_available="P2: no measured composition of Brazilian fermentation CO2 in any source opened; limits in standards and projects are system-specific; DNV-RP-F104 (Edition 2026-11) recommends pipeline-specific requirements; ISO 27913:2024 scope and edition verified, protected content not accessed; Decreto 13.095/2026 fixes no composition; ANP Nota Técnica 0/2026 has no quality limit found by keyword search",
        source_and_url="p2_co2_stream: ANP Nota Técnica 0/2026 (CP/AP 18/2026); Northern Lights liquid specification (2025); NETL QGESS impurity parameters (2019); Porter et al. 2015; Gomes (UFRJ) HYSYS simulation; URLs in the P2 provenance file",
        reading_grade="OFFICIAL_SCOPE_AND_EDITION_VERIFIED (excerpts) for ISO and ANP; FULL_TEXT_REVIEWED for one cargo specification; SECONDARY_SOURCE for the simulation",
        licence_and_restrictions="ISO and DNV texts are protected; no numeric limit may be quoted from them without access",
        what_is_blocked="Conditioning, material, phase and corrosion limits; the choice of modes (stages 3, 4 and 5); no numeric limit is adopted",
        candidate_sources="ISO 27913 and DNV-RP-F104 (access to be obtained); capture owners; ANP; receiver specification [candidates, not verified]",
        validation_method="Receiver specification plus measured off-gas analysis from at least one plant, with method, date and laboratory",
        next_action="Enquiries C-02 (producers) and C-01 (receiver); obtain ISO 27913 under licence if the project accepts the cost",
        evidence_refs=f"{P2}; {R_SP2}",
    ),
    "SP2-P-003": _row(
        "internally_available",
        "partial",
        current_value_or_state="hypothetical: 0.85 low, 0.95 central, 1.00 high (scenario)",
        evidence_available="Scenario of SP-1c; P5 found no plant-level capture; the factors were not changed",
        source_and_url="repo: data/supply/sp1c/scenarios.csv; data/supply/sp1c/capture_factors.csv",
        reading_grade="repository, class C (scenario)",
        licence_and_restrictions="project data",
        what_is_blocked="Nothing at the exploratory stage (three scenarios bracket it); any claim of an operational captured volume",
        candidate_sources="Capture owners; study team to justify values [candidates, not verified]",
        validation_method="Plant capture design or measured capture efficiency",
        next_action="Keep as scenarios; revisit only with plant data from C-02",
        evidence_refs=f"{R_SP1C}; {R_P5}",
    ),
    "SP2-P-004": _row(
        "requires_request",
        "external_response",
        current_value_or_state="absent; no observed factor per plant",
        evidence_available="P5: no plant availability or stop schedule in any public source read",
        source_and_url="p5_supply: ANP production metadata (state level only); ANP capacity dictionary",
        reading_grade="L1 official metadata read; no plant value",
        licence_and_restrictions="ANP open data; no dataset licence found (SP-1c)",
        what_is_blocked="Flow optimisation (stage 3) and the techno-economic stage: uptime of capture",
        candidate_sources="Capture owners; plant operators [candidates, not verified]",
        validation_method="Operator-declared outage record over at least three harvests",
        next_action="Enquiry C-02 (NOT_SENT)",
        evidence_refs=f"{P5}; {R_P5}",
    ),
    "SP2-P-005": _row(
        "requires_request",
        "external_response",
        current_value_or_state="absent; not applied in SP-1c",
        evidence_available="P5 and P2: nothing for any Brazilian plant; only a simulation of gas treatment (secondary source)",
        source_and_url="p2_co2_stream: Gomes (UFRJ) HYSYS simulation",
        reading_grade="SECONDARY_SOURCE (thesis, excerpts)",
        licence_and_restrictions="academic work; cite",
        what_is_blocked="Net CO2 delivered by each plant; stages 3 and 5",
        candidate_sources="Capture owners; technology suppliers [candidates, not verified]",
        validation_method="Mass balance of the gas train from the operator or the supplier",
        next_action="Enquiry C-02 (NOT_SENT)",
        evidence_refs=f"{P2}; {R_P5}",
    ),
    "SP2-P-006": _row(
        "internally_available",
        "partial",
        current_value_or_state="estimated: central total 8,857.801 kt/yr over 143 facilities (class C)",
        evidence_available="State production (ANP 2021 to 2025) split by authorised hydrated capacity. P5: per-plant production is not public; the SP-1c values were reviewed and not changed",
        source_and_url="repo: data/supply/sp2/balance_annual.csv; ANP open data (production by state; capacity by CNPJ)",
        reading_grade="L1 (ANP metadata and dictionary); estimate class C",
        licence_and_restrictions="federal open data; no dataset licence found; non-commercial research with citation for the inventory",
        what_is_blocked="Observed per-plant supply; ranking among plants; flow optimisation uses an estimate, not an observation",
        candidate_sources="ANP (Simp declarations, aggregated); plant operators [candidates, not verified]",
        validation_method="Observed monthly production per plant for at least three harvests",
        next_action="Enquiries C-02 and C-03 (NOT_SENT); no change to the estimate",
        evidence_refs=f"{P5}; {R_P5}; {R_SP1C}",
    ),
    "SP2-P-007": _row(
        "internally_available",
        "partial",
        current_value_or_state="hypothetical: state seasonal profile (July 1.87 x mean month); not plant specific",
        evidence_available="State monthly profile (ANP 2021 to 2025); P5 found no plant profile",
        source_and_url="repo: data/supply/sp2/balance_july_vs_annual.csv; data/supply/sp1c/seasonal_profile.csv",
        reading_grade="repository, class C",
        licence_and_restrictions="project data",
        what_is_blocked="Plant-level monthly flows; peak design of branches (stage 3)",
        candidate_sources="Plant operators; ANP/UNICA series [candidates, not verified]",
        validation_method="Monthly production per plant",
        next_action="Enquiry C-02 (NOT_SENT)",
        evidence_refs=f"{R_P5}; {R_SP1C}",
    ),
    "SP2-P-008": _row(
        "not_found",
        "partial",
        secondary_states="requires_request (producers and ANP)",
        current_value_or_state="P3 result: 0 class A, 0 class B, 1 class C (Clementina, diagnostic only), 10 class D; the parcel of 435.404 kt/yr (4.9% of the central supply) stays in the state balance, outside the spatial network. The central register row is unchanged (absent)",
        evidence_available="All 11 CNPJs resolved in the federal register (identity and rural address only); no official position found; a secondary point for Dois Córregos equals an already located unit and was not attributed; cadastral status kept apart from supply",
        source_and_url="p3_locations: CNPJ register through BrasilAPI (secondary mirror), ANP dynamic map page, GEM pages; URLs in the evidence tables",
        reading_grade="P3 classes (A official unambiguous, B official plus independent confirmation, C secondary, D not located); ADR-0021",
        licence_and_restrictions="company registry fields only; secondary mirror, not an official service",
        what_is_blocked="Any ranking or comparison that includes the 11 producers; stage 3 flows from them. The exploratory stage may run on the 132 located facilities",
        candidate_sources="ANP producer register; plant operators; IPR/PUCRS platform; MAPA mill register [candidates, not verified]",
        validation_method="Official or operator-declared coordinate with independent confirmation (class A or B)",
        next_action="Enquiries C-02 and C-03 (NOT_SENT); never infer a position from a municipality or a head office",
        evidence_refs=f"{P3}; {R_P3}; repo:docs/decisions/ADR-0021-sp2-5-classes-de-localizacao-e-governanca-de-parametros-editaveis.md",
    ),
    "SP2-P-009": _row(
        "internally_available",
        "resolved",
        current_value_or_state="pending: 29 facilities without an estimate (21 inventory units without an ANP match, 8 without ANP authorisation in 12/2025)",
        evidence_available="The 29 are identified and carry zero supply by rule; none was given a value. Resolved here means identified, not estimated",
        source_and_url="repo: data/supply/sp1c/facilities.csv; data/supply/sp1c/coverage.csv",
        reading_grade="repository, class D",
        licence_and_restrictions="project data",
        what_is_blocked="Nothing at the exploratory stage; the missing supply of these units is a known understatement",
        candidate_sources="IPR/PUCRS; ANP [candidates, not verified]",
        validation_method="Per-unit confirmation of operation and authorisation",
        next_action="No action unless the enquiries return data",
        evidence_refs=f"{R_SP1C}; {R_P5}",
    ),
    "SP2-P-010": _row(
        "internally_available",
        "resolved",
        current_value_or_state="absent; excluded from the base case by decision",
        evidence_available="The inventory has cogeneration power per unit but its method is not documented; the stream is flue gas and is kept apart from fermentation CO2. Resolved here means excluded, not quantified",
        source_and_url="repo: data/supply/sp1c/facilities.csv (cogeneration columns)",
        reading_grade="repository; method not documented",
        licence_and_restrictions="non-commercial research with citation (inventory)",
        what_is_blocked="Any case that includes cogeneration CO2; none is planned",
        candidate_sources="Plant operators [candidates, not verified]",
        validation_method="Operator emission data for the boiler or turbine stack",
        next_action="None for the base case; do not reopen without a decision record",
        evidence_refs=f"{R_SP1C}; {R_P5}",
    ),
    "SP2-P-011": _row(
        "internally_available",
        "partial",
        current_value_or_state="hypothetical: SP-2.4 uses uniform what-if limits; no design capacity",
        evidence_available="Sensitivity runs in SP-2.4 with hypothetical capacities, labelled as such; no pipeline design exists",
        source_and_url="repo: data/supply/sp2/README.md; docs/research/pilot-sp-sp2.md",
        reading_grade="repository, hypothetical",
        licence_and_restrictions="project data",
        what_is_blocked="Feasibility of any segment; stage 3 optimisation with real limits; stage 5",
        candidate_sources="Pipeline designer or operator (Transpetro, other); CO2 pipeline design standards [candidates, not verified]",
        validation_method="Design basis from a designer or operator for a stated flow, diameter and pressure",
        next_action="Keep the what-if runs labelled; define design basis with 012 and 013",
        evidence_refs=R_SP2,
    ),
    "SP2-P-012": _row(
        "not_found",
        "absent",
        current_value_or_state="absent; no design",
        evidence_available="No CO2 pipeline design for SP exists in any source read",
        candidate_sources="Pipeline designer [candidate, not verified]",
        what_is_blocked="Capacity, pressure drop, cost: stages 3 and 5",
        validation_method="Hydraulic design for a stated flow and phase",
        next_action="Decide whether the study will adopt a design basis; no value to be invented",
        evidence_refs=R_SP2,
    ),
    "SP2-P-013": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no design",
        evidence_available="P2: DNV-RP-F104 and ISO 27913 cover dense and gas phase pipelines; no design for SP",
        source_and_url="p2_co2_stream provenance (DNV page read for scope and edition only)",
        reading_grade="OFFICIAL_SCOPE_AND_EDITION_VERIFIED; no number quoted",
        licence_and_restrictions="standards are protected",
        what_is_blocked="Phase, compression and cost: stages 3 and 5",
        candidate_sources="Pipeline designer; DNV-RP-F104; ISO 27913 [candidates, not verified]",
        validation_method="Design basis of one pipeline, with phase diagram for the adopted stream",
        next_action="Depends on 002 and 012",
        evidence_refs=P2,
    ),
    "SP2-P-014": _row(
        "internally_available",
        "resolved",
        current_value_or_state="estimated: edge lengths as built in SP-2.3 (class C)",
        evidence_available="Lengths come from the recorded network; they are cartographic lengths, not routed engineering lengths. Resolved here means sufficient for the exploratory stage",
        source_and_url="repo: data/supply/sp2/network (partly local); network_manifest.json",
        reading_grade="repository, class C",
        licence_and_restrictions="derived from third-party layers; their redistribution terms are in the SP-1b closure report and are not restated here",
        what_is_blocked="Route length for cost and selection stays an estimate until a route is designed",
        candidate_sources="Pipeline designer [candidate, not verified]",
        validation_method="Designed route length",
        next_action="None now",
        evidence_refs=R_SP2,
    ),
    "SP2-P-015": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value for SP",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Techno-economic evaluation (stage 5) and any cost-based route selection",
        candidate_sources="EPE, ANP and published CO2 pipeline cost studies (base year, technology and geography to be checked) [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Targeted source search when stage 5 is opened; never reuse a foreign figure without conversion and a label",
        evidence_refs=R_SP2,
    ),
    "SP2-P-016": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value for SP",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Techno-economic evaluation (stage 5)",
        candidate_sources="EPE, ANP and published studies [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="As 015",
        evidence_refs=R_SP2,
    ),
    "SP2-P-017": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no design",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Energy and cost of compression and pumping (stages 3 and 5)",
        candidate_sources="Pipeline designer; compressor suppliers [candidates, not verified]",
        validation_method="Design basis with inlet and outlet conditions",
        next_action="Depends on 002, 012 and 013",
        evidence_refs=R_SP2,
    ),
    "SP2-P-018": _row(
        "candidate_not_verified",
        "absent",
        secondary_states="requires_request (INCRA/SFB terms)",
        current_value_or_state="absent; fundiary layers not obtained",
        evidence_available="P4: SIGEF and CAR pages could not be read (empty client-side shells); the open licence appears only in search summaries; no easement basis for CO2 pipelines found",
        source_and_url="p4_territorial: dados.gov.br SIGEF, Acervo Fundiário and CAR pages (shells, not read)",
        reading_grade="not read; L3 summaries only",
        licence_and_restrictions="Creative Commons Attribution reported by search summaries only; not verified",
        what_is_blocked="Route selection and the techno-economic stage; not the exploratory generation",
        candidate_sources="INCRA (Acervo Fundiário, SIGEF); SFB (CAR); state land agencies [candidates, not verified]",
        validation_method="Read the official terms and metadata; check geometry coverage and date",
        next_action="Enquiry C-10 (NOT_SENT); then read the portal metadata",
        evidence_refs=f"{P4}; {R_P4}",
    ),
    "SP2-P-019": _row(
        "candidate_not_verified",
        "partial",
        secondary_states="restricted (CANIE cave records); requires_request (CECAV, Fundação Florestal, CETESB, IPHAN, CPLA)",
        current_value_or_state="absent per segment; evidence recorded per network (P4)",
        evidence_available="P4 read official texts (CONAMA 428, 473 and 508; IN MMA 2/2017; Portaria Interministerial 60/2015; CETESB 017/2026). The networks cross 21 conservation units, 1.4 km of indigenous land and 0.1 km of quilombola territory (scenario W1) and 2 cave-record cells. No proven legal prohibition was established; no weight was created",
        source_and_url="p4_territorial: _provenance.csv lists each URL, date, size and SHA-256",
        reading_grade="official texts read (L1) for the norms; L2 for services; L3 or not read for SIGEF, CAR, plans and buffer zones",
        licence_and_restrictions="CNUC polygons CC BY at resource level; FUNAI citation of source; IPHAN GeoServer declares no terms; CANIE restricted; DataGEO licence not located",
        what_is_blocked="Route selection and the techno-economic stage; not the exploratory generation, where layers are context only",
        candidate_sources="ICMBio/CECAV; Fundação Florestal; CETESB; IPHAN; FUNAI; CPLA/DataGEO [candidates, not verified]",
        validation_method="Per-segment confirmation by the competent body; plan and buffer-zone act of each crossed unit; cave relevance study",
        next_action="Enquiries C-05 to C-09 (NOT_SENT)",
        evidence_refs=f"{P4}; {R_P4}",
    ),
    "SP2-P-020": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; used only as a geographic reference",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Reuse of existing strips for routing (stage 2 selection, stage 5)",
        candidate_sources="Duct owners (Transpetro and others); ANP [candidates, not verified]",
        validation_method="Written position of the strip owner and the applicable regulation",
        next_action="Include in enquiry C-04 only if the project wants the reuse scenario",
        evidence_refs=R_SP2,
    ),
    "SP2-P-021": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; none identified",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Multimodal stage (4) and stage 5",
        candidate_sources="Terminal operators; study team [candidates, not verified]",
        validation_method="Terminal capacity and cost from the operator",
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-022": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Multimodal stage (4) and stage 5",
        candidate_sources="Terminal and transport operators [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-023": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Road mode in stages 4 and 5",
        candidate_sources="Transport operators; ANTT [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-024": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Rail mode in stages 4 and 5",
        candidate_sources="Rail concessionaires; ANTT [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-025": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; navigability for the SP interior not assessed",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Waterborne mode in stages 4 and 5",
        candidate_sources="Waterway authorities; ANTAQ [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-026": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no sourced value",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Liquefaction for the non-pipeline modes (stages 4 and 5)",
        candidate_sources="Technology suppliers [candidates, not verified]",
        validation_method=COST_VAL,
        next_action="Open only when stage 4 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-027": _row(
        "requires_request",
        "external_response",
        current_value_or_state="absent; REPLAN is a geographic reference only",
        evidence_available="P1: no document defines what happens to the CO2 after REPLAN; the storage hub in the Paraná Basin is only a study",
        source_and_url="p1_replan documents (see SP2-P-001)",
        reading_grade="P1 research; no value found",
        licence_and_restrictions="public institutional documents; terms not checked",
        what_is_blocked="Destination of the flow after REPLAN: stage 3 and stage 5",
        candidate_sources="Petrobras and the study team [candidates, not verified]",
        validation_method="Written statement of the operator or a project decision of the study owner",
        next_action="Enquiry C-01 (NOT_SENT); or a documented project assumption under ADR-0021",
        evidence_refs=f"{P1}; {R_SP2}",
    ),
    "SP2-P-028": _row(
        "not_found",
        "absent",
        current_value_or_state="absent; no schedule",
        evidence_available="No schedule exists in any source read",
        what_is_blocked="Ramp-up and the investment timeline (stage 5)",
        candidate_sources="Plant operators; study team [candidates, not verified]",
        validation_method="Project decision recorded with its basis",
        next_action="Treat as a study assumption; govern it as an editable parameter (ADR-0021)",
        evidence_refs=R_SP2,
    ),
    "SP2-P-029": _row(
        "candidate_not_verified",
        "absent",
        current_value_or_state="absent; no adopted value",
        evidence_available=NOT_RESEARCHED,
        reading_grade=CANDIDATE_GRADE,
        licence_and_restrictions=NR_LIC,
        what_is_blocked="Net present value and levelised cost (stage 5)",
        candidate_sources="Study team; public planning references [candidates, not verified]",
        validation_method="Adopted value with its source, year and scope; sensitivity range",
        next_action="Decide with the study owner when stage 5 is opened",
        evidence_refs=R_SP2,
    ),
    "SP2-P-030": _row(
        "not_found",
        "absent",
        current_value_or_state="absent; no rule defined",
        evidence_available="No rule exists in any source read",
        what_is_blocked="Allocation of shared trunk cost (stages 2 and 5)",
        candidate_sources="Study team; future consortium [candidates, not verified]",
        validation_method="Rule adopted with its basis",
        next_action="Decide when shared trunks enter the comparison",
        evidence_refs=R_SP2,
    ),
    "SP2-P-031": _row(
        "candidate_not_verified",
        "partial",
        secondary_states="requires_request (ANP)",
        current_value_or_state="pending; under review, no confirmed reading adopted",
        evidence_available="P2 read in part Decreto 13.095/2026 (arts 2, 7 and 10; it states no numeric CO2 composition) and ANP Nota Técnica 0/2026 (excerpts); Lei 14.993/2024 and Res. ANP 859/2024 only listed on the ANP page. P4 found no easement or licensing basis specific to CO2 pipelines",
        source_and_url="p2_co2_stream: ANP Nota Técnica 0/2026 (CP/AP 18/2026), URL in the P2 provenance file; Planalto text of Decreto 13.095/2026 opened through a web reader",
        reading_grade="OFFICIAL_SCOPE_AND_EDITION_VERIFIED (read in part)",
        licence_and_restrictions="official public texts",
        what_is_blocked="Authorisation, open access and cost-sharing assumptions in stage 5",
        candidate_sources="ANP; legal counsel [candidates, not verified]",
        validation_method="Full reading of the decree, Lei 14.993/2024 and the ANP rules by a legal reviewer",
        next_action="Enquiry C-04 (NOT_SENT); do not issue a legal opinion in the project",
        evidence_refs=f"{P2}; {R_P4}",
    ),
}

CONSULT_COLUMNS = [
    "consultation_id", "recipient_entity", "recipient_address", "subject", "related_params",
    "justification", "draft_questions", "full_draft", "status", "sent_date", "response_status",
]  # fmt: skip
ADDR = "not set: confirm from the institution's own page before any sending"
CONSULTATIONS: list[dict[str, str]] = [
    {
        "consultation_id": "C-01",
        "recipient_entity": "Petrobras (operator of REPLAN)",
        "subject": "Receipt of CO2 at REPLAN and destination after REPLAN",
        "related_params": "SP2-P-001;SP2-P-002;SP2-P-027",
        "justification": "P1: no public document gives capacity, inlet specification or destination",
        "draft_questions": "Is there a plan or capacity to receive CO2 at REPLAN? Which inlet conditions and specification? Is there a destination or storage after REPLAN? How do the hub studies relate to it?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-02",
        "recipient_entity": "Ethanol producers (one enquiry per current legal entity)",
        "subject": "Production, availability, gas train and capture of fermentation CO2",
        "related_params": "SP2-P-002;SP2-P-003;SP2-P-004;SP2-P-005;SP2-P-006;SP2-P-007;SP2-P-008",
        "justification": "P2, P3 and P5: only the producers hold measured composition, plant production, outages and positions; some are in recovery or sale, so the current entity must be confirmed",
        "draft_questions": "Monthly production for three harvests; share vented, sold or captured; planned capture; stop months; off-gas analyses; coordinates of the installation; current legal entity",
        "full_draft": R_P5 + " section 6; P2 findings section 5",
    },
    {
        "consultation_id": "C-03",
        "recipient_entity": "ANP (information service)",
        "subject": "Aggregated monthly ethanol production by authorised producer",
        "related_params": "SP2-P-006;SP2-P-008",
        "justification": "P5: the public series is by state; the dictionary shows capacity is not production",
        "draft_questions": "Can monthly production by authorised producer from Simp declarations be provided, aggregated or anonymised, for São Paulo and five years? Conditions of use? Are 12/2025 registrations in ownership transfer flagged?",
        "full_draft": R_P5 + " section 6",
    },
    {
        "consultation_id": "C-04",
        "recipient_entity": "ANP (regulation of CO2 transport)",
        "subject": "Quality requirements, authorisation and shared infrastructure for CO2 pipelines",
        "related_params": "SP2-P-002;SP2-P-020;SP2-P-031",
        "justification": "P2 and P4: no quality specification and no easement or licensing basis specific to CO2 pipelines were found",
        "draft_questions": "Will ANP set CO2 stream quality requirements for pipelines? Which authorisation steps apply under Decreto 13.095/2026? May existing pipeline strips be reused?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-05",
        "recipient_entity": "CPLA / SIMA (DataGEO-SP)",
        "subject": "Terms of use and redistribution of DataGEO layers",
        "related_params": "SP2-P-019",
        "justification": "P4 and SP-1b: no redistribution licence was located for the drainage and cave layers used",
        "draft_questions": "What licence applies to the CPLA drainage, caves and conservation layers? May derived statistics be published?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-06",
        "recipient_entity": "ICMBio / CECAV",
        "subject": "CANIE status, terms and position accuracy",
        "related_params": "SP2-P-019",
        "justification": "P4: SP-1b kept CANIE restricted; two network cells have cave records; relevance is unknown",
        "draft_questions": "May CANIE positions be used and cited? What is their accuracy? Is there a relevance classification for the records near the two crossed cells?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-07",
        "recipient_entity": "Fundação Florestal (state conservation units)",
        "subject": "Management plans and buffer zones of the crossed units",
        "related_params": "SP2-P-019",
        "justification": "P4: the networks cross 21 units; the plans page lists no unit in its static content",
        "draft_questions": "For each listed unit: is there an approved management plan and a delimited buffer zone, and in which act?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-08",
        "recipient_entity": "CETESB",
        "subject": "Licensing of a CO2 pipeline and application of CONAMA 428 art. 5",
        "related_params": "SP2-P-019;SP2-P-031",
        "justification": "P4: Resolução CETESB 017/2026 is procedural and silent on CO2 pipelines and conservation units",
        "draft_questions": "Does a CO2 pipeline require EIA/RIMA in São Paulo? Which body licenses it? How does CETESB apply art. 5 of CONAMA 428 as amended by Res. 508/2025?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-09",
        "recipient_entity": "IPHAN",
        "subject": "Terms of the SICG GeoServer layers",
        "related_params": "SP2-P-019",
        "justification": "P4: the service declares empty Fees and AccessConstraints; silence is not permission",
        "draft_questions": "What terms apply to SICG:sitios and SICG:sitios_pol? Can screening results be published?",
        "full_draft": "not written; questions only",
    },
    {
        "consultation_id": "C-10",
        "recipient_entity": "INCRA (Acervo Fundiário, SIGEF) and SFB (CAR)",
        "subject": "Terms of use and redistribution of parcel and CAR geometry",
        "related_params": "SP2-P-018",
        "justification": "P4: the portal pages could not be read; the licence appears only in search summaries",
        "draft_questions": "What licence applies to the SIGEF and CAR geometry? Is derived use in a public study allowed?",
        "full_draft": "not written; questions only",
    },
]


def build_register() -> list[dict[str, str]]:
    with CENTRAL.open(encoding="utf-8", newline="") as handle:
        central = list(csv.DictReader(handle))
    rows: list[dict[str, str]] = []
    for src in central:
        ov = OVERLAY[src["param_id"]]
        row = {k: src[k] for k in INHERITED}
        row["candidate_sources"] = (
            ov.get("candidate_sources") or src["potential_sources"]
        )
        for key in CURATED:
            if key != "candidate_sources":
                row[key] = ov.get(key, "")
        rows.append(row)
    return rows


def _write(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build_consultations() -> list[dict[str, str]]:
    return [
        {**row, "recipient_address": ADDR, "status": "NOT_SENT", "sent_date": "",
         "response_status": "none"}
        for row in CONSULTATIONS
    ]  # fmt: skip


def main() -> None:
    _write(REGISTER_OUT, COLUMNS, build_register())
    _write(CONSULT_OUT, CONSULT_COLUMNS, build_consultations())


if __name__ == "__main__":
    main()
