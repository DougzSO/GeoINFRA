# ANP wells map symbology and filters

## Current implementation

- WMS layer: `BD_ANP:Pocos_Publicos`, using the ANP-published default style.
- WFS source: `BD_ANP:POCOS_SIRGAS`.
- No custom `SLD_BODY` is sent by the GeoINFRA map.
- WFS is queried at every zoom level.
- Public points are filtered client-side using the normalized public-title value.
- WFS points are colored by situation; other situations use neutral gray.
- The dropdown has six options: `Todas as situações` plus the five highlighted
  situation classes.
- The WMS keeps its own ANP-published symbology. Its colors are not required to
  match the client-side WFS point colors.
- `scripts/probe_anp_wfs.py` is a separate diagnostic for schema and server-side
  CQL filtering; it does not define the runtime map filter.

## Situation classes and colors

| ANP situation | Color |
| ANP situation | Color |
| Produzindo | `#0F8B8D` |
| Injetando | `#7C3AED` |
| Produzindo e injetando | `#D97706` |
| Fechado | `#64748B` |
| Abandonado permanentemente | `#DC2626` |

All other situations are drawn in neutral gray (`#94A3B8`) in the all-situations
view.

These five classes are a focused visualization choice, not a full
reclassification of the ANP situation field. They do not indicate safety,
CO2-source status, CO2-injection suitability or availability for conversion
to CO2 service.

Client-side filtering controls map display only; it is not an access-control
mechanism for data returned by the WFS.