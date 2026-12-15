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
| `review_status` | `verified_primary_source`, `partially_verified`, `technical_review_required`, `legal_review_required`, `data_gap`, `modeling_hypothesis` (the most limiting one) |
| `legal_rule`, `evidence` | what the cited text provides and where it was read (keys in the [source review](../../../docs/research/legal-review-2026-12-14.md)) |
| `competent_authority`, `conditions_and_exceptions` | who decides or is consulted, and on what condition |
| `decision_owner` | who must take the pending decision |
| `modelling_assumption` | project choice; never a legal statement |
| `can_state`, `cannot_state` | allowed and disallowed interpretation |
| `proposed_treatment` | intended effect, not yet applied to any surface |
| `units`, `spatial_scale`, `missing_data` | how to read the grid array |
| `implementation` | whether an array exists; no treatment is applied |

`verified_primary_source` means the cited wording was read in the official text
on 2026-12-14 and needs no interpretation for what the row states. It is not a
legal opinion.

## Related records

- [Layer register](../../networks/pilot_sp/sp1a/layer_register.csv) (sources,
  dates, terms, hashes, limitations)
- [Data validation](../../networks/pilot_sp/sp1a/validation.json) and
  [indigenous land cross-check](../../networks/pilot_sp/sp1a/ti_reconciliation.csv)
- [SP-1A report](../../../docs/research/pilot-sp-sp1a.md)
- [SP-1b readiness](sp1b-readiness.csv) and
  [acceptance criteria](../../../docs/research/pilot-sp-sp1b-acceptance.md)
- [Source catalogue](../../../site/data/catalog/sources.yaml)

## Sensitive data

Cave and geoheritage layers are kept locally. Their coordinates, cell rasters
and maps are not published.

## Legal pending items and SP-1b preparation

`pending_decision` states the concrete legal, data or method question of each
row. Rows citing L15190 also carry the pending actions. Diagnostics of the
exploratory and warning rows:
[report](../../../docs/research/pilot-sp-sp1b-diagnostics.md). Proposed, not
accepted: [weighting design](../../../docs/research/pilot-sp-sp1b-weighting-proposal.md).

## Restriction policy

[`restriction-classes.csv`](restriction-classes.csv) classifies each row as
block, penalty, alert or context
([ADR-0016](../../../docs/decisions/ADR-0016-rede-compartilhada-restricoes.md)).
It changes no weight or applied state.
