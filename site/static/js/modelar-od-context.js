// Real points shown near the origin, the destination and the route of the OD view (ADR-0044).
// Pure selection functions (no DOM, no Leaflet) so they run under node. The points come from
// site/static/data/od/context.json (scripts/build_od_context.py): IPR emitting units and the
// terminals already used by the OD engine. A point near a route is NOT connected to it, and an
// emitting unit is a gross emission point, not a capturable supply.
(function (root) {
  "use strict";

  const KM_PER_DEG = 111.195; // mean Earth radius 6371.0088 km
  const FIELDS = ["group", "lon", "lat", "name", "detail", "place", "source"];
  const DEFAULTS = Object.freeze({ nearKm: 10, corridorKm: 2, maxPoints: 1500 }); // HIPÓTESE, editable

  function haversineKm(lon1, lat1, lon2, lat2) {
    const rad = Math.PI / 180;
    const dLat = (lat2 - lat1) * rad;
    const dLon = (lon2 - lon1) * rad;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
    return 2 * 6371.0088 * Math.asin(Math.min(1, Math.sqrt(a)));
  }

  /* Distance from a point to a segment, on a local plane around the point (km). The error is
     negligible at the few-kilometre scale the corridor is used at. */
  function pointSegmentKm(lon, lat, a, b) {
    const cos = Math.cos((lat * Math.PI) / 180);
    const ax = (a[1] - lon) * cos * KM_PER_DEG, ay = (a[0] - lat) * KM_PER_DEG;
    const bx = (b[1] - lon) * cos * KM_PER_DEG, by = (b[0] - lat) * KM_PER_DEG;
    const dx = bx - ax, dy = by - ay;
    const len2 = dx * dx + dy * dy;
    const t = len2 === 0 ? 0 : Math.max(0, Math.min(1, -(ax * dx + ay * dy) / len2));
    return Math.hypot(ax + t * dx, ay + t * dy);
  }

  /* Distance from a point to a polyline of [lat, lon] pairs. Segments more than `limitKm` away in
     latitude are skipped, so the answer is exact whenever it is within `limitKm` and otherwise only
     a value above it (or Infinity). */
  function distanceToLineKm(lon, lat, coords, limitKm) {
    let best = Infinity;
    const limit = Math.max(limitKm, 0) / KM_PER_DEG;
    for (let i = 1; i < coords.length; i += 1) {
      const a = coords[i - 1], b = coords[i];
      const reach = Math.max(best / KM_PER_DEG, limit);
      if (Math.min(a[0], b[0]) - lat > reach || lat - Math.max(a[0], b[0]) > reach) continue;
      const d = pointSegmentKm(lon, lat, a, b);
      if (d < best) best = d;
    }
    return best;
  }

  const decode = (row) => Object.fromEntries(FIELDS.map((f, i) => [f, row[i]]));

  /* Points of the enabled groups that are within `nearKm` of the origin or the destination, or
     within `corridorKm` of any line. Each result says why (and how far), nearest first. */
  function select(context, options) {
    const o = { ...DEFAULTS, ...options };
    const enabled = o.groups instanceof Set ? o.groups : new Set(o.groups ?? context.groups.map((g) => g.id));
    const ids = context.groups.map((g) => g.id);
    const lines = (o.lines || []).filter((l) => l && l.length >= 2);
    const out = [];
    for (const row of context.items) {
      const groupId = ids[row[0]];
      if (!enabled.has(groupId)) continue;
      const [lon, lat] = [row[1], row[2]];
      const why = [];
      if (o.origin) {
        const km = haversineKm(o.origin[0], o.origin[1], lon, lat);
        if (km <= o.nearKm) why.push({ to: "origin", km });
      }
      if (o.dest) {
        const km = haversineKm(o.dest[0], o.dest[1], lon, lat);
        if (km <= o.nearKm) why.push({ to: "dest", km });
      }
      let route = Infinity;
      for (const line of lines) route = Math.min(route, distanceToLineKm(lon, lat, line, o.corridorKm));
      if (route <= o.corridorKm) why.push({ to: "route", km: route });
      if (why.length) out.push({ ...decode(row), group: groupId, why, nearest: Math.min(...why.map((w) => w.km)) });
    }
    out.sort((a, b) => a.nearest - b.nearest);
    return { points: out.slice(0, o.maxPoints), total: out.length, truncated: out.length > o.maxPoints };
  }

  const WHY_LABEL = { origin: "da origem", dest: "do destino", route: "do traçado" };
  const whyText = (w) => `${w.km.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} km em linha reta ${WHY_LABEL[w.to]}`;
  const EMITTER_NOTE = "Unidade emissora: ponto de emissão bruta, não é oferta capturável. O IPR não declara ano-base nem método.";
  const PROXIMITY_NOTE = "Estar perto não significa estar conectado à rota.";

  const api = { DEFAULTS, FIELDS, KM_PER_DEG, haversineKm, pointSegmentKm, distanceToLineKm, select, whyText, EMITTER_NOTE, PROXIMITY_NOTE };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarOdContext = api;
})(typeof self !== "undefined" ? self : globalThis);
