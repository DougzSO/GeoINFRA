# São Paulo pilot — SP-1A: layers, criteria matrix and base grid

**Date:** 2026-12-14. **Status:** methodological preparation; matrix
**PROPOSED**. No weights, resistance surface, route, capacity or cost.

## Layers

Fourteen layers were downloaded and checked against the feature counts reported
by each service: elevation (37 tiles), IBGE indigenous and quilombola lands,
railways, water bodies, urban areas, roads and drainage, ANA hydrography, and
from DataGEO-SP the Forest Inventory 2020, caves, geological and
palaeontological sites, indigenous lands and landslide risk areas. Conservation
units come from the CNUC file already held.

Details: [layer register](../../data/networks/pilot_sp/sp1a/layer_register.csv),
[validation](../../data/networks/pilot_sp/sp1a/validation.json),
[file hashes](../../data/networks/pilot_sp/sp1a/raw_manifest.json). Raw files
are not in the repository.

| Finding | Detail |
|---|---|
| Invalid geometries | 759 vegetation, 16 urban, 1 indigenous land; repaired in memory only |
| Sites layer | served as `SitiosArqueologicos`, its title is geological and palaeontological sites; archaeology is a gap |
| Landslide layer | mapped local risk areas, not regional susceptibility |
| Drainage order | 35 ANA reaches without Strahler order, flagged as unknown |
| Indigenous lands | 15 equivalent, 4 boundary differences, 19 IBGE features outside SP, 1 border sliver, 10 only in DataGEO ([table](../../data/networks/pilot_sp/sp1a/ti_reconciliation.csv)) |
| Licences | no named licence; DataGEO-SP without any terms ([detail](../METHODOLOGY.md#e1-data-licences)) |

## Base grid

500 m cells in a SIRGAS 2000 Lambert conformal projection, one array per layer:
[manifest](../../data/networks/pilot_sp/sp1a/grid_manifest.json),
[coverage](../../data/networks/pilot_sp/sp1a/grid_summary.csv). Arrays and check
maps stay local and were visually inspected by the project owner. Rebuild with `scripts/build_sp1a_grid.py`.

## Criteria

[Matrix and reading notes](../../data/assumptions/pilot-sp/README.md).

## Not available

Land use (MapBiomas file refused access), mining (ANM connection reset),
agrarian settlements (INCRA did not answer), archaeology (IPHAN did not answer),
buffer zones, permanent preservation areas, land tenure and easements. None of
these may be read as absent.
