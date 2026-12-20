// Context layers of the Modelar "dynamic" map. Everything here is driven by the pilot contract
// (portal.context_layers in data/pilots/<id>/pilot.yaml, ADR-0033): no pilot is named in this file.
// The layers are reference geography drawn below the alternatives. They compute no route, cost or
// connection; a schematic link is a straight line, never a trace. The links to the trunks are not a
// layer of the list: they follow the "Troncos" selection of the criteria (portal.trunk_links).
(function (root) {
  const resolve = (text, supplyCase) => String(text).replace(/\{case\}/g, supplyCase);

  const hasValue = (value) => value !== null && value !== undefined && value !== "";

  // A value chosen by a property of the feature: { field, values, default }.
  const pick = (by, props, fallback) => {
    const key = props?.[by?.field];
    return by && Object.prototype.hasOwnProperty.call(by.values, key) ? by.values[key] : by && "default" in by ? by.default : fallback;
  };

  const radiusOf = (style, props, supplyCase) => {
    if (style.radius) {
      const value = props[resolve(style.radius.field, supplyCase)];
      return style.radius.base + Math.sqrt(Math.max(Number.isFinite(value) ? value : 0, 0)) * style.radius.per_sqrt;
    }
    return pick(style.radius_by, props, 4);
  };

  const formatValue = (value) =>
    !hasValue(value)
      ? "não informado"
      : typeof value === "number"
        ? value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })
        : String(value);

  // Rows of a popup: [label, text]. Fields and labels may use {case} (low, central, high).
  const popupRows = (spec, props, supplyCase) =>
    (spec.popup_fields || []).map(({ field, label, unit }) => {
      const value = props[resolve(field, supplyCase)];
      return [resolve(label, supplyCase), hasValue(value) && unit ? `${formatValue(value)} ${unit}` : formatValue(value)];
    });

  // The popup heading is the layer's label field (or its first popup field); that field is not
  // repeated as a row.
  const popupContent = (spec, props, supplyCase) => {
    const titleField = spec.label_field ?? spec.popup_fields?.[0]?.field;
    const rows = popupRows({ ...spec, popup_fields: (spec.popup_fields || []).filter((f) => f.field !== titleField) }, props, supplyCase);
    return { title: hasValue(props[titleField]) ? String(props[titleField]) : spec.label, rows };
  };

  // Plants the run leaves out: every shown alternative that reports the plant's node says "excluded".
  const excludedIds = (alternatives, nodeMap) => {
    const solved = (alternatives || []).filter((alt) => alt.level2 && Array.isArray(alt.level2.sources));
    if (!solved.length || !nodeMap) return new Set();
    const leftOut = solved.map((alt) => new Set(alt.level2.sources.filter((row) => row.decision === "excluded").map((row) => row.source)));
    return new Set(Object.keys(nodeMap).filter((id) => leftOut.every((set) => set.has(nodeMap[id]))));
  };

  // Why a feature is faded (empty list: it is drawn normally). It is never removed from the map.
  const fadeReasons = (spec, props, state, excluded) => {
    const id = props[spec.id_field];
    const reasons = [];
    if (!hasValue(props[resolve(spec.style.radius.field, state.supplyCase)])) reasons.push(props.evidence_class === "D" ? "sem estimativa de oferta (classe D)" : "sem estimativa de oferta");
    else if (state.selectedIds && !state.selectedIds.has(id)) reasons.push("fora dos critérios de seleção");
    if (excluded.has(id)) reasons.push("excluída pelo cálculo da alternativa mostrada");
    return reasons;
  };

  // The largest features that are not faded: a display choice, not a criterion.
  const highlighted = (spec, rows, state, excluded) => {
    const top = spec.highlight_top;
    if (!top) return [];
    const key = resolve(top.rank_by, state.supplyCase);
    return rows
      .filter((props) => !fadeReasons(spec, props, state, excluded).length && props[key] > 0)
      .sort((a, b) => b[key] - a[key])
      .slice(0, top.count);
  };

  // The nearest of the given trunks: straight-line distance only.
  const nearestTrunk = (props, trunks) => {
    let best = null;
    trunks.forEach((trunk) => {
      const km = props[`dist_${trunk.toLowerCase()}_km`];
      if (hasValue(km) && (best === null || km < best[0])) best = [km, trunk];
    });
    return best && best[1];
  };

  const ringSum = (spec, rows, km, state) =>
    rows
      .filter((props) => !state.selectedIds || state.selectedIds.has(props.__id))
      .filter((props) => hasValue(props[resolve(spec.sum_of.field, state.supplyCase)]) && props[spec.sum_of.distance_field] <= km)
      .reduce((total, props) => total + props[resolve(spec.sum_of.field, state.supplyCase)], 0);

  // Schematic links of the plants to the marked trunks. No trunk marked, no link. Each plant that
  // is drawn solid (not faded) goes to the nearest marked trunk, by straight-line distance; with
  // both trunks marked a plant is linked to one of them, so both can appear. `ends` maps
  // plant id -> trunk -> [lon, lat] of the nearest mapped point of the trunk (SP-1b).
  const tieSegments = (spec, rows, state, excluded, ends) => {
    const trunks = state.trunks || [];
    if (!trunks.length) return [];
    return rows
      .filter((props) => !fadeReasons(spec, props, state, excluded).length)
      .map((props) => {
        const trunk = nearestTrunk(props, trunks);
        const end = trunk && ends && ends[props.__id] && ends[props.__id][trunk];
        return end ? { id: props.__id, trunk, from: [props.lat, props.lon], to: [end[1], end[0]] } : null;
      })
      .filter(Boolean);
  };

  const ordered = (specs) => [...specs].sort((a, b) => a.draw_order - b.draw_order);

  const api = { resolve, pick, radiusOf, formatValue, popupRows, popupContent, excludedIds, fadeReasons, highlighted, nearestTrunk, ringSum, tieSegments, ordered };

  /* ---------- Leaflet part (browser only) ---------- */
  api.create = ({ map, specs, links, load, live, controlEl, legendEl, onError }) => {
    const L = root.L;
    const element = (tag, text, className) => {
      const node = document.createElement(tag);
      if (text !== undefined) node.textContent = text;
      if (className) node.className = className;
      return node;
    };
    const layers = ordered(specs);
    const state = { supplyCase: "central", selectedIds: null, trunks: [], alternatives: [] };
    let linkCount = 0; // links drawn at the moment
    let linkEnds = null; // plant -> trunk -> end point, loaded the first time a trunk is marked
    let linkLoad = null;
    const groups = new Map();
    const loaded = new Map(); // id -> { data, nodeMap }
    const pending = new Map();
    const visible = new Map(layers.map((spec) => [spec.id, spec.visible]));
    const specOf = (id) => layers.find((spec) => spec.id === id);

    layers.forEach((spec) => {
      map.createPane(spec.id).style.zIndex = 300 + spec.draw_order * 4;
      groups.set(spec.id, L.layerGroup());
    });
    const linkGroup = L.layerGroup();
    if (links) {
      map.createPane(links.id).style.zIndex = 300 + links.draw_order * 4;
      linkGroup.addTo(map);
    }
    const svgOf = (spec) => L.svg({ pane: spec.id });

    const popupOf = (spec, props, extra = []) => {
      const box = element("div", undefined, "modelar-popup");
      const { title, rows } = popupContent(spec, props, state.supplyCase);
      box.append(element("strong", title));
      const list = element("dl");
      rows.forEach(([label, text]) => list.append(element("dt", label), element("dd", text)));
      extra.forEach((reason) => list.append(element("dt", "Situação"), element("dd", reason)));
      box.append(list);
      return box;
    };

    const draw = {
      outline: (spec, data, group) =>
        L.geoJSON(data, { pane: spec.id, renderer: L.canvas({ pane: spec.id }), interactive: false, style: { color: spec.style.color, weight: spec.style.weight, fill: false } }).addTo(group),
      areas: (spec, data, group) =>
        L.geoJSON(data, {
          pane: spec.id, renderer: L.canvas({ pane: spec.id }), interactive: false,
          style: { color: spec.style.color, weight: spec.style.weight, fillOpacity: spec.style.fill_opacity }
        }).addTo(group),
      lines: (spec, data, group) =>
        L.geoJSON(data, {
          pane: spec.id, renderer: svgOf(spec),
          style: (feature) => ({
            color: pick(spec.style.color_by, feature.properties, ["#5f6b7a"])[0],
            weight: pick(spec.style.weight_by, feature.properties, spec.style.weight)
          }),
          onEachFeature: (feature, layer) => layer.bindPopup(() => popupOf(spec, feature.properties))
        }).addTo(group),
      points: (spec, data, group) => {
        const renderer = svgOf(spec);
        L.geoJSON(data, {
          pointToLayer: (feature, latlng) => {
            const props = feature.properties;
            const marker = L.circleMarker(latlng, {
              pane: spec.id, renderer, radius: radiusOf(spec.style, props, state.supplyCase), color: spec.style.color, weight: spec.style.weight,
              fillColor: spec.style.color, fillOpacity: pick(spec.style.fill_opacity_by, props, spec.style.fill_opacity ?? 0.5)
            });
            const name = String(props[spec.label_field]).replace(spec.label_strip ?? "", "");
            const permanent = (spec.permanent_label_when || []).some((rule) =>
              "equals" in rule ? props[rule.field] === rule.equals : new RegExp(rule.matches).test(props[rule.field]));
            return marker.bindTooltip(name, { permanent, direction: "left", className: "modelar-facility" }).bindPopup(() => popupOf(spec, props));
          }
        }).addTo(group);
      },
      markers: (spec, data, group) =>
        spec.items.forEach((item) =>
          L.marker([item.lat, item.lon], { pane: spec.id, icon: L.divIcon({ className: "modelar-point is-destination", html: item.text, iconSize: [26, 26] }) })
            .bindTooltip(item.tooltip ?? item.text).addTo(group)),
      labels: (spec, data, group) =>
        spec.items.forEach((item) => L.tooltip({ permanent: true, direction: "top", className: "modelar-trunk" }).setLatLng([item.lat, item.lon]).setContent(item.text).addTo(group))
    };

    // Layers that follow the selection are redrawn on every update; the others once.
    const dynamic = (spec) => spec.type === "rings" || Boolean(spec.id_field);

    const plantsOf = (spec) => {
      const entry = loaded.get(spec.id);
      return entry ? entry.data.features.map((feature) => ({ ...feature.properties, __id: feature.properties[spec.id_field] })) : [];
    };

    const render = (spec) => {
      const group = groups.get(spec.id);
      group.clearLayers();
      const entry = loaded.get(spec.id);
      if (spec.type === "rings") {
        const source = specOf(spec.sum_of.layer);
        const rows = plantsOf(source);
        spec.radii_km.forEach((km) => {
          L.circle([spec.center.lat, spec.center.lon], {
            pane: spec.id, renderer: svgOf(spec), radius: km * 1000, color: spec.style.color, weight: spec.style.weight,
            dashArray: spec.style.dash, fillOpacity: spec.style.fill_opacity, interactive: false
          }).addTo(group);
          const sum = ringSum(spec, rows, km, state);
          L.tooltip({ permanent: true, direction: "center", className: "modelar-ring" })
            .setLatLng([spec.center.lat - km / 111, spec.center.lon])
            .setContent(resolve(spec.label_template, state.supplyCase).replace("{km}", km).replace("{sum_mt}", formatValue(sum / 1000)))
            .addTo(group);
        });
        return;
      }
      if (spec.id_field) {
        const excluded = excludedIds(state.alternatives, entry.nodeMap);
        const top = new Set(highlighted(spec, plantsOf(spec), state, excluded).map((props) => props.__id));
        const renderer = svgOf(spec);
        const faded = [];
        const solid = [];
        entry.data.features.forEach((feature) => {
          const props = feature.properties;
          const reasons = fadeReasons(spec, props, state, excluded);
          (reasons.length ? faded : solid).push([feature, props, reasons]);
        });
        [...faded, ...solid].forEach(([feature, props, reasons]) => {
          const [lon, lat] = feature.geometry.coordinates;
          const dim = reasons.length > 0;
          const marker = L.circleMarker([lat, lon], {
            pane: spec.id, renderer, radius: radiusOf(spec.style, props, state.supplyCase),
            color: dim ? "#8a96a3" : spec.style.color, opacity: dim ? 0.55 : 1, weight: spec.style.weight,
            fillColor: dim ? "#c5ccd3" : spec.style.color, fillOpacity: dim ? 0.25 : spec.style.fill_opacity
          }).bindPopup(() => popupOf(spec, props, reasons));
          if (top.has(props[spec.id_field])) marker.bindTooltip(props[spec.label_field], { permanent: true, direction: "right", className: "modelar-mill" });
          else marker.bindTooltip(`${props[spec.label_field]}${dim ? " (esmaecida)" : ""}`);
          marker.addTo(group);
        });
        return;
      }
      draw[spec.type](spec, entry.data, group);
    };

    const ensure = (spec) => {
      if (!pending.has(spec.id)) {
        pending.set(spec.id, (async () => {
          // A ring reads the plants it sums: those load first.
          const needs = spec.sum_of?.layer;
          if (needs) await ensure(specOf(needs));
          const data = spec.file ? await load(spec.file) : null;
          const nodeMap = spec.node_map ? await load(spec.node_map) : null;
          if (!live()) return;
          loaded.set(spec.id, { data, nodeMap });
          render(spec);
          drawLegend();
        })().catch((error) => { pending.delete(spec.id); onError(error); }));
      }
      return pending.get(spec.id);
    };

    const trunkColours = () => layers.find((spec) => spec.style?.color_by)?.style.color_by.values ?? {};

    // Draws the links of the current selection (all of it from state: nothing is kept between calls).
    const drawLinks = () => {
      linkGroup.clearLayers();
      linkCount = 0;
      const source = links && specOf(links.follows);
      const plants = source && loaded.get(source.id);
      if (plants && linkEnds && state.trunks.length) {
        const colours = trunkColours();
        const excluded = excludedIds(state.alternatives, plants.nodeMap);
        tieSegments(source, plantsOf(source), state, excluded, linkEnds).forEach((seg) => {
          L.polyline([seg.from, seg.to], {
            pane: links.id, renderer: L.svg({ pane: links.id }), color: colours[seg.trunk]?.[0] ?? "#6a1b9a",
            weight: links.style.weight, dashArray: links.style.dash, interactive: false
          }).addTo(linkGroup);
          linkCount += 1;
        });
      }
      drawLegend();
    };
    // Loads what the links need the first time a trunk is marked; marking none loads nothing.
    const renderLinks = () => {
      if (!links || !state.trunks.length) { drawLinks(); return Promise.resolve(); }
      linkLoad ??= Promise.all([ensure(specOf(links.follows)), load(links.file)])
        .then(([, ends]) => { linkEnds = ends; })
        .catch((error) => { linkLoad = null; onError(error); });
      return linkLoad.then(() => { if (live()) drawLinks(); });
    };

    const drawLegend = () => {
      // every item names the layer that draws it: no legend without an active layer
      const swatch = (layer, colour, text) => {
        const item = element("span", undefined, "modelar-key");
        item.dataset.layer = layer;
        const box = element("i");
        box.style.background = colour;
        item.append(box, text);
        return item;
      };
      legendEl.replaceChildren(element("strong", "Camadas de contexto"));
      const note = (layer, text) => {
        const item = element("span", text, "modelar-key");
        item.dataset.layer = layer;
        return item;
      };
      layers.filter((spec) => visible.get(spec.id) && loaded.has(spec.id)).forEach((spec) => {
        if (spec.style?.color_by) {
          Object.values(spec.style.color_by.values).forEach(([colour, text]) => legendEl.append(swatch(spec.id, colour, text)));
          legendEl.append(note(spec.id, spec.legend));
        } else legendEl.append(swatch(spec.id, spec.style?.color ?? "#071a2b", spec.legend));
      });
      if (links && linkCount > 0) legendEl.append(note(links.id, `${links.legend} (${linkCount} desenhadas)`));
    };

    const show = (spec, on) => {
      visible.set(spec.id, on);
      const group = groups.get(spec.id);
      if (!on) group.remove();
      else {
        group.addTo(map);
        ensure(spec);
      }
      drawLegend();
    };

    controlEl.replaceChildren(element("legend", "Camadas de contexto"));
    layers.forEach((spec) => {
      const label = element("label");
      label.title = spec.attribution;
      const input = element("input");
      input.type = "checkbox";
      input.dataset.contextLayer = spec.id;
      input.checked = spec.visible;
      input.addEventListener("change", () => show(spec, input.checked));
      label.append(input, ` ${spec.label}`);
      controlEl.append(label);
      if (spec.visible) show(spec, true);
    });
    controlEl.hidden = !layers.length;
    drawLegend();

    return {
      // state: { supplyCase, selectedIds (Set | null: no criteria), trunks, alternatives (shown) }
      // Returns a promise that settles when the links of this selection are drawn.
      update: (next) => {
        Object.assign(state, next);
        layers.filter((spec) => dynamic(spec) && loaded.has(spec.id)).forEach(render);
        return renderLinks();
      },
      linkCount: () => linkCount,
      destroy: () => { groups.forEach((group) => group.remove()); linkGroup.remove(); }
    };
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarContext = api;
})(typeof self !== "undefined" ? self : globalThis);
