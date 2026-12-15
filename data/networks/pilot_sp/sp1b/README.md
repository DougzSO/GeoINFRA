# SP-1b tables

| Files | Round | Note |
|---|---|---|
| `experiment_*` | first paths, 2026-12-14 | **historical: unvalidated co-location factor** (`m`); [report](../../../../docs/research/pilot-sp-sp1b-experiments.md) |
| `network_*` | union against shared network, no co-location factor | [report](../../../../docs/research/pilot-sp-sp1b-network.md) |
| `drainage_*` | IBGE against ANA | [diagnostics](../../../../docs/research/pilot-sp-sp1b-diagnostics.md) |
| `drainage3_*` | IBGE, ANA and CPLA on the network | [closure](../../../../docs/research/pilot-sp-sp1b-closure.md) |
| `landcover_*`, `cave_*`, `protected_units_crossed.csv` | territorial diagnostics, caves as counts | same closure document |
| `acquisition_register.csv` | external downloads, hashes and terms class | [acquisition](../../../../docs/research/pilot-sp-sp1b-acquisition.md) |
| others | input diagnostics | diagnostics document |

Exploratory, not routes. No table holds cave or heritage positions.

## What is in the repository

Only `acquisition_register.csv`, `coverage.csv` and the tables that do not use
DataGEO or CANIE layers. The others stay local until CPLA and CECAV answer;
the scripts rebuild them from the external data root.
