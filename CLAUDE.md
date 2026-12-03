# GeoINFRA — Project Instructions

## Project purpose

GeoINFRA is a research and software project for geospatial infrastructure discovery and multimodal logistics modeling. The initial technical focus is the transport of CO₂ containing contaminants, beginning with pipeline scenários and later comparing road, rail, and waterborne alternatives.

## Architecture

- `src/geoinfra/`: reusable Python package and domain logic.
- `tests/`: automated tests for Python code.
- `data/`: local/raw, intermediate, processed, and small documented samples.
- `site/`: Hugo static portal; keep presentation separate from scientific computation.
- `site/data/catalog/sources.yaml`: canonical registry of geospatial sources consumed by the portal and Python tools.
- `docs/`: methodology, architecture, source records, decisions, and operational guidance.

## Python standards

- Target Python 3.11 or newer.
- Use type hints for public functions and meaningful domain objects.
- Keep functions focused and side effects explicit.
- Use `ruff` for linting/formatting and `pytest` for tests.
- Add or update tests whenever behavior changes.
- Do not add dependencies without explaining why they are needed.

## Geospatial data standards

- Never overwrite or modify original source data in `data/raw/`.
- Record source URL, institution, retrieval date, layer/service identifier, CRS, geometry type, license, and known limitations.
- Preserve source attributes and document any transformation.
- State coordinate reference systems and units explicitly.
- Do not infer network connectivity from geometric proximity alone.
- Do not label an asset as CO₂-ready based only on public map attributes such as diameter or operating pressure.
- Do not publish large datasets in the Git repository or GitHub Pages.

## Hugo and portal standards

- Build from the `site/` directory.
- Keep the portal static unless a documented requirement justifies a backend.
- Use the shared YAML catalog rather than duplicating source records in templates.
- Keep the visual identity consistent: navy, cyan, light neutral surfaces, Manrope, and DM Mono.
- Clearly distinguish discovered, accessible, inspected, validated, and integrated sources.
- Clearly label illustrative content and map basemaps. Never present placeholder geometry as validated infrastructure.
- Keep the map attribution visible and review the tile provider's usage terms before production-scale use.

## Research and evidence

- Do not invent CAPEX/OPEX values, fluid specifications, route results, or asset properties.
- Every technical value must have a traceable source, unit, reference date, and scope.
- Distinguish a public data discovery from technical validation and operational suitability.
- Record material methodological choices in `docs/decisions/`.

## Collaboration and Git

- Do not commit, push, delete branches, or rewrite history unless the user explicitly asks.
- Do not include credentials, tokens, private data, large raw datasets, or local virtual environments.
- Before proposing a commit, run tests, Ruff, and a Hugo production build.
- Summarize changed files and validation results at the end of each task.

## Scenario, network, and parameter contracts

- Keep incomplete scenarios in `draft`; never invent missing physical or economic inputs.
- Require traceable evidence, units, reference year, geography, and technology for parameters used in calculations.
- Treat `src/geoinfra/network.py` as a generic graph utility only; it is not a GIS topology builder or engineering route validator.
- Do not infer network connectivity from geometric proximity alone.
- The static scenario builder exports draft JSON only; it does not calculate routes, feasibility, CAPEX, or OPEX.
- Preserve the distinction between structural validation and technical/engineering validation.

