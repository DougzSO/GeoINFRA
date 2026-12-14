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
