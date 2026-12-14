# São Paulo pilot — spatial criteria matrix

**Status: PROPOSED.** File: [`criteria-matrix.csv`](criteria-matrix.csv).

- No weights are approved or calibrated, and none are recorded.
- The matrix supports **exploratory screening only**.
- It is not an environmental license, a legal opinion or an engineering
  approval.
- Missing data do not mean that there is no constraint.
- No preferred corridor has been generated, and no corridor at all.

## Reading the columns

| Column | Meaning |
|---|---|
| `nature` | mandatory exclusion, legal or procedural trigger, constraint, resistance factor, data uncertainty or scenario assumption ([definitions](../../../docs/METHODOLOGY.md#e-criteria-methodology)) |
| `status` | approval state of the row |
| `legal_rule` | what the cited text provides; `none identified` or `not reviewed` otherwise |
| `basis_status` | `verified_in_text` (read in a local copy of the official text), `secondary_source`, `partial` (literature only), `hypothesis`, `not_reviewed` |
| `modelling_assumption` | project choice; never a legal statement |
| `proposed_treatment` | intended effect, not yet applied to any surface |
| `units`, `spatial_scale`, `missing_data` | how to read the grid array |
| `implementation` | whether an array exists; no treatment is applied |

`verified_in_text` refers to the wording read on 2026-12-14. It does not assess
later amendments, case law not listed, or state and municipal rules.

## Related records

- [Layer register](../../networks/pilot_sp/sp1a/layer_register.csv) (sources,
  dates, terms, hashes, limitations)
- [Data validation](../../networks/pilot_sp/sp1a/validation.json) and
  [indigenous land cross-check](../../networks/pilot_sp/sp1a/ti_reconciliation.csv)
- [SP-1A report](../../../docs/research/pilot-sp-sp1a.md)
- [Source catalogue](../../../site/data/catalog/sources.yaml)

## Sensitive data

Cave and geoheritage layers are kept locally. Their coordinates, cell rasters
and maps are not published.
