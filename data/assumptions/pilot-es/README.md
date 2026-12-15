# Espírito Santo pilot — spatial criteria matrix

File: [`criteria-matrix.csv`](criteria-matrix.csv). Same columns and reading
rules as the [São Paulo matrix](../pilot-sp/README.md).

**Status:** accepted for the preliminary phase ([ADR-0011](../../../docs/decisions/ADR-0011-vmbe.md))
and applied in version 8E. This differs from São Paulo, whose matrix is only
proposed.

- Weights are **not calibrated**; they are exploratory hypotheses.
- The results support **exploratory screening only**. They are not an
  environmental license, a legal opinion or an engineering approval.
- Missing data do not mean that there is no constraint.
- A blocked cell is a conservative screening choice, not a demonstrated legal
  prohibition.
- The corridors are hypothetical. None is a preferred or approved route.

## Relation to the 8E files

This matrix restates the legal reading and the modelling assumption separately.
It changes no value, grid or route: `parameter` repeats the frozen
[8E configuration](../../networks/pilot_es_hypothetical/v8E/parameters.json),
and the [VMBE matrix 0.2](../vmbe-criteria-matrix.csv) remains the record of
the decision.

## Review of 2026-12-14

Each row has a `review_status` from the
[source review](../../../docs/research/legal-review-2026-12-14.md). Accepted
weights and frozen results did not change. One limit found: the restored art. 3
of Decree 99556/1990 also protects the **influence area** of a maximum-relevance
cave. The 8E cave block comes from a cell-scale buffer of recorded points and
does not represent that area (provisionally, under CONAMA 347/2004 art. 4 §3,
the horizontal projection of the cave plus 250 m).

`pending_decision` states the concrete legal, data, method or technical
question of each row; rows citing L15190 also carry the pending actions
(ADIs 7913, 7916, 7919 and ADC 102, no merits judgment).

## Errata of frozen texts

The configuration files of 8B to 8E are frozen by hash and keep their original
`basis` strings. Where they differ from this matrix, this matrix is the current
reading:

| Class | Frozen text | Correct reading |
|---|---|---|
| `uc_mona_rvs` | SNUC arts. 12, 13 and 46 | arts. 8, 12 and 13; art. 46 concerns utility and urban networks |
| `uc_apa` | SNUC art. 46 | SNUC art. 15; Law 15190 excludes APA from arts. 43 III and 44 III |
| `uc_uso_sustentavel` | SNUC art. 46 | Law 15190 arts. 43 III and 44 III; SNUC art. 14 |

The public file `site/static/data/modelar/pilot-es/meta.json` (8C) was corrected
on 2026-12-14, including the cave entry (Decree 99556/1990 was revoked) and the
5 km entry (homologated and titled lands only). Only `basis` texts changed.

## Restriction policy

[`restriction-classes.csv`](restriction-classes.csv) applies the policy of
[ADR-0016](../../../docs/decisions/ADR-0016-rede-compartilhada-restricoes.md) on
paper. The frozen 8E corridors keep their screening blocks; divergences are
marked in `differs_from_matrix` and were not applied.
