# data/supply/sp2/locations — SP-2.5 / P3 (local only)

Record and rules: `docs/research/pilot-sp-sp2-5-location.md`. Everything in this folder
except this README is listed in `.gitignore`: candidate positions are not verified and
the terms of redistribution of the secondary sources are not clarified.

| File | Content |
|---|---|
| `evidence_input.csv` | hand-written evidence rows (identity, candidate points, searches, operation notes) |
| `facility_location_register.csv` | one row per facility: class A/B/C/D, status, supply (copied from SP-1c), cadastral situation |
| `facility_location_evidence.csv` | the evidence rows plus the SHA-256 of the file each one cites |
| `facility_network_proximity.csv` | distance to the four recorded networks; only for A/B (potential integration) and C (indicative) |
| `facility_location_summary.csv` | by municipality and class, plus class totals |
| `facility_locations_manifest.json` | inputs, code and outputs with SHA-256, versions, reconciliation |

Reproduce: `python scripts/build_sp2_locations.py --data-root D:\Douglas\GeoINFRA_data`
(needs the SP-2.3 tables). No edge is created and no supply value is changed.
