// Inventory view, driven entirely by the pilot's meta.json: map layers, table,
// indicators and selection filters. It filters published records; it computes
// no route, cost or feasibility.
(() => {
  // Criteria are strict ("more than", "less than") and off while empty.
  const selectRows = (rows, { emission, minKt, distances, maxKm }) =>
    rows.filter(
      (row) =>
        (minKt === null || row[emission] > minKt) &&
        (maxKm === null || Math.min(...distances.map((name) => row[name])) < maxKm)
    );

  // The largest emitters of the selection: a display choice, not a criterion.
  const highlight = (rows, emission, count) =>
    [...rows].filter((row) => row[emission] > 0).sort((a, b) => b[emission] - a[emission]).slice(0, count);

  // Which trace a schematic tie points to: the nearer of the ducts in the selector.
  const nearestDuct = (row, distances) => {
    const ducts = distances.filter((name) => name !== "dist_replan_km");
    const [best] = (ducts.length ? ducts : ["dist_osbra_km", "dist_gasbol_km"]).sort((a, b) => row[a] - row[b]);
    return best === "dist_osbra_km" ? "OSBRA" : "GASBOL";
  };

  if (typeof module !== "undefined") {
    module.exports = { selectRows, highlight, nearestDuct };
    return;
  }

  const element = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const format = (value) =>
    value === "" || value === null || value === undefined
      ? "não informado"
      : typeof value === "number"
        ? value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })
        : String(value);
  const latlngs = (coordinates) => coordinates.map(([lon, lat]) => [lat, lon]);

  (window.GeoInfraViews ??= {}).inventory = (root, context, saved) => {
    const { pilot, load, isCurrent } = context;
    const { StaleSelection } = window.GeoInfraPilots;
    const base = pilot.data.base;
    let alive = true;
    const live = () => alive && isCurrent();

    const status = root.querySelector(".modelar-status");
    const tbody = root.querySelector("tbody");
    const detail = root.querySelector(".modelar-detail");
    const legend = root.querySelector(".modelar-legend");
    const controls = Object.fromEntries(
      [...root.querySelectorAll("[data-select]")].map((node) => [node.dataset.select, node])
    );

    const map = L.map(root.querySelector(".modelar-map"), { preferCanvas: true });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 16,
      opacity: 0.55,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);
    L.control.scale({ imperial: false, maxWidth: 160 }).addTo(map);
    [["areas", 360], ["rings", 380], ["ties", 400], ["lines", 410], ["sites", 430]].forEach(([name, zIndex]) => {
      map.createPane(name).style.zIndex = zIndex;
    });
    map.fitBounds(pilot.bounds);
    const view = saved?.get("view")?.split(",").map(Number);
    if (view?.length === 3 && view.every(Number.isFinite)) map.setView([view[0], view[1]], view[2]);

    let meta;
    let rows = [];
    let selected = saved?.get("record") ?? null;
    const points = L.layerGroup();
    const ties = L.layerGroup();
    const rings = L.layerGroup();
    let tieEnds = {};
    const overlays = {};

    const fail = (error) => {
      if (error instanceof StaleSelection || !live()) return;
      status.textContent = `Não foi possível carregar os dados do piloto ${pilot.name} (${error.message}).`;
    };
    const checkbox = (id) => root.querySelector(`[data-layer="${id}"]`);
    const number = (control) => (control.value === "" ? null : Number(control.value));

    const criteria = () => ({
      emission: controls.emission.value,
      minKt: number(controls.min_kt),
      distances: controls.target.value.split("+"),
      maxKm: number(controls.max_km)
    });

    const draw = () => {
      const { table } = meta;
      const chosen = selectRows(rows, criteria());
      if (!chosen.some((row) => row[table.id] === selected)) selected = null;
      const spec = meta.layers.find((layer) => layer.id === table.layer);
      points.clearLayers();
      ties.clearLayers();
      rings.clearLayers();
      const emission = controls.emission.value;
      const marked = highlight(chosen, emission, number(controls.top) ?? 0);
      const ducts = meta.layers.find((layer) => layer.id === "corridors").styles;
      marked.forEach((row) => {
        const duct = nearestDuct(row, criteria().distances);
        const end = tieEnds[row[table.id]]?.[duct];
        if (!end) return;
        L.polyline([[row.lat, row.lon], [end[1], end[0]]], {
          pane: "ties", renderer: L.svg({ pane: "ties" }), color: ducts[duct][0], weight: 2.5, dashArray: "6 5", interactive: false
        }).addTo(ties);
      });
      const centre = [meta.destination.lat, meta.destination.lon];
      (meta.rings_km ?? []).forEach((km) => {
        const inside = chosen.filter((row) => row.dist_replan_km <= km);
        const total = inside.reduce((sum, row) => sum + row[emission], 0);
        L.circle(centre, {
          pane: "rings", renderer: L.svg({ pane: "rings" }), radius: km * 1000, color: "#5f6b7a", weight: 1, dashArray: "3 6",
          fillOpacity: 0.04, interactive: false
        }).addTo(rings);
        L.tooltip({ permanent: true, direction: "center", className: "modelar-ring" })
          .setLatLng([centre[0] - km / 111, centre[1]])
          .setContent(`${km} km: ${format(total / 1000)} Mt/ano estimados`)
          .addTo(rings);
      });
      chosen.forEach((row) => {
        const active = row[table.id] === selected;
        const marker = L.circleMarker([row.lat, row.lon], {
          pane: "sites",
          radius: 3 + Math.sqrt(Math.max(row[controls.emission.value], 0)) / 3,
          color: active ? "#071a2b" : spec.color,
          weight: active ? 3 : 1,
          fillOpacity: 0.7
        })
          .on("click", () => select(row))
          .addTo(points);
        if (marked.includes(row)) {
          marker.bindTooltip(row[table.title], { permanent: true, direction: "right", className: "modelar-mill" });
        } else {
          marker.bindTooltip(`${row[table.title]} · ${format(row[emission])} kt CO₂/ano (estimativa de cenário)`);
        }
      });
      tbody.replaceChildren(
        ...chosen.map((row) => {
          const line = element("tr");
          line.tabIndex = 0;
          if (row[table.id] === selected) line.className = "is-selected";
          table.columns.forEach(([name]) => line.append(element("td", name === "quality_flags" && !row[name] ? "—" : format(row[name]))));
          line.addEventListener("click", () => select(row));
          line.addEventListener("keydown", (event) => {
            if (event.key === "Enter") select(row);
          });
          return line;
        })
      );
      const sum = chosen.reduce((total, row) => total + row[controls.emission.value], 0);
      status.textContent = `${chosen.length} de ${rows.length} registros · soma das estimativas de cenário: ${format(sum)} kt CO₂/ano (classe C; não é medição, oferta disponível nem fluxo).`;
      detail.replaceChildren();
      const row = chosen.find((item) => item[table.id] === selected);
      if (!row) return;
      const list = element("dl");
      const labels = Object.fromEntries(table.columns);
      Object.entries(row).forEach(([name, value]) => list.append(element("dt", labels[name] ?? name), element("dd", format(value))));
      detail.append(element("h2", row[table.title]), list);
    };

    const select = (row) => {
      selected = row[meta.table.id] === selected ? null : row[meta.table.id];
      draw();
    };

    const swatch = (colour, text) => {
      const item = element("span", undefined, "modelar-key");
      const box = element("i");
      box.style.background = colour;
      item.append(box, text);
      return item;
    };
    const drawLegend = () => {
      legend.replaceChildren(
        element("strong", "Legenda"),
        element("span", `Versão ${meta.version} · consulta de ${meta.retrieved.split("-").reverse().join("/")}`, "modelar-key"),
        element("span", "■ REPLAN (destino de referência)", "modelar-key"),
        element("span", "Linha contínua: duto existente. Tracejada curta: reta esquemática, sem valor de traçado ou conexão.", "modelar-key")
      );
      meta.layers.filter((spec) => checkbox(spec.id).checked).forEach((spec) => {
        if (spec.styles) Object.values(spec.styles).forEach(([colour, text]) => legend.append(swatch(colour, text)));
        else legend.append(swatch(spec.color, spec.label));
      });
    };

    const vector = (spec, data) =>
      L.geoJSON(data, {
        pane: spec.kind,
        renderer: (spec.kind === "lines" ? L.svg : L.canvas)({ pane: spec.kind }),
        interactive: spec.kind === "lines",
        style: (feature) =>
          spec.kind === "areas"
            ? { color: spec.color, weight: 1, fillOpacity: 0.3 }
            : { color: spec.styles[feature.properties[spec.style_key]][0], weight: feature.properties.role === "trunk" ? 3.5 : 1.5 },
        onEachFeature: (feature, layer) => {
          if (spec.kind !== "lines") return;
          const p = feature.properties;
          layer.bindTooltip(`${p.corridor} · ${p.name} · ${p.diameter_in}" · ${format(p.length_in_sp_km)} km medidos em SP (GeoINFRA) · extensão publicada na fonte: ${p.published_extent_km} km`, { sticky: true });
        }
      });

    const facilities = (spec, data) =>
      L.geoJSON(data, {
        pointToLayer: (feature, latlng) => {
          const refinery = feature.properties.type === "refinery";
          const marker = L.circleMarker(latlng, {
            pane: "sites", radius: refinery ? 6 : 3, color: spec.color, weight: 1.5, fillColor: spec.color, fillOpacity: refinery ? 0.9 : 0.4
          });
          const labelled = refinery || /LOGUM/.test(feature.properties.name);
          return marker.bindTooltip(feature.properties.name.replace("Refinaria de Paulinia - ", ""), {
            permanent: labelled, direction: "left", className: "modelar-facility"
          });
        }
      });
    const dynamic = { points, ties, rings };

    const toggle = async (spec) => {
      overlays[spec.id] ??= dynamic[spec.kind]
        ? Promise.resolve(dynamic[spec.kind])
        : load(base + spec.file).then((data) => (spec.kind === "facilities" ? facilities : vector)(spec, data));
      const layer = await overlays[spec.id];
      if (!live()) return;
      if (checkbox(spec.id).checked) layer.addTo(map);
      else layer.remove();
      drawLegend();
    };

    const start = async () => {
      // Essential data first; other layers arrive when they are switched on.
      meta = await load(`${base}meta.json`);
      if (meta.pilot_id !== pilot.id || meta.version !== pilot.data_version) {
        throw new Error(`conjunto incompatível: ${meta.pilot_id} ${meta.version}`);
      }
      const table = meta.layers.find((layer) => layer.id === meta.table.layer);
      const [data, state, ends] = await Promise.all([load(base + table.file), load(`${base}state.geojson`), load(`${base}ties.json`)]);
      if (!live()) return;
      tieEnds = ends;
      rows = data.features.map((feature) => feature.properties);

      root.querySelector(".modelar-indicators").replaceChildren(
        ...meta.indicators.map(([label, value, unit]) => {
          const card = element("div");
          card.append(element("strong", `${format(value)} ${unit}`), label);
          return card;
        })
      );
      const outline = L.geoJSON(state, { pane: "areas", style: { color: "#071a2b", weight: 1.5, fill: false }, interactive: false }).addTo(map);
      if (!saved) map.fitBounds(outline.getBounds(), { padding: [8, 8] });
      L.marker([meta.destination.lat, meta.destination.lon], {
        icon: L.divIcon({ className: "modelar-point is-destination", html: "R", iconSize: [26, 26] })
      }).bindTooltip(`${meta.destination.name} · ${meta.destination.note}`).addTo(map);

      (meta.trunk_labels ?? []).forEach(([lat, lon, text]) => {
        L.tooltip({ permanent: true, direction: "top", className: "modelar-trunk" }).setLatLng([lat, lon]).setContent(text).addTo(map);
      });
      controls.top.value = meta.highlight_default ?? 0;
      controls.emission.append(...meta.selection.emission_fields.map(([id, text]) => new Option(text, id)));
      controls.target.append(...meta.selection.distance_fields.map(([ids, text]) => new Option(text, ids.join("+"))));
      Object.entries(controls).forEach(([name, control]) => {
        const wanted = saved?.get(name);
        if (wanted) control.value = wanted;
        control.addEventListener("input", draw);
      });

      root.querySelector("thead tr").replaceChildren(...meta.table.columns.map(([, text]) => element("th", text)));
      const fieldset = root.querySelector(".modelar-layers");
      const wanted = saved?.get("layers")?.split(",");
      meta.layers.forEach((spec) => {
        const label = element("label");
        const input = element("input");
        input.type = "checkbox";
        input.dataset.layer = spec.id;
        input.checked = wanted ? wanted.includes(spec.id) : spec.on;
        input.addEventListener("change", () => toggle(spec).catch(fail));
        label.append(input, ` ${spec.label}`);
        fieldset.append(label);
        if (input.checked) toggle(spec).catch(fail);
      });
      draw();
      drawLegend();
    };
    start().catch(fail);

    return {
      state: () => {
        if (!rows.length) return saved;
        const params = new URLSearchParams();
        Object.entries(controls).forEach(([name, control]) => params.set(name, control.value));
        if (selected) params.set("record", selected);
        params.set("layers", [...root.querySelectorAll("[data-layer]:checked")].map((input) => input.dataset.layer).join(","));
        const center = map.getCenter();
        params.set("view", `${center.lat},${center.lng},${map.getZoom()}`);
        return params;
      },
      destroy: () => {
        alive = false;
        map.remove();
      }
    };
  };
})();
