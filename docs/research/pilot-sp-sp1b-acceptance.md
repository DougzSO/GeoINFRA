# São Paulo pilot — acceptance criteria for SP-1b

**Exploratory path experiments were authorised on 2026-12-14**
([ADR-0015](../decisions/ADR-0015-sp1b-exploratorio.md)); they do not meet all
the criteria below and are partial. Anything beyond an experiment still needs
them. Preparatory [diagnostics](pilot-sp-sp1b-diagnostics.md).
Row detail: [readiness table](../../data/assumptions/pilot-sp/sp1b-readiness.csv);
legal basis: [matrix](../../data/assumptions/pilot-sp/criteria-matrix.csv) and
[source review](legal-review-2026-12-14.md). No approved weight, resistance surface or corridor exists.

| Readiness | Meaning | Criteria |
|---|---|---|
| `exploratory_ready` | may enter an exploratory run as a comparative penalty, mask or reference, always with sensitivity | SP04, SP13, SP14, SP15, SP16, SP17, SP23, SP26, SP28, SP34 |
| `needs_method_decision` | data exist; treatment, status filter or legal reading open | SP01, SP02, SP03, SP05, SP07, SP08, SP09, SP10, SP18, SP19, SP20, SP27 |
| `needs_source` | gap; may be neither penalised nor read as absent | SP06, SP12, SP25, SP29, SP30, SP31, SP32, SP33 |
| `warning_only` | may not be used as exclusion or penalty now | SP11, SP21, SP22, SP24 |

`exploratory_ready` does not mean legally verified: 8 of those rows still
have another review status.

## Acceptance criteria

1. The owner decides each `needs_method_decision` row and records it in an ADR.
2. Indigenous and quilombola arrays are separated by legal status.
3. Every penalty has a value marked as hypothesis, a range and a zero test.
4. Blocks are tested against high penalties.
5. Crossings are counted per route step, not per cell.
6. Gaps and warnings appear in every result and in the portal text.
7. Cave and site locations stay out of public outputs, including derived
   geometries from which a point could be recovered.
8. The data licence situation is confirmed before publishing derived layers.
9. Run parameters, input hashes and code version are recorded.
10. Legal review of the questions in the source review, or an explicit decision
    to proceed as exploratory without it.

## State after the network experiments (2026-12-14)

| Item | State |
|---|---|
| 1 | not met: policy classes are set ([ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md)), row-by-row legal treatment is not decided |
| 2 | partly met: exposure is reported by legal stage; the grid arrays are still not separated |
| 3 | met for the priced rows: levels, ranges and zero test |
| 4 | tested as a hypothesis (exclusion test); no block is adopted |
| 5 | met |
| 6 | met in the reports; the portal publishes none of these results |
| 7 | met: only unit counts for cave and site records |
| 8 | not met: DataGEO-SP licences not established; nothing derived is published |
| 9 | met: manifests with seed, levels and input hashes; code is uncommitted |
| 10 | proceeding as exploratory by the owner's decision; no legal review |

The [closure round](pilot-sp-sp1b-closure.md) added a third drainage variant and
territorial diagnostics. No item above changed state; item 8 now has a terms
class recorded per acquired layer and remains not met.
