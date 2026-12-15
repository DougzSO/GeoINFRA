# SP-2.5 / P5 — supply and availability of the facilities (2026-12-15)

Scope: parameters SP2-P-003, 004, 005, 006, 007, 009 and 010 (capture, availability,
conditioning losses, supply per facility, seasonality, facilities without estimate,
cogeneration). The SP-1c supply was **reviewed, not changed**: no value in
`data/supply/sp1c/` or `data/supply/sp2/` was edited, no capture factor was altered, no
supply was moved between facilities, cogeneration stays outside the base case, and
`data/supply/sp2/missing_parameters.csv` and its generated matrix are untouched.

Documents and page captures are outside Git, in
`D:\Douglas\GeoINFRA_data\sp2_5_docs\p5_supply\` (`_provenance.csv`: URL, date, size,
SHA-256, status; failures included). Reading grade: **L1** official file read, **L2** official
page or service read in part, **L3** press or search summary only, **L4** not obtained.

## 1. Four kinds of evidence, kept apart

| Kind | What exists for the 172 installations | Reading |
|---|---|---|
| **Observed production** | ANP monthly ethanol production by **state**, month and product (anhydrous, hydrated), 2012 to 2026. Metadata read: columns are year, month, region, state, product and volume in m³. **No producer or plant column.** SP-1c used 2021 to 2025 (11.9 to 13.7 million m³/y). | L1 (metadata); the CSV was not downloaded again |
| **Authorised capacity** | ANP, per CNPJ, hydrated and anhydrous in m³/d, monthly since 2018. The ANP dictionary states it is the capacity **authorised** for the producer in the period, not production. SP-1c used 05/2022 (matching) and 12/2025 (scenarios). | L1 (dictionary) |
| **Class C estimate** | State total split by authorised hydrated capacity: 143 installations, 8,857.8 kt/y central (7,447.7 low; 10,096 high). Class D: 29 installations, no estimate. | repository, unchanged |
| **Hypothesis** | Capture fraction 0.85 / 0.95 / 1.00; the seasonal profile is the **state** profile (`peak_factor_scope`: "state profile, not plant specific"); cogeneration is not in the base case. | repository, unchanged |

The ANP panel and the open-data catalogue say the production figures come from agents'
declarations in the Simp system, but the published tables are aggregated. **No per-plant
production, utilisation or availability was found in any public source read.**

## 2. What was looked for, and what was found

| Information | Found | Who holds it |
|---|---|---|
| Effective production per plant | Not public. State series only. | Producers; ANP (Simp declarations) |
| Capacity utilisation | Not public per plant. Only the national idleness figure in a press-cited EPE note (37%, L3). | Producers |
| Operational availability (stops, outages) | Not public per plant; press mentions only (see section 3). | Producers |
| Seasonal profile | State monthly profile only (ANP 2021 to 2025, already in SP-1c). | Producers |
| Existing capture | **None found in SP.** No operating capture of fermentation CO2 and no food-grade recovery plant was found; not found is not proof of absence. | Producers; CO2 buyers |
| Planned capture | São Paulo announced on 10/06/2026 the first plant for capture and storage of carbon from cane ethanol, with an estimated investment of R$ 30 million, within a technology centre created with FAPESP, USP and the state environment secretariat. The article describes a research and prospecting first phase; **no site and no capture capacity** are stated. | Centre (CTCCSBio) |
| Treatment, conditioning, losses, own use | Nothing for any Brazilian plant. | Producers; technology suppliers |
| Current operational status | Cadastral and corporate facts only (section 3); status is not operation. | Producers |

Press (L3, search summaries; the pages were not saved): the 2025/26 São Paulo cane crop fell by 5.2% and the
ethanol from cane by 9.5% while ethanol from corn rose by 22.6% (Faesp/Conab, via press).
This is outside the 2021 to 2025 window used by SP-1c and changes nothing there; it is a
reason to keep the supply as a scenario.

## 3. Special conditions

**Judicial recovery.** 18 inventory records carry "EM RECUPERACAO JUDICIAL" in the name
registered at ANP. Twelve are class C and together hold **619.4 kt/y central (7.0%** of
8,857.8 kt); the other six are class D with no estimate. This marker is a registered name,
not the current legal state of each case.

**Cadastral status** (public company register through BrasilAPI, a secondary mirror, as in
P3; only company fields were kept, partner data were discarded). Queried: 24 distinct CNPJs
flagged for judicial recovery, no ANP authorisation in 12/2025 or repeated name. **Obtained
for 8; the other 16 were refused by the service (HTTP 429) and are not obtained.** Of the 8:
7 "ATIVA" and 1 "BAIXADA" (Irmãos Toniello, Sertãozinho, since 2022-07-01; no ANP
authorisation in 12/2025; class D, supply zero already). The special situation "recuperação
judicial" appears on the head-office record of three companies and not on their branch
records, so its absence on a branch does not mean the company is outside recovery. One
divergence: the ANP name for Londra (Itaí) says "em recuperação judicial" while the register
name does not; it is unresolved which one lags. In P3, Itaí's producer record was INAPTA
since 2024-08-26. **No closure or continuity is inferred from any of these registers.**

**Ownership and group.** The 143 installations with an estimate belong to 101 CNPJ roots
(21 records have no CNPJ). The largest group by name is Raízen: 23 installations under two
roots, **1,371.4 kt/y central (15.5%)**. In the press page saved (L3), Raízen filed in March 2026 the largest
extrajudicial recovery recorded in Brazil (about R$ 65.1 billion of financial debt) and sells
Caarapó (MS) to Adecoagro. Search summaries only (pages not saved) add the sale of Rio
Brilhante and Passatempo (MS) to Cocal and a Santa Elisa unit stopped for an indefinite time,
with no location confirmed. Whether any of the 23 São Paulo
installations is sold, leased or stopped was **not found**. A legal entity, an economic group
and a physical unit are different things, and the inventory and the ANP register match by
municipality and capacity, not by name: a crude textual check finds different leading
letters in 85 matched records, which is a reason for care, not a finding of error. A
search summary (page not saved) cites a 2026 recovery of the Arai Energy group, which includes
Aguapeí Agroenergia; the link to any inventory record was not checked.

**No transfer of supply.** Supply of a stopped, sold or recovering unit is not moved to
another. The same state total stays split by authorised capacity; units with no ANP
authorisation in 12/2025 (8) stay with zero.

## 4. Consequence for the parameters (proposal for the acquisition register)

| Id | State after P5 |
|---|---|
| 006 supply per facility | stays **estimated, class C**; per-plant production is not public; only producers or ANP (Simp) could improve it |
| 003 capture fraction | stays hypothetical (scenarios 0.85 / 0.95 / 1.00); no plant-level capture found |
| 004 availability, 005 losses | absent; only producers or technology suppliers |
| 007 seasonality | stays the state profile; no plant profile public |
| 009 facilities without estimate | 29 (21 unmatched inventory, 8 without ANP authorisation in 12/2025); unchanged |
| 010 cogeneration | stays outside the base case; not reopened |

None of this blocks the exploratory generation of alternative routes. It limits **flow
optimisation and any claim of operational capture volume**.

## 5. Not obtained or not read

CNPJ status of 16 flagged companies (service limit); the ANP capacity CSV (not downloaded
again; SP-1c already used 05/2022 and 12/2025); the RenovaBio dynamic panel (interactive,
not read); the MAPA fortnightly production reports (state aggregates, not read); court
records of each recovery; the Raízen securities-regulator filings (only press read).

## 6. Draft enquiry to producers and to ANP — status: NOT_SENT

Not sent. No recipient address was invented; each must be confirmed on the institution's own
page. If a producer is in recovery or in a sale, the enquiry goes to the current legal entity.

*To: [producer, to be confirmed]. Subject: information for a research study on CO2 from
ethanol fermentation in São Paulo.* The GeoINFRA research project is estimating, from public
data only, the CO2 that fermentation in São Paulo could supply to a pipeline study. For
installation [name, municipality, CNPJ] we ask, only if you can and wish to share them:
(1) ethanol production by month for the last three harvests (m³, anhydrous and hydrated);
(2) the share of fermentation CO2 that is vented, sold or already captured; (3) whether
capture or conditioning is planned, with year and capacity; (4) the months in which the plant
normally stops; (5) the current legal entity and operator. Aggregated or ranged values are
acceptable. Nothing will be published with your name without agreement.

*To: ANP (information service). Subject: access to aggregated production by producer.* Is it
possible to receive, for São Paulo and the last five years, monthly ethanol production by
authorised producer from Simp declarations, in aggregated or anonymised form, and what are
the conditions of use? Is the 12/2025 capacity listing consistent with the producers in
transfer of ownership?

## 7. Questions that remain without an answer

1. Production, utilisation and availability per plant (only producers).
2. Whether any São Paulo installation of the Raízen group changed owner or stopped.
3. Current legal state of each of the 18 recovery-flagged records, and of the 16 CNPJs not
   obtained.
4. Whether any fermentation CO2 is already captured or sold in São Paulo.
5. Site and capacity of the planned capture plant.
