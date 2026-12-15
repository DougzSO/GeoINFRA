# SP-1c — CO₂ supply register

Built by `scripts/build_sp1c_supply.py --root <external data root>` (inputs and
their SHA-256 in `manifest.json`). `capture_factors.csv`, `replan.csv` and
`quality_matrix.csv` are written by hand. Method and results:
[pilot-sp-sp1c.md](../../../docs/research/pilot-sp-sp1c.md).

| File | Content |
|---|---|
| `facilities.csv` | one row per installation (172), with ANP match, location flag and class |
| `emissions.csv` | published inventory values by stream, with base year and method |
| `capture_factors.csv` | factors, ranges, sources; empty means unknown, not zero |
| `scenarios.csv` | share of each plant and its gross and potential CO₂ (kt/y) |
| `sp2_supply.csv` | SP-2 input: position, class, annual supply, July mean daily rate (seasonal; not a daily peak) |
| `sp2_balance.csv` | state total, located, unlocated; REPLAN capacity empty |
| `readiness.csv` | what each installation can be used for in SP-2 |
| `state_check.csv` | state production, theoretical CO₂ and capacity by year |
| `seasonal_profile.csv` | monthly share of annual production |
| `coverage.csv` | coverage by number and volume |

Classes: **A** observed per installation (none); **B** derived from activity data
(state totals only); **C** hypothetical scenario per installation; **D**
insufficient data (empty values). Inventory CO₂ in `emissions.csv` is kept for
provenance, class D: it adds anhydrous to hydrated capacity.

Licence: facility data derive from the IPR CCUS Brasil inventory
(non-commercial research, with citation) and from ANP open data.
