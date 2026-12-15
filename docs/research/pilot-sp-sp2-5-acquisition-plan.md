# SP-2.5 — Acquisition plan for the 31 parameters

Status: consolidation of P1–P5, 15/12/2026. Local only; nothing committed, published or sent.

## 1. What this document is

The central register (`data/supply/sp2/missing_parameters.csv`) says **what is missing and why it
matters**. It is read-only here and was not changed. The acquisition register says **how each
parameter can be obtained, from whom, and in what state the search stands**. It is independent
of the central register: it inherits identifiers, names, value status, priority, impact, stage
and responsible entity from it (a test checks they are identical) and adds the acquisition
fields.

| File | Content |
| --- | --- |
| `data/supply/sp2/acquisition/acquisition_register.csv` | 31 rows, 22 columns |
| `data/supply/sp2/acquisition/consultations_register.csv` | 10 enquiry drafts, all `NOT_SENT` |
| `scripts/build_sp2_acquisition.py` | builds both files; the curated fields live in its overlay |
| `tests/test_sp2_acquisition.py` | IDs, synchronisation, states, traceability, determinism |

To regenerate: `python scripts/build_sp2_acquisition.py`. Evidence references use `repo:` (a file
in this repository) or `D:` plus the folder of the SP-2.5 external evidence (`p1_replan`,
`p2_co2_stream`, `p3_locations`, `p4_territorial`, `p5_supply`), whose `_provenance.csv` files
hold URL, date, size and SHA-256.

## 2. Definitions

Acquisition state (one per parameter):

- `verified`: value or fact confirmed in a primary source and read in full.
- `candidate_not_verified`: a candidate source is known but not read to the needed level.
- `not_found`: searched in accessible sources without a result.
- `requires_request`: only an identified external party can answer.
- `internally_available`, `restricted`: used only as a note (`secondary_states`) or where the data
  exist in the project or have access limits.

Resolution (how far the parameter is from usable):

- `resolved`: enough for the stages that use it now, even if estimated or excluded by rule.
- `partial`: some usable evidence or scenario, not enough to close it.
- `absent`: nothing usable.
- `external_response`: answerable only by an external party.

## 3. Executive table

| Resolution | N | Parameters |
| --- | --- | --- |
| resolved | 3 | 009, 010, 014 |
| partial | 7 | 003, 006, 007, 008, 011, 019, 031 |
| external_response | 4 | 001, 004, 005, 027 |
| absent | 17 | 002, 012, 013, 015–018, 020–026, 028–030 |

Acquisition state: `candidate_not_verified` 16, `internally_available` 7, `requires_request` 4,
`not_found` 4. No parameter reaches `verified`; `restricted` appears only as a secondary note
(019). "Resolved" therefore means usable for the current stage, not confirmed by a primary source.

SP2-P-008 now records the definitive P3 result: **zero class A, zero class B, one class C
(Clementina, diagnostic only) and ten class D** among the 11 producers without coordinates. The
435.404 kt/yr of these producers (4.9 % of the state total) stays in the state balance **outside
the spatial network**. The central row still reads `absent`; this is intentional.

## 4. What each decision needs

The four decisions have different requirements. A gap that only prevents selection or an
operational conclusion does **not** block the generation of exploratory alternatives.

| Decision | Needs | Status |
| --- | --- | --- |
| (a) Generate exploratory alternatives | Located facilities (132), a destination label, candidate corridors, no weights | **Not blocked.** Outputs stay labelled exploratory. |
| (b) Compare alternatives | 008 (the 11 producers cannot be placed, so any comparison must state they are outside it); environmental exposure only as separate indicators (P4), never a score | Blocked only for claims that include the 11 producers |
| (c) Select a route | 001, 018, 019, 027, 008; for cost-based selection also 015, 016 | Blocked |
| (d) Optimise flows | Central stage-3 blocking list: 001, 002, 006, 008, 011, 012, 013, 027 | Blocked |

Stages 4 and 5 (non-pipeline modes and economics) additionally depend on 021–026, 028–030, which
are `absent` and have only candidate sources. No value was invented for them.

## 5. What can advance now, and what cannot

Can advance as exploratory work: generation of candidate corridors from the 132 located
facilities; reporting of P4 exposure as separate indicators; sensitivity of supply scenarios
using the class C estimates and the capture-factor scenarios, without changing them.

Remains blocked: any statement of an operational captured volume (004, 005, 006); receiving
capacity or destination use (001, 027); pipeline technical limits (011–013); legal feasibility of
a corridor (018, 019, 031); costs and economics (015–017, 022–030).

## 6. Enquiry register

Ten drafts, all `NOT_SENT`, with no address (each says to confirm it from the institution's own
page before any sending): C-01 Petrobras/REPLAN; C-02 producers; C-03 ANP information service;
C-04 ANP on CO₂ transport regulation; C-05 CPLA/SIMA; C-06 ICMBio/CECAV; C-07 Fundação Florestal;
C-08 CETESB; C-09 IPHAN; C-10 INCRA/SFB. A FUNAI enquiry was dropped because its data-use terms
are already stated in the source. Sending is the user's decision.

## 7. Limits

- Reading grades (L1–L4) are carried per row; L3 means a search summary or press item, not a
  read source.
- No legal opinion is given. P4 categories (proven prohibition, conservative planning distance,
  alert, absent information) are unchanged: no category 1 row, no category 2 row.
- The register records the state of the search on 15/12/2026; it is not a validation of any value.
