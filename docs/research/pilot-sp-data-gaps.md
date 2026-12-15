# São Paulo pilot — data gaps and acquisition priority

Desk search of 2026-12-14. **Nothing was downloaded.** Entries are candidates:
terms, coverage and volume must be confirmed on the official page before any
acquisition. Priority follows the expected effect on a route decision.

| Priority | Gap | Candidate source | What is known | To verify first |
|---|---|---|---|---|
| 1 | APP and hydrography fit to characterise crossings | [FBDS mapping](https://mail.geo.fbds.org.br/Metadados%20Mapeamento%20FBDS.pdf) (land cover, hydrography, riparian APP by municipality); ANA BHAE; DataGEO state hydrography | FBDS publishes shapefiles by municipality | FBDS licence (not located), image dates, width attributes, volume for 645 municipalities |
| 2 | Buffer zones and management instruments of conservation units | [DataGEO](https://datageo.ambiente.sp.gov.br/) and each unit's management plan | No state-wide buffer-zone layer was found | whether a layer exists; DataGEO terms (none located) |
| 3 | Land use and cover with year and licence | [MapBiomas](https://sites.mapbiomas.org/conheca-o-mapbiomas/termos-de-uso/), 30 m, annual | terms page indicates CC BY-SA; another catalogue lists CC BY | current licence and share-alike effect; access was refused earlier |
| 4 | Archaeological heritage | IPHAN [SICG](https://www.gov.br/iphan/pt-br/patrimonio-cultural/patrimonio-arqueologico) and its geoserver | public registry exists | terms of use, geometry precision; data kept private, only generalised products |
| — | Mining processes, settlements, regional geotechnics, tenure | ANM, INCRA, SGB; no public tenure source | not searched again | — |

Processing capacity of the current machine is a constraint: about 6 GB of RAM
and little free space on the system disk. Acquire one theme at a time, store
large files on another disk and keep the raw files out of Git.

## Update after acquisition (2026-12-14)

State drainage, land cover (IBGE 2020) and CANIE caves were acquired; see the
[acquisition report](pilot-sp-sp1b-acquisition.md). APP width, buffer zones and
IPHAN records remain open. The MapBiomas downloads page, read on the same day,
links CC BY 4.0; the CC BY-SA statement noted above was not re-read (the terms
address answered 404).

## Update after the closure diagnostics (2026-12-14)

| Gap | State |
|---|---|
| Drainage for crossings | three variants compared; none shown to be more accurate |
| APP width | open: no acquired layer has width or order |
| Buffer zones | open: no vector layer; final management-plan polygons not verified |
| Land cover with a year | IBGE 2020 used as diagnostic only (about 1 km) |
| Caves | two sources compared as counts; no relevance class or influence area |
| Archaeology | open: the IPHAN service consulted was unavailable |
| MapBiomas | GeoTIFF access not available in the mode consulted |
| FBDS | not acquired; licence not clarified |
| Capturable flows | not characterised |
| Pipeline engineering | no capacity, diameter, pressure or sizing parameters |

See the [closure report](pilot-sp-sp1b-closure.md).

## Update after SP-1c (2026-12-14)

| Gap | State |
|---|---|
| per-plant CO₂ or production | open; class C allocation of the state total |
| capture plant availability and conditioning losses | unknown, not applied |
| cogeneration stack flow and method | open; excluded from transportable supply |
| emission year of the inventory | unknown |
| coordinates of 11 ANP-only producers | open |
| CO₂ receiving capacity at REPLAN | not found |
| edge capacities and operating specification | to define in SP-2 |
| Vassununga buffer vector layer | not found in the DataGEO layers probed |
| management plans of other crossed units | not read |

Details: [pilot-sp-sp1c.md](pilot-sp-sp1c.md).
