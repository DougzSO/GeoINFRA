# SP-2.5 / P3 — location of the 11 ANP producers without coordinates

Date: 2026-12-15. Status: closed for this round; nothing published, nothing committed.
Scope: parameter SP2-P-008. SP-1b, SP-1c and SP-2.1 to SP-2.4 were not reopened, and no
supply value, network or hash was changed.

## 1. Result

None of the 11 facilities has a position that can enter the spatial graph. The round
ended with **0 class A, 0 class B, 1 class C and 10 class D**. This is a valid result:
the 11 stay in the state aggregate balance (435.404 kt/yr central, 4.9 % of the state
supply) and outside the route analysis.

| Facility (municipality) | Evidence quality | Location status | Coordinate (A/B only) | Indicative distance to `shared_ibge_P` | Consequence for integration |
|---|---|---|---|---|---|
| Parapuã | registry address only | D, not located | none | not computed | outside the graph |
| Dois Córregos (Raízen) | candidate point rejected | D, not located | none | not computed | outside the graph |
| Capivari (Raízen) | registry address only | D, not located | none | not computed | outside the graph |
| Ibirarema | registry address only | D, not located | none | not computed | outside the graph |
| Clementina | one secondary point | **C, approximate** | none | about 33.1 km (about 5.0 km to `union_ibge_P`) | diagnostic only; a branch would be needed; no edge created |
| Lucélia | registry address only | D, not located | none | not computed | outside the graph |
| Severínia | registry address only | D, not located | none | not computed | outside the graph |
| Sertãozinho | registry address only | D, not located | none | not computed | outside the graph |
| Itaí | registry address only | D, not located | none | not computed | outside the graph |
| Avaré | registry address only | D, not located | none | not computed | outside the graph |
| Leme | registry address only | D, not located | none | not computed | outside the graph |

Supply by class (central scenario, SP-1c values copied unchanged): C 42.893 kt/yr,
D 392.511 kt/yr; sum 435.404 kt/yr, equal to the parcel of `sp2_balance.csv` within its
one-decimal rounding (low 366.091 against 366.1; central 435.404 against 435.4; high
496.270 against 496.3).

Addresses, CNPJs, URLs, hashes and the evidence list are in the local registers
(section 7), not in this table.

## 2. Rules applied

- **Classes.** A: official point or geometry identifying the industrial unit
  unambiguously. B: official address geocoded plus an independent confirmation that the
  point is the industrial complex. C: secondary or incomplete evidence (diagnosis only).
  D: not located. A and B need an attributed point **and** a recorded independent
  confirmation; without it a point is demoted to C.
- **Not accepted as a position:** municipal centroids, head-office or office
  coordinates, arbitrary points in the municipality, positions inferred from a name.
- **Cell.** The 500 m cell comes from `Model.cell` (SP-1b rule) through the SP-2.3
  helpers. `Model.cell` snaps silently to the nearest domain cell, so the distance from
  the point to the cell centre is recorded. The original coordinate is never moved. The
  cell is a computational representation, not proof of a physical connection or of
  access to a corridor.
- **Duplicate guard (new, found in this round).** A candidate point within one cell
  (500 m) of an inventory unit that is already located cannot be told apart from that
  unit and is not attributed.
- **Proximity.** A and B would receive a distance as potential integration; C only an
  indicative diagnostic; D none. Distances use the SP-2.3 `edges.csv` (cell-centre
  segments of `shared_ibge_P`, `shared_ana_P`, `shared_cpla_P`, `union_ibge_P`), not the
  NPZ arrays.

## 3. What the search found

- **Identity.** All 11 CNPJ keys resolve in the federal registry (read through the
  BrasilAPI mirror). The establishment addresses are rural (farm name or highway and
  kilometre), without number or coordinate. The two Raízen records are different
  establishments (Fazenda Santo Antonio and Fazenda Bom Retiro), which keeps them apart
  but does not locate them.
- **Dois Córregos.** A secondary source (Global Energy Monitor) lists a point for a
  "Dois Córregos power station". It equals, to four decimals, the coordinate of the
  inventory unit SP-IPR4-150 (Cereale), which is already located and already in the
  SP-2.3 network. The point cannot be attributed to the Raízen establishment; doing so
  would risk counting one location twice. It is kept as evidence, with the coincidence
  recorded, and the facility is class D.
- **Clementina.** The same source lists a point about 33 km from the nearest located
  inventory unit, so no coincidence was found. It stays class C: the source does not state
  its own origin or accuracy, and its identity is tied to the name and municipality, not
  to the CNPJ.
- **Official sources.** A limited search of CETESB notices and of the ANP producer map
  found no coordinate. The ANP map is an embedded dashboard; its contents were not
  extracted. Three inventory units in Capivari, Ibirarema and Sertãozinho are possible
  counterparts by municipality only; their names differ from the ANP producers, so they
  are recorded as unassigned candidates.
- Nothing more is planned for these facilities in this round. A position checked by the
  project lead, with the checker identified, can be added later as evidence.

## 4. Cadastral situation and operation (kept apart from supply)

Registry situation is an administrative fact with a reference date, not evidence of
operation. The registers carry separate fields (`cadastral_situation`,
`cadastral_situation_date`, `operation_evidence`, `operation_note`).

- Iracema (Itaí): situation INAPTA since 2024-08-26. This does not prove that the
  physical plant stopped.
- Furlan (Avaré): press items reported that operation of the unit passed to another
  group in 2026 (search snippets, not opened). Owner, operator and installation are
  kept separate; no capacity or supply moves between companies.
- Severínia: a 2022 press item reported a temporary halt; the present state is not
  verified.
- Three producers carry a judicial-recovery mark in their registry name.

SP-1c values and scenarios stay as published (class C, ANP authorised capacity).

## 5. Consequences for the graph and the next stages

- The SP-2.3 graph is unchanged: no node, edge, cell or hash was altered. The four
  networks keep their recorded hashes (`edges.csv` equals the SP-2.3 manifest).
- Spatial supply is still the 132 located facilities (8422.397 kt/yr central). The 11
  stay in the aggregate (435.404 kt/yr). Nothing here makes them "located supply".
- Clementina, if ever verified as A or B, would not join any existing tree: it lies
  about 33 km from the three shared variants. A branch would be a new alternative with
  its own cost, constraints and parameters, to be modelled in stage 2, never inferred
  from proximity.
- Stage 2 (alternative routes) may still run in its exploratory form on the 132 located
  facilities. Any comparison that includes the 11 stays blocked by SP2-P-008.

## 6. Status of SP2-P-008

| Aspect | State on 2026-12-15 |
|---|---|
| Parameter | partially filled in the sense of evidence, **not filled** for use: 0 of 11 positions usable |
| Located (A or B) | 0 |
| Approximate (C) | 1 (Clementina), diagnostic only |
| Not located (D) | 10 |
| Verified sources | federal registry address (identity only); no official position source |
| Insufficient evidence | all 11 for graph use |
| Still depends on it | any ranking or comparison that includes the 435.404 kt/yr parcel; stage 3 flows at the destination |
| Central register | `missing_parameters.csv` is **not edited** in this round (it is referenced by earlier results); the status above is carried here and in the acquisition register planned for the SP-2.5 acquisition plan |

## 7. Products (local, listed in `.gitignore`)

`data/supply/sp2/locations/`: `facility_location_register.csv`,
`facility_location_evidence.csv`, `facility_network_proximity.csv` (4 rows, Clementina
only), `facility_location_summary.csv`, `facility_locations_manifest.json`, the
hand-written `evidence_input.csv` and a README. Code: `scripts/build_sp2_locations.py`;
tests: `tests/test_sp2_locations.py`. Raw registry and source files, with SHA-256, stay
in `D:\Douglas\GeoINFRA_data\sp2_5_docs\p3_locations\`. No coordinate or derived table
is published.

## 8. Validation

Full suite 487 passed (including 11 new tests: classification rules, distance
geometry, unique ids, supply unchanged and reconciled, coordinates follow the class, no
centroid or head-office point, proximity only where allowed, duplicate guard, networks
untouched, manifest hashes). `ruff check .` clean. Hugo build not run: no `site/` file
changed.

## 9. Open points

1. Positions checked visually or from an official source by the project lead (identify
   the checker) for any of the 11.
2. Terms of use of the ANP producer map before any extraction.
3. Licence of the Global Energy Monitor data (not stated on the pages read); local
   diagnostic use only until clarified.
