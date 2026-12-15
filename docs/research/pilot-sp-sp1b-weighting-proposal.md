# São Paulo pilot — proposed weighting and sensitivity design

**Exploratory sensitivity ranges, not approved weights.** Run as an experiment on
2026-12-14 (ADR-0015). The levels
below are test points chosen to span a range; they are not evidence, not
calibrated and not taken from the Espírito Santo pilot.

## Normalisation

| Rows | Indicator | Scale |
|---|---|---|
| SP04, SP13-SP16 | area cover fraction `f` of the cell | 0 to 1, as sampled |
| SP17, SP26 | crossing events `e` on a path step | count per entry into a line, never per cell |
| SP23 | slope `s` | N-a: `min(s / 45, 1)`; N-b: steps at 8, 20 and 45 %; compare both |
| SP28 | co-location multiplier `m` on reference cells | 0 < m ≤ 1 |
| SP34 | domain mask | not weighted |

## Cost function, revised for dimensional consistency (2026-12-14)

Cost of a grid step from cell `i` to `j`, in **kilometre-equivalents (km-eq)**:

    c = d · (1 + mean(P_i, P_j)) + Σ k_x · e_x
    P = Σ w · f

| Symbol | Meaning | Unit |
|---|---|---|
| `d` | step length (0.5 or 0.707) | km |
| `f` | normalised factor (cover fraction, or slope/45 % capped at 1) | dimensionless, 0 to 1 |
| `w` | level of a factor | km-eq per km at full value |
| `e` | crossing event on the step (0 or 1 per type) | count |
| `k` | charge per event | km-eq per event |

`d` is length, `d·P` the extra length-equivalent of building on that cover, and
`k·e` a fixed length-equivalent per crossing. `w` and `k` are **sensitivity
levels, not calibrated coefficients**: no source supports any value.

**Co-location factor removed** ([ADR-0016](../decisions/ADR-0016-rede-compartilhada-restricoes.md)).
The first round also used a multiplier `m` of 1.0 to 0.5 beside OSBRA or GASBOL,
with no evidence; its rows below (`m`, W4) are historical.

Note: a step holds at most one event of each type, even if it crosses two lines.

## Test levels

| Parameter | Levels |
|---|---|
| `w` (each area and slope criterion) | 0, 0.5, 1, 2, 4 |
| `k` (watercourse, road, rail) | 0, 0.25, 0.5, 1, 2 |
| `m` (historical, removed) | 1.0, 0.9, 0.75, 0.5 |

## Scenarios

| Id | Content | Purpose |
|---|---|---|
| W0 | distance only | reference |
| W1 | all `w` = 1, all `k` = 0.5 | arbitrary middle level, not a preference |
| P | W1 with APA `w` = 0 | reference of the network experiments |
| W2 | urban and APA `w` = 4, others 1 | territorial emphasis |
| W3 | slope `w` = 4, `k` = 2 | construction and crossing emphasis |
| W4 | W1 with `m` = 0.5 | historical only, removed |

## Sensitivity

1. One factor at a time around W1, including zero.
2. Joint sample of the levels (at least 200 draws, fixed seed).
3. Both slope normalisations; IBGE and ANA drainage.
4. Report: length, km and events per criterion, cell overlap with W0, and how
   often each cell is used. No preferred alternative is named.

## What stays outside

- Warnings (SP11, SP21, SP22, SP24): reported as exposure, never in the cost.
- Blocked rows (SP01-SP03, SP05, SP07-SP10, SP18-SP20, SP27) and gaps (SP06,
  SP12, SP25, SP29-SP33): **not in the cost**. A path could cross a park or an
  indigenous land, so any run must report that exposure and be labelled partial.

## Decisions needed

Accept or change the form, levels and scenarios as anything more than a
sensitivity range; choose a drainage source; decide the blocked rows.
