(() => {
  "use strict";
  /* "Resultados derivados" of the Explorar page: SP/ES default alternatives and three OD examples.
     Everything drawn here is an output of the portal (docs/results), not observed infrastructure:
     dashed violet lines, a badge in every popup, and a link back to the Modelar. */
  const section = document.getElementById("derived-section");
  const map = window.GeoInfraMap;
  if (!section || !map || !window.L) return;

  const list = document.getElementById("derived-layer-list");
  const status = document.getElementById("derived-status");
  const counter = document.querySelector('[data-count-for="derivados"]');
  const legend = document.querySelector('[data-legend-id="derived"]');
  const COLOR = { pipeline: "#b5179e", road: "#7b3fbf", rail: "#3a0ca3", ship: "#5e60ce", default: "#7b3fbf" };
  const DASH = { pipeline: "10 6", road: "4 6", rail: "14 5 3 5", ship: "2 6", default: "8 6" };
  const MODE_NAME = { pipeline: "duto", road: "caminhão", rail: "ferrovia", ship: "navio" };
  const layers = new Map(); // key -> L.featureGroup
  const toggles = new Map();
  let loaded = false;

  const number = (value, digits = 0) => (Number.isFinite(value) ? value.toLocaleString("pt-BR", { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—");
  const element = (tag, props = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (key === "text") node.textContent = value;
      else if (value !== undefined) node.setAttribute(key, value);
    }
    node.append(...children);
    return node;
  };
  const popup = (title, ...lines) => {
    const box = element("div", { class: "map-derived-popup" }, element("span", { class: "map-derived-badge", text: "RESULTADO DERIVADO · TRIAGEM" }), element("br"), element("strong", { text: title }));
    for (const text of lines) box.append(element("small", { text }));
    box.append(element("small", { text: "Não é infraestrutura observada nem rota validada; custo parcial." }));
    return box;
  };
  const style = (mode, weight = 3) => ({ color: COLOR[mode] ?? COLOR.default, weight, opacity: 0.9, dashArray: DASH[mode] ?? DASH.default, lineCap: "butt" });

  const refresh = () => {
    const active = [...toggles.values()].filter((toggle) => toggle.checked).length;
    if (counter) counter.textContent = `${active} ${active === 1 ? "ativada" : "ativadas"}`;
    if (legend) legend.hidden = active === 0;
  };

  const register = (key, label, detail, build) => {
    const id = `layer-derived-${key}`;
    const input = element("input", { id, type: "checkbox" });
    const copy = element("span", { class: "map-layer-copy" }, element("strong", { text: label }), element("small", { text: detail }));
    const row = element("label", { class: "map-layer-toggle", for: id }, input, element("span", { class: "layer-symbol layer-derived", "aria-hidden": "true" }), copy);
    toggles.set(key, input);
    input.addEventListener("change", () => {
      if (input.checked) {
        if (!layers.has(key)) layers.set(key, build());
        layers.get(key).addTo(map);
        const bounds = layers.get(key).getBounds();
        if (bounds.isValid()) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 9 });
      } else if (layers.has(key)) map.removeLayer(layers.get(key));
      refresh();
    });
    return row;
  };

  const pilotDetail = (g) => `${g.status === "optimal" ? "ótimo" : g.status} · ${number(g.delivered_kt_per_year, 1)} kt/ano · LCOT ${number(g.lcot, 2)} ${g.currency}/t (${g.base_year})`;
  const buildPilot = (data, g) => () => {
    const features = data.features.filter((f) => f.properties.group === g.group);
    const also = g.same_drawing_as?.length ? ` Mesmo desenho e resultado da(s) alternativa(s): ${g.same_drawing_as.join(", ")}.` : "";
    return L.featureGroup([L.geoJSON({ type: "FeatureCollection", features }, {
      style: (f) => ({ ...style("pipeline", f.properties.reference ? 4 : 2), dashArray: f.properties.reference ? "12 6" : "5 5" }),
      onEachFeature: (f, layer) => layer.bindPopup(popup(`${g.title}: alternativa ${g.alternative}${g.demonstration ? " (demonstração hipotética)" : ""}`, g.name, pilotDetail(g), `Tronco ${number(g.trunk_km, 1)} km; ramais ${number(g.branch_km, 1)} km; segmento de ${number(f.properties.km, 1)} km (linha esquemática entre nós do grafo).${also}`))
    })]);
  };
  const buildPair = (data, g) => () => {
    const bundle = L.featureGroup();
    const best = (alt) => g.alternatives.find((a) => a.id === alt);
    L.geoJSON({ type: "FeatureCollection", features: data.features.filter((f) => f.properties.pair === g.pair && f.properties.kind === "leg") }, {
      style: (f) => style(f.properties.mode, 3),
      onEachFeature: (f, layer) => {
        const a = best(f.properties.alternative);
        layer.bindPopup(popup(`${g.name}: ${a.name}`, `Trecho de ${MODE_NAME[f.properties.mode] ?? f.properties.mode}, ${number(f.properties.km, 1)} km`, `Alternativa ${a.id}: ${number(a.km_total, 1)} km, LCOT ${number(a.lcot, 2)} ${g.currency}/t (${g.base_year}) para ${number(g.flow_kt_per_year)} kt/ano (vazão ilustrativa)`));
      }
    }).addTo(bundle);
    for (const [role, point] of [["Origem", g.origin], ["Destino", g.dest]]) {
      L.circleMarker([point[1], point[0]], { radius: 7, color: "#7b3fbf", weight: 3, fillColor: "#fff", fillOpacity: 1, dashArray: "3 3" })
        .bindPopup(popup(`${role} do exemplo ${g.name}`, `${number(point[0], 4)}; ${number(point[1], 4)} (lon; lat, EPSG:4674)`)).addTo(bundle);
    }
    return bundle;
  };

  const load = async () => {
    if (loaded) return;
    loaded = true;
    status.textContent = "Carregando resultados derivados...";
    try {
      const fetchJson = async (url) => {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
        return response.json();
      };
      const [pilots, od] = await Promise.all([fetchJson(section.dataset.pilotsUrl), fetchJson(section.dataset.odUrl)]);
      list.replaceChildren(element("p", { class: "map-derived-group", text: "ALTERNATIVAS PADRÃO DOS PILOTOS" }));
      for (const g of pilots.groups) {
        const label = `${g.title}: alternativa ${g.alternative}${g.demonstration ? " (hipotética)" : ""}`;
        list.append(register(g.group, label, pilotDetail(g), buildPilot(pilots, g)));
      }
      list.append(element("p", { class: "map-derived-group", text: "EXEMPLOS DE ORIGEM E DESTINO LIVRES" }));
      for (const g of od.groups) {
        const lcots = g.alternatives.map((a) => a.lcot);
        list.append(register(g.pair, `Exemplo ${g.pair.replace("par-", "")}: ${g.name}`, `${g.alternatives.length} alternativas, LCOT ${number(Math.min(...lcots), 2)} a ${number(Math.max(...lcots), 2)} ${g.currency}/t · ${number(g.flow_kt_per_year)} kt/ano (ilustrativo)`, buildPair(od, g)));
      }
      status.textContent = `${pilots.groups.length + od.groups.length} resultados disponíveis. Fonte: docs/results (gerados por script); triagem, não validação.`;
    } catch (error) {
      loaded = false;
      list.replaceChildren(element("small", { class: "multimodal-layer-status", text: "Não foi possível carregar os resultados derivados." }));
      status.textContent = `Falha: ${error.message}`;
    }
  };

  section.addEventListener("toggle", () => { if (section.open) load(); });
  if (section.open) load();
  refresh();
})();
