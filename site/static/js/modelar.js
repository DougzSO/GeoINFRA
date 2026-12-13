(() => {
  const root = document.getElementById("modelar");
  if (!root || !window.L) return;

  const base = root.dataset.base;
  const status = root.querySelector(".modelar-status");
  const tbody = root.querySelector("tbody");
  const detail = root.querySelector(".modelar-detail");
  const legend = root.querySelector(".modelar-legend");

  // Categorical styles (colour plus dash pattern), deliberately not green/red.
  const STYLES = {
    SCREENING_PASS: { color: "#0b4f9c", dashArray: null, text: "contínuo azul" },
    RESTRICTED: { color: "#c25e00", dashArray: "10 6", text: "tracejado laranja" },
    REJECTED: { color: "#8b1e8f", dashArray: "2 7", text: "pontilhado roxo" },
    INSUFFICIENT_DATA: { color: "#555", dashArray: "14 5 2 5", text: "traço-ponto cinza" }
  };
  const CONSTRAINTS = {
    uc_exclusao: "#4a1486",
    uc_mona_rvs: "#807dba",
    uc_apa: "#9e9ac8",
    uc_uso_sustentavel: "#9e9ac8",
    zona_amortecimento: "#bcbddc",
    assentamento: "#8c8c3e",
    sitio_arqueologico: "#d6337c",
    caverna: "#1f1f1f",
    terra_indigena: "#a0522d",
    quilombola: "#d9a400"
  };

  const element = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const number = (value, digits = 1) =>
    value === "" || value === undefined || value === null
      ? "–"
      : Number(value).toLocaleString("pt-BR", { maximumFractionDigits: digits });
  const load = async (name) => {
    const response = await fetch(base + name);
    if (!response.ok) throw new Error(`${name}: HTTP ${response.status}`);
    return response.json();
  };

  const map = L.map("modelar-map", { preferCanvas: true });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 16,
    opacity: 0.55,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  // Draw order: rasters, polygons, rivers, originals, corridors.
  [["rasters", 350], ["areas", 360], ["water", 370], ["originals", 410], ["corridors", 420]].forEach(
    ([name, zIndex]) => {
      map.createPane(name).style.zIndex = zIndex;
    }
  );

  const overlays = {};
  let meta;
  let corridors = [];
  let selected = null;
  const filters = {};

  const label = (id) => id.replace("HYP-ES-", "");
  const visible = () =>
    corridors.filter((feature) =>
      Object.entries(filters).every(([key, value]) => !value || feature.properties[key] === value)
    );

  const corridorLayer = L.layerGroup().addTo(map);
  const originalLayer = L.layerGroup().addTo(map);
  let originals = null;

  const drawOriginals = () => {
    originalLayer.clearLayers();
    if (!originals || !root.querySelector('[data-layer="original"]').checked) return;
    const shown = new Set(visible().map((feature) => feature.properties.corridor_id));
    originals.features
      .filter((feature) => shown.has(feature.properties.corridor_id))
      .forEach((feature) => {
        L.polyline(feature.geometry.coordinates.map(([lon, lat]) => [lat, lon]), {
          pane: "originals", color: "#111", weight: 1.5, dashArray: "1 5", interactive: false
        }).addTo(originalLayer);
      });
  };

  const draw = () => {
    const rows = visible();
    if (selected && !rows.includes(selected)) selected = null;
    corridorLayer.clearLayers();
    rows.forEach((feature) => {
      if (!feature.geometry) return;
      const properties = feature.properties;
      const style = STYLES[properties.classification];
      const active = feature === selected;
      const line = feature.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
      if (active) {
        L.polyline(line, { pane: "corridors", color: "#fff", weight: 10 }).addTo(corridorLayer);
      }
      L.polyline(line, {
        pane: "corridors",
        color: style.color,
        dashArray: style.dashArray,
        weight: active ? 5 : 2.5,
        opacity: selected && !active ? 0.35 : 0.9
      })
        .bindTooltip(`${label(properties.corridor_id)} · ${properties.classification} · ${number(properties.length_km)} km`, { sticky: true })
        .on("click", () => select(feature))
        .addTo(corridorLayer);
    });

    tbody.replaceChildren(
      ...rows.map((feature) => {
        const p = feature.properties;
        const row = element("tr");
        row.tabIndex = 0;
        if (feature === selected) row.className = "is-selected";
        const badge = element("span", p.classification, `modelar-badge is-${p.classification.toLowerCase()}`);
        const change = p.length_change_pct === "" || p.length_change_pct === undefined
          ? "–"
          : `${Number(p.length_change_pct) > 0 ? "+" : ""}${number(p.length_change_pct)}%`;
        [
          label(p.corridor_id), meta.origins[p.origin_id], p.destination_name, p.scenario, badge,
          number(p.length_km), change, number(p.watercourse_crossings, 0), number(p.car_app_km, 2)
        ].forEach((value) => {
          const cell = element("td");
          cell.append(value);
          row.append(cell);
        });
        row.addEventListener("click", () => select(feature));
        row.addEventListener("keydown", (event) => {
          if (event.key === "Enter") select(feature);
        });
        return row;
      })
    );
    status.textContent = `${rows.length} de ${corridors.length} alternativas. Restritas e rejeitadas permanecem listadas para auditoria e não são recomendadas. Selecione uma linha para ver os detalhes.`;
    describe();
    drawOriginals();
  };

  const describe = () => {
    detail.replaceChildren();
    if (!selected) return;
    const p = selected.properties;
    const scenarios = meta.scenarios;
    const resolve = (name) => {
      const scenario = scenarios[name];
      if (!scenario.extends) return scenario;
      const parent = resolve(scenario.extends);
      return { ...parent, ...scenario, penalties: { ...parent.penalties, ...scenario.penalties } };
    };
    const scenario = resolve(p.scenario);
    const blocked = Object.entries(meta.classes)
      .filter(([, spec]) => scenario.block.includes(spec.group))
      .map(([, spec]) => spec.label);
    const penalties = Object.entries(scenario.penalties)
      .filter(([key]) => !scenario.block.includes(meta.classes[key].group))
      .map(([key, weight]) => `${meta.classes[key].label} (+${weight})`);
    const crossed = Object.entries(meta.classes)
      .filter(([key]) => Number(p[`km_${key}`]) > 0)
      .map(([key, spec]) => `${spec.label}: ${number(p[`km_${key}`])} km [${spec.group}]`);

    const list = element("dl");
    const add = (term, value) => {
      list.append(element("dt", term), element("dd", value || "–"));
    };
    add("Classificação", `${p.classification}${p.reasons ? ` — ${p.reasons}` : " — nenhum critério avaliado disparou"}`);
    add("Trajeto", `${meta.origins[p.origin_id]} → ${p.destination_name}`);
    add("Extensão", `${number(p.length_km)} km · índice de resistência ${number(p.resistance_index_km)} (não é custo)`);
    add("Cenário", `${p.scenario}: ${scenarios[p.scenario].description}`);
    add("Bloqueados", blocked.join("; "));
    add("Penalidades", penalties.join("; ") || "nenhuma");
    add("Classes atravessadas", crossed.join("; ") || "nenhuma");
    add("Distâncias", `terra indígena ou quilombola: ${number(p.distance_ti_quilombola_km)} km · UC (exceto APA): ${number(p.distance_uc_km)} km`);
    add("Cursos d'água", `${number(p.watercourse_crossings, 0)} travessias estimadas na grade · APP do CAR: ${number(p.car_app_km, 2)} km`);
    add("Comparação com o 8B", p.original_length_km
      ? `original ${number(p.original_length_km)} km · ${number(100 * p.share_within_1km_of_original, 0)}% a até 1 km do traçado original · afastamento máximo ${number(p.hausdorff_to_original_km)} km`
      : "sem original correspondente (cenário novo ou destino diferente)");
    add("Redundância", p.redundant_with ? `praticamente coincide com ${p.redundant_with}` : "sem alternativa quase coincidente");
    add("Trechos compartilhados", `até ${number(100 * p.share_with_other_origins, 0)}% com corredor de outra origem`);
    add("Resolução (500 m)", p.length_coarse_km
      ? `${number(p.length_coarse_km)} km · ${number(100 * p.share_coarse_within_1km, 0)}% a até 1 km · ${p.classification_coarse}`
      : "sem resultado");
    if (Number(p.origin_offset_km) > 0) {
      add("Origem deslocada", `${number(p.origin_offset_km, 2)} km até a célula transponível mais próxima`);
    }
    add("Limitações", "Alternativa HYPOTHETICAL: pesos não calibrados, dados de escalas diferentes, sem validação de campo, engenharia, licenciamento ou custo.");
    detail.append(element("h2", label(p.corridor_id)), list);
  };

  const select = (feature) => {
    selected = feature === selected ? null : feature;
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
    legend.replaceChildren(element("strong", "Legenda"));
    Object.entries(STYLES).forEach(([name, style]) => legend.append(swatch(style.color, `${name} (${style.text})`)));
    legend.append(swatch("#111", "Traçado original 8B (pontilhado preto)"), swatch("#111", "● origem · ■ destino"));
    const on = (name) => root.querySelector(`[data-layer="${name}"]`).checked;
    if (on("constraints")) {
      legend.append(
        swatch(CONSTRAINTS.uc_exclusao, "UC de exclusão (A)"), swatch(CONSTRAINTS.uc_mona_rvs, "MONA / RVS (B)"),
        swatch(CONSTRAINTS.uc_apa, "Demais UC (C)"), swatch(CONSTRAINTS.terra_indigena, "Terra indígena (B)"),
        swatch(CONSTRAINTS.quilombola, "Quilombola (B)"), swatch(CONSTRAINTS.sitio_arqueologico, "Sítio arqueológico (B)"),
        swatch(CONSTRAINTS.caverna, "Caverna (B)"), swatch(CONSTRAINTS.zona_amortecimento, "Zona de amortecimento (C)"),
        swatch(CONSTRAINTS.assentamento, "Assentamento (C)")
      );
    }
    if (on("app")) legend.append(swatch("#00a6b5", "APP do CAR cruzada"));
    ["land_use", "slope", "other"].filter(on).forEach((name) => {
      meta.legend[name].forEach(([text, colour]) => legend.append(swatch(colour, text)));
    });
  };

  const vectorOptions = {
    constraints: ["areas", (feature) => ({
      color: CONSTRAINTS[feature.properties.class], weight: 1, fillOpacity: feature.properties.group === "C" ? 0.12 : 0.4
    })],
    app: ["water", () => ({ color: "#00a6b5", weight: 1, fillOpacity: 0.7 })],
    rivers: ["water", () => ({ color: "#2b83ba", weight: 1.2, opacity: 0.8 })]
  };

  const toggle = async (name, on) => {
    if (name === "original") {
      originals ??= await load("original.geojson");
      drawOriginals();
      drawLegend();
      return;
    }
    if (!overlays[name]) {
      if (vectorOptions[name]) {
        const [pane, style] = vectorOptions[name];
        overlays[name] = load(`${name}.geojson`).then((data) => L.geoJSON(data, {
          pane,
          style,
          renderer: L.canvas({ pane }),
          interactive: false
        }));
      } else {
        overlays[name] = Promise.resolve(L.imageOverlay(`${base}${name}.png`, meta.bounds, { pane: "rasters", opacity: 0.8 }));
      }
    }
    const layer = await overlays[name];
    const current = root.querySelector(`[data-layer="${name}"]`).checked;
    if (on && current) layer.addTo(map);
    else layer.remove();
    drawLegend();
  };

  const start = async () => {
    const [loadedMeta, data, state] = await Promise.all([
      load("meta.json"), load("corridors.geojson"), load("state.geojson")
    ]);
    meta = loadedMeta;
    corridors = data.features;
    const outline = L.geoJSON(state, { pane: "areas", style: { color: "#071a2b", weight: 1.5, fill: false }, interactive: false }).addTo(map);
    map.fitBounds(outline.getBounds(), { padding: [8, 8] });
    // Optional shareable view: ?view=lat,lon,zoom
    const view = new URLSearchParams(window.location.search).get("view")?.split(",").map(Number);
    if (view?.length === 3 && view.every(Number.isFinite)) map.setView([view[0], view[1]], view[2]);
    meta.points.forEach((point) => {
      const origin = point.kind === "origin";
      L.marker([point.lat, point.lon], {
        icon: L.divIcon({ className: `modelar-point${origin ? "" : " is-destination"}`, html: point.id, iconSize: [26, 26] })
      }).bindTooltip(point.name).addTo(map);
    });

    const params = new URLSearchParams(window.location.search);
    const choices = {
      origin_id: Object.entries(meta.origins).map(([id, name]) => [id, `${id} · ${name}`]),
      destination_id: Object.entries(meta.destinations).map(([id, name]) => [id, `${id} · ${name}`]),
      scenario: Object.entries(meta.scenarios).map(([id, spec]) => [id, `${id} · ${spec.description}`]),
      classification: Object.keys(STYLES).map((id) => [id, id])
    };
    root.querySelectorAll("[data-filter]").forEach((select_) => {
      const key = select_.dataset.filter;
      select_.append(new Option("Todos", ""), ...choices[key].map(([id, text]) => new Option(text, id)));
      const wanted = params.get(key) ?? (key === "scenario" ? "S_base" : "");
      select_.value = choices[key].some(([id]) => id === wanted) ? wanted : "";
      filters[key] = select_.value;
      select_.addEventListener("change", () => {
        filters[key] = select_.value;
        draw();
      });
    });

    selected = corridors.find((feature) => label(feature.properties.corridor_id) === params.get("corridor")) || null;
    draw();
    const wantedLayers = params.get("layers")?.split(",");
    root.querySelectorAll("[data-layer]").forEach((input) => {
      if (wantedLayers) input.checked = wantedLayers.includes(input.dataset.layer);
      input.addEventListener("change", () => toggle(input.dataset.layer, input.checked));
      if (input.checked) toggle(input.dataset.layer, true);
    });
    drawLegend();
  };

  start().catch((error) => {
    status.textContent = `Não foi possível carregar os dados do estudo (${error.message}).`;
  });
})();
