# data/supply/sp2 — SP-2 results (São Paulo pilot)

Record, methods and limits: `docs/research/pilot-sp-sp2.md`. Decisions: ADR-0017 and
ADR-0018. Everything here is exploratory: supply is a class C scenario, the networks
are recorded candidate trees (not routes), and REPLAN has no documented receiving
capacity. July is a seasonal scenario (monthly mean), not a daily peak.

## Published in Git

| Path | Content | Why it can be published |
|---|---|---|
| `input_checks.csv` | 36 checks on the SP-1c inputs (SP-2.1) | derived from tracked SP-1c tables only |
| `balance_*.csv`, `balance_manifest.json` | annual, monthly and July balance, per plant (SP-2.2) | derived from tracked SP-1c tables only |
| `network/nodes.csv`, `node_members.csv`, `unplaced_facilities.csv` | one node per 500 m cell with its facilities; the 20 facilities kept outside the graph | plant positions already published (`data/networks/pilot_sp/plants.csv`, portal) |
| `network/parameter_snapshots.json`, `network/network_manifest.json` | parameter snapshots P and W1; hashes of inputs and outputs | no spatial content |
| `missing_parameters.csv` | register of 31 parameters still missing or only hypothetical (SP-2.5) | no spatial content; no value was invented |
| `flows/<run_id>/flows_manifest.json` | settings, versions, tolerances, hashes of inputs, code and outputs of an SP-2.4 run | no spatial content |

## Kept local only (listed in `.gitignore`)

| Path | Motive | To publish, what is missing | How to reproduce |
|---|---|---|---|
| `network/edges.csv`, `segments.csv`, `segment_requirements.csv`, `segment_participation.csv`, `facility_paths.csv` | cell-by-cell paths and segment ends of the SP-1b networks; the paths reproduce candidate corridors | written confirmation from CPLA (DataGEO-SP) that products derived from its drainage layer may be redistributed; for the others, the user's decision to publish candidate paths | `python scripts/build_sp2_network.py` (needs the local SP-1b arrays) |
| `network/network_registry.csv`, `network_catalog.csv`, `network_checks.csv`, `network_flow_summary.csv`, `network_variant_comparison.csv` | per-network statistics that include the `shared_cpla_P` variant, built on the CPLA drainage layer | same CPLA confirmation | same |
| `flows/<run_id>/*.csv`, `flows/runs_index.csv` | required flows and what-if results per network, edge and segment (16 tables, about 14 MB) | same as above; also large | `python scripts/run_sp2_flows.py` (needs SciPy from the `dev` extra and the local SP-2.3 tables); a run with the same inputs and code gets the same `run_id` and is not overwritten |

Aggregate figures taken from these tables appear in `docs/research/pilot-sp-sp2.md`,
as the SP-1b records already did for the drainage comparison. The tables themselves
are not distributed. Tests that read them skip when they are absent.
