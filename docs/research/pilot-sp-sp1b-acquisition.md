# SP-1b acquisition (2026-12-14)

Data acquired after the owner authorised downloads. Raw files live **outside the
repository**, in an external data root; nothing is published. Register:
[acquisition_register.csv](../../data/networks/pilot_sp/sp1b/acquisition_register.csv).

## Configuration

`scripts/fetch_sp1b.py --root <folder>`, or set `GEOINFRA_DATA_ROOT`. The script
refuses a root inside the repository. Existing scripts still read `data/raw/`;
no path was changed. The folder rules are in `README_DATA_ROOT.md` at the root.

## Acquired (330 MB, all counts complete, no invalid or empty geometry)

| Layer | Features | Use | Terms |
|---|---|---|---|
| State drainage, CPLA 2013 (DataGEO) | 465,087 lines | crossings, APP screening | licence not located |
| Hydrography ANA 2013 (DataGEO) | 6,684 lines | name and domain of rivers | licence not located |
| IBGE BC250 2025 dams, canal, flood-prone land | 486 / 1 / 4 | crossing context | federal open data, no named licence |
| IBGE land cover and use, SP 2020 | 248,211 grid cells | land cover with a year | federal open data, no named licence |
| ICMBio CANIE caves (May 2026), restricted | 5,274 in the rectangle | heritage screening | conflicting, see below |

The register column `terms_class` separates: open-data declaration with
attribution (IBGE); public consultation without a redistribution licence
(DataGEO-SP); conflicting statements, restricted (CANIE). No layer has a named
licence. Running the script again verifies the recorded hashes and never
overwrites a changed file; `--register` rebuilds the table after verification.

## Data states

| Layers | Acquired | Integrity checked | Content validated | Internal use | Released for redistribution |
|---|---|---|---|---|---|
| DataGEO CPLA and ANA drainage | yes | yes | no | yes | no |
| IBGE BC250 and land cover | yes | yes | no | yes | no (open-data declaration; the project has released nothing) |
| ICMBio CANIE caves | yes | yes | no | yes, restricted | no |

Integrity means counts, geometry checks and SHA-256. It says nothing about
positional or thematic accuracy.

## Licence review (2026-12-14)

- **CANIE:** the
  [CANIE page](https://www.gov.br/icmbio/pt-br/assuntos/centros-de-pesquisa/cavernas/cadastro-nacional-de-informacoes-espeleologicas/canie)
  says the files, original, fragmented or converted, may be passed on, put on the
  internet or used in commercial products with citation of CANIE (read in part
  through an automated summary; check the wording before quoting). It warns of
  cartographic imprecision and pending field validation. The
  [open-data plan 2021-2023](https://www.gov.br/icmbio/pt-br/acesso-a-informacao/dados-abertos/arquivos/plano_de_dados_abertosv2__1_.pdf)
  lists the CANIE database as not to be opened, not open and with confidential
  content. The CANIE metadata of 2022 declares no restriction. A newer plan may
  exist and was not read. **Confirm with CECAV before releasing data or
  derivatives.**
- **DataGEO-SP:** the
  [SEMIL note of 2017](https://semil.sp.gov.br/2017/11/sma-disponibiliza-base-hidrografica-no-portal-datageo/)
  states unrestricted consultation and use in GIS software. That is not a general
  redistribution licence. The [SEMIL page](https://semil.sp.gov.br/sma/) states
  that rules and restrictions are checked in each item (confirmed in SP-1c). **Ask CPLA in
  writing about the layers used and their derivatives.**

## Comparison with the current inputs

| Measure | Current | New |
|---|---|---|
| Drainage length in the state | IBGE BC250: 130,008 km (0.52 km/km²) | CPLA: 287,846 km (1.16 km/km²) |
| Cave records in the state | DataGEO: 689 | CANIE: 861 |

IBGE 2020 classes, share of cells: agriculture 41.5%, mosaic in forest area
20.7%, managed pasture 14.2%, forest 11.5%, silviculture 4.2%, artificial 2.9%,
mosaic in grassland area 2.4%, inland water 1.7%, other 1.0%.

Lengths above are those computed at acquisition; the
[closure report](pilot-sp-sp1b-closure.md) recomputes them inside the grid
preparation (IBGE 130,004 km, CPLA 287,864 km).

## Possible effects foreseen at acquisition

The experiments were run afterwards: see the
[closure report](pilot-sp-sp1b-closure.md).

- **Drainage:** a third variant with 2.2 times the IBGE line length would raise
  crossing counts and could move the shared network. The match between this layer
  and the 1:50,000 base announced by SEMIL is unconfirmed.
- **APP:** still not measurable. No source acquired gives river width, and APP
  width under Law 12,651 depends on it.
- **Land cover:** cells of about 1 km are coarser than the 500 m grid and keep
  only a dominant class. Usable for reporting exposure, not as a priced factor
  without a decision on levels.
- **Caves:** more records than the current layer; still points, with no
  influence area.

## Not acquired

| Item | Reason |
|---|---|
| Buffer zones | no vector layer found in the DataGEO, ICMBio or IBGE catalogues searched; some appear only in management-plan documents |
| MapBiomas | the official page states GeoTIFF download is suspended; Earth Engine needs an account |
| FBDS hydrography and APP | licence not located (owner's instruction) |
| IPHAN SICG | service address did not resolve |
| DataGEO land cover 2010 | older and larger than the need; identified only |
