// Corridor screening view. One instance per selection; `destroy` discards it.
(window.GeoInfraViews ??= {}).corridors = (root, context, saved) => {
  const { pilot, load: fetchData, isCurrent } = context;
  const { base, shared, previous } = pilot.data; // shared: unchanged since 8C
  let alive = true;
  const status = root.querySelector(".modelar-status");
  const tbody = root.querySelector("tbody");
  const detail = root.querySelector(".modelar-detail");
  const legend = root.querySelector(".modelar-legend");

  // Categorical styles (colour plus dash pattern), deliberately not green/red.
  const STYLES = {
    NO_CONFLICT: { color: "#0b4f9c", dashArray: null, text: "contínuo azul" },
    REQUIRES_ASSESSMENT: { color: "#c25e00", dashArray: "10 6", text: "tracejado laranja" },
    INCOMPATIBLE: { color: "#8b1e8f", dashArray: "2 7", text: "pontilhado roxo" },
    INSUFFICIENT_DATA: { color: "#555", dashArray: "14 5 2 5", text: "traço-ponto cinza" }
  };
  const CONSTRAINTS = {
    uc_exclusao: ["#4a1486", "UC de proteção integral e RPPN"],
    uc_mona_rvs: ["#807dba", "Monumento natural e refúgio"],
    uc_apa: ["#9e9ac8", "APA e outras UC de uso sustentável"],
    uc_uso_sustentavel: ["#9e9ac8", null],
    zona_amortecimento: ["#bcbddc", "Zona de amortecimento"],
    assentamento: ["#8c8c3e", "Assentamento"],
    terra_indigena: ["#a0522d", "Terra indígena"],
    quilombola: ["#d9a400", "Território quilombola"]
  };
  // Order in which conditions are summarised in the table.
  const PRIORITY = ["exclusion", "consultation", "technical", "condition"];

  const element = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const number = (value, digits = 1) =>
    value === "" || value === undefined || value === null
      ? "indisponível"
      : Number(value).toLocaleString("pt-BR", { maximumFractionDigits: digits });
  const signed = (value) => `${value > 0 ? "+" : ""}${number(value)}`;
  const load = (name, from = base) => fetchData(from + name);
  const live = () => alive && isCurrent();

  const map = L.map(root.querySelector(".modelar-map"), { preferCanvas: true });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 16,
    opacity: 0.55,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  L.control.scale({ imperial: false, maxWidth: 160 }).addTo(map);
  // The map has a view and tiles from the first moment, before any study data arrives.
  map.fitBounds(pilot.bounds || [[-33.8, -73.9], [5.3, -34.7]]);
  const stopWatching = window.GeoInfraMap.observe(map, root.querySelector(".modelar-map"), () => alive);
  // Filters exist (with "Todos") on mount; the options of the study are added when its data arrive.
  root.querySelectorAll("[data-filter]").forEach((select_) => select_.append(new Option("Todos", "")));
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

  const key = (p) => p.corridor_id.replace(pilot.id_prefix, "");
  const originName = (p) => meta.origins[p.origin_id];
  const destinationName = (p) => meta.destinations[p.destination_id];
  const scenarioName = (p) => meta.scenarios[p.scenario].name;
  const route = (p) => `${originName(p)} → ${destinationName(p)}`;
  const sorted = (p) =>
    [...p.reasons].sort((a, b) => PRIORITY.indexOf(a.category) - PRIORITY.indexOf(b.category));
  const matches = (p, name, value) =>
    name === "reason" ? p.reasons.some((reason) => reason.short === value) : p[name] === value;
  const visible = () =>
    corridors.filter((feature) =>
      Object.entries(filters).every(([name, value]) => !value || matches(feature.properties, name, value))
    );

  const corridorLayer = L.layerGroup().addTo(map);
  const originalLayer = L.layerGroup().addTo(map);
  let originals = null;

  // Earlier scenario that each current one replaces; the others are new.
  const BEFORE = pilot.previous_scenarios ?? {};
  const drawOriginals = () => {
    originalLayer.clearLayers();
    if (!originals || !root.querySelector('[data-layer="original"]').checked) return;
    const shown = new Set(visible().map(({ properties: p }) => `${pilot.id_prefix}${p.origin_id}-${p.destination_id}-${BEFORE[p.scenario]}`));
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
      const p = feature.properties;
      const style = STYLES[p.classification];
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
        .bindTooltip(`${route(p)} · ${scenarioName(p)} · ${number(p.length_km)} km`, { sticky: true })
        .on("click", () => select(feature))
        .addTo(corridorLayer);
    });

    tbody.replaceChildren(
      ...rows.map((feature) => {
        const p = feature.properties;
        const row = element("tr");
        row.tabIndex = 0;
        if (feature === selected) row.className = "is-selected";
        const badge = element("span", meta.classifications[p.classification], `modelar-badge is-${p.classification.toLowerCase()}`);
        const shorts = sorted(p).map((reason) => reason.short);
        const summary = shorts.slice(0, 3).join(" · ") + (shorts.length > 3 ? ` · +${shorts.length - 3}` : "");
        const change = p.scenario === meta.reference_scenario
          ? "referência"
          : `${signed(p.delta_km)} km (${signed(p.delta_pct)}%)`;
        [
          originName(p), destinationName(p), p.mode === "pipeline" ? "Duto (hipótese)" : "Ainda não definido", scenarioName(p),
          number(p.length_km), change, badge, stability(p), summary || "nenhum"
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
    status.textContent = `${rows.length} de ${corridors.length} alternativas. Selecione uma linha ou um traçado para ver evidências e limitações.`;
    describe();
    drawOriginals();
    drawLegend();
  };

  const stability = (p) => {
    if (!p.robustness) return "não testada neste cenário";
    const r = p.robustness;
    return `${r.stable ? "alta" : "sensível aos pesos"} · ${number(r.runs_ge_90, 0)}% das rodadas`;
  };

  const describe = () => {
    detail.replaceChildren();
    if (!selected) return;
    const p = selected.properties;
    const section = (title, entries) => {
      if (!entries.length) return;
      const list = element("dl");
      entries.forEach(([term, value]) => list.append(element("dt", term), element("dd", value)));
      detail.append(element("h3", title), list);
    };

    detail.append(element("h2", route(p)));
    section("Alternativa", [
      ["Classificação da triagem", `${meta.classifications[p.classification]}. Não é confirmação de impedimento legal nem de inviabilidade.`],
      ["Modal", p.mode === "pipeline" ? "Hipótese de duto, só neste cenário" : "Ainda não definido (corredor terrestre preliminar)"],
      ["Cenário", `${scenarioName(p)}. ${meta.scenarios[p.scenario].description}`]
    ]);
    Object.entries(meta.categories).forEach(([category, title]) => {
      section(title, p.reasons
        .filter((reason) => reason.category === category)
        .map((reason) => {
          const source = reason.metric === "app_car_km" ? "declarada" : "calculada";
          const small = reason.km < 0.25 ? "; menor que a célula de 250 m, verificar a posição" : "";
          return [reason.short, `${reason.text} Extensão ${source}: ${number(reason.km, 2)} km${small}.`];
        }));
    });
    if (p.pipeline_triggers.length) {
      section("Gatilhos legais se o modal for duto (manifestação, não proibição)", p.pipeline_triggers.map((text) => ["Situação identificada", text]));
    }
    if (p.robustness) {
      const r = p.robustness;
      section("Robustez do traçado de referência", [
        ["Estabilidade", r.stable ? "alta, pelo indicador 90%/90%" : "sensível aos pesos: trate como alternativa exploratória, não como localização preferida"],
        ["Rodadas que mantêm o traçado", `80% do traçado: ${number(r.runs_ge_80, 0)}% das rodadas · 90%: ${number(r.runs_ge_90, 0)}% · 95%: ${number(r.runs_ge_95, 0)}%`],
        ["Sobreposição mediana", `${number(r.median_near, 0)}% de cada novo traçado fica a até 1 km deste`],
        ["Trechos recorrentes", `${number(r.cells_90, 0)}% das células deste traçado aparecem em 90% ou mais das rodadas`],
        ["Comprimento nas rodadas", `de ${number(r.length_p05)} a ${number(r.length_p95)} km (percentis 5 e 95)`],
        ["Resolução da grade (500 m)", `comprimento ${signed(r.resolution_length_pct)}% · ${number(r.resolution_near, 0)}% deste traçado a até 1 km · rodadas estáveis a 500 m: ${number(r.runs_ge_90_500m, 0)}%`],
        ["Condicionantes presentes em 90% ou mais das rodadas", r.persistent.join("; ") || "nenhuma"]
      ]);
    }
    section("Penalização espacial aplicada no roteamento", [
      ["Classes atravessadas", p.penalised.join("; ") || "nenhuma"]
    ]);
    section("Valores calculados", [
      ["Distância estimada", `${number(p.length_km)} km · linha reta ${number(p.straight_km)} km · fator de desvio ${number(p.detour_factor, 2)}`],
      ["Variação sobre a referência", p.scenario === meta.reference_scenario ? "este é o cenário de referência" : `${signed(p.delta_km)} km (${signed(p.delta_pct)}%)`],
      ["Declividade (modelo de superfície)", `média ${number(p.slope_mean_pct)}% · máxima ${number(p.slope_max_pct)}% · ${number(p.km_slope_30)} km com 30% ou mais`],
      ["Vegetação e ocupação", `mata nativa ou em regeneração ${number(p.km_native_vegetation)} km · área urbanizada ${number(p.km_urban)} km`],
      ["Terreno", `planície de várzea ou flúvio-marinha ${number(p.km_floodplain)} km · setor de risco ${number(p.km_risk_sector)} km`],
      ["Cursos d'água", `${number(p.watercourse_crossings, 0)} eventos de travessia (${number(p.crossings_minor, 0)} pequenos, ${number(p.crossings_medium, 0)} médios, ${number(p.crossings_major, 0)} grandes) · ${number(p.km_water)} km em massa d'água`],
      ["Proximidade ao cenário de referência", p.scenario === meta.reference_scenario ? "este é o traçado de referência" : `${number(p.near_reference_pct, 0)}% deste traçado a até 1 km da referência · ${number(p.reference_near_pct, 0)}% da referência a até 1 km deste`],
      ["Distâncias (não classificam)", `terra indígena ${number(p.distance_ti_km)} km · território quilombola ${number(p.distance_quilombo_km)} km`],
      ["Autorizações de pesquisa mineral", `${number(p.km_mining_research)} km (informativo)`]
    ]);
    section("Informação declarada", [
      ["APP no CAR", p.car_app_km === "" ? "não consultada para este traçado novo; não significa ausência de APP" : `${number(p.car_app_km, 2)} km sobre geometrias declaradas; validação não confirmada`]
    ]);
    section("Informação insuficiente", [
      ["Uso do solo não mapeado", `${number(p.unknown_pct)}% do traçado`],
      ["Não avaliado ou indisponível", meta.not_available.join("; ")]
    ]);
    detail.append(element("p", "Alternativa hipotética: pesos não calibrados, dados de escalas diferentes, sem validação de campo, engenharia, licenciamento ou custo.", "modelar-sources"));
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
    const chosen = meta.scenarios[filters.scenario]?.name ?? "todos os cenários";
    legend.append(
      element("span", `Versão ${meta.version} · grade de 250 m · cenário: ${chosen}`, "modelar-key"),
      element("span", "Linhas: corredores hipotéticos calculados. Áreas e rios: dados de referência.", "modelar-key")
    );
    const present = new Set(corridors.map((feature) => feature.properties.classification));
    Object.entries(STYLES)
      .filter(([name]) => present.has(name))
      .forEach(([name, style]) => legend.append(swatch(style.color, `${meta.classifications[name]} (${style.text})`)));
    meta.points.forEach((point) => {
      legend.append(element("span", `${point.kind === "origin" ? "●" : "■"} ${point.marker} · ${point.kind === "origin" ? "Origem" : "Destino"}: ${meta[point.kind === "origin" ? "origins" : "destinations"][point.id]}`, "modelar-key"));
    });
    const on = (name) => root.querySelector(`[data-layer="${name}"]`).checked;
    if (on("original")) legend.append(swatch("#111", "Versão anterior 8D (pontilhado preto)"));
    if (on("constraints")) {
      Object.values(CONSTRAINTS)
        .filter(([, text]) => text)
        .forEach(([colour, text]) => legend.append(swatch(colour, text)));
    }
    if (on("app")) legend.append(swatch("#00a6b5", "APP declarada no CAR"));
    ["frequency", "land_use", "slope", "other"].filter(on).forEach((name) => {
      meta.legend[name].forEach(([text, colour]) => legend.append(swatch(colour, text)));
    });
  };

  const vectorOptions = {
    constraints: ["areas", previous, (feature) => ({
      color: CONSTRAINTS[feature.properties.class][0], weight: 1, fillOpacity: feature.properties.group === "C" ? 0.12 : 0.4
    })],
    app: ["water", base, () => ({ color: "#00a6b5", weight: 1, fillOpacity: 0.7 })],
    rivers: ["water", base, () => ({ color: "#2b83ba", weight: 1.2, opacity: 0.8 })]
  };

  const toggle = async (name, on) => {
    if (name === "original") {
      originals ??= await load("corridors.geojson", previous);
      if (!live()) return;
      drawOriginals();
      drawLegend();
      return;
    }
    if (!overlays[name]) {
      if (vectorOptions[name]) {
        const [pane, from, style] = vectorOptions[name];
        overlays[name] = load(`${name}.geojson`, from).then((data) => L.geoJSON(data, {
          pane,
          style,
          renderer: L.canvas({ pane }),
          interactive: false
        }));
      } else if (name === "frequency") {
        overlays[name] = Promise.resolve(L.imageOverlay(`${context.root}${base}frequency.png`, meta.frequency_bounds, { pane: "water", opacity: 0.9 }));
      } else {
        overlays[name] = Promise.resolve(L.imageOverlay(`${context.root}${shared}${name}.png`, meta.bounds, { pane: "rasters", opacity: 0.8 }));
      }
    }
    let layer;
    try {
      layer = await overlays[name];
    } catch (error) {
      delete overlays[name]; // a failed layer is asked for again on the next toggle
      throw error;
    }
    if (!live()) return;
    const current = root.querySelector(`[data-layer="${name}"]`).checked;
    if (on && current) layer.addTo(map);
    else layer.remove();
    drawLegend();
  };

  const start = async () => {
    const [loadedMeta, data, state] = await Promise.all([
      load("meta.json"), load("corridors.geojson"), load("state.geojson", shared)
    ]);
    if (!live()) return;
    meta = loadedMeta;
    corridors = data.features;
    // The ADI line is in the pilot notes (outside the stage), not in this view's template.
    (root.closest("#modelar") ?? document).querySelector(".modelar-adi")?.replaceChildren(
      `ADI 7913 (STF), consulta de ${meta.adi_7913.consulted.split("-").reverse().join("/")}: ${meta.adi_7913.status} `,
      Object.assign(element("a", "Página oficial do processo"), { href: meta.adi_7913.url })
    );
    const outline = L.geoJSON(state, { pane: "areas", style: { color: "#071a2b", weight: 1.5, fill: false }, interactive: false }).addTo(map);
    map.fitBounds(outline.getBounds(), { padding: [8, 8], animate: false });
    // `saved` holds what this pilot last showed, or the shareable link parameters.
    const view = saved?.get("view")?.split(",").map(Number);
    if (view?.length === 3 && view.every(Number.isFinite)) map.setView([view[0], view[1]], view[2], { animate: false });
    meta.points.forEach((point) => {
      const origin = point.kind === "origin";
      L.marker([point.lat, point.lon], {
        icon: L.divIcon({ className: `modelar-point${origin ? "" : " is-destination"}`, html: point.marker, iconSize: [26, 26] })
      }).bindTooltip(meta[origin ? "origins" : "destinations"][point.id]).addTo(map);
    });

    const params = saved ?? new URLSearchParams();
    const shorts = new Set(corridors.flatMap((feature) => feature.properties.reasons.map((reason) => reason.short)));
    const choices = {
      origin_id: Object.entries(meta.origins),
      destination_id: Object.entries(meta.destinations),
      scenario: Object.entries(meta.scenarios).map(([id, spec]) => [id, spec.name]),
      reason: [...shorts].map((short) => [short, short])
    };
    root.querySelectorAll("[data-filter]").forEach((select_) => {
      const name = select_.dataset.filter;
      select_.append(...choices[name].map(([id, text]) => new Option(text, id)));
      const wanted = params.get(name) ?? (name === "scenario" ? meta.reference_scenario : "");
      select_.value = choices[name].some(([id]) => id === wanted) ? wanted : "";
      filters[name] = select_.value;
      select_.addEventListener("change", () => {
        filters[name] = select_.value;
        draw();
      });
    });

    selected = corridors.find((feature) => key(feature.properties) === params.get("corridor")) || null;
    draw();
    const wantedLayers = params.get("layers")?.split(",");
    root.querySelectorAll("[data-layer]").forEach((input) => {
      if (wantedLayers) input.checked = wantedLayers.includes(input.dataset.layer);
      input.addEventListener("change", () => toggle(input.dataset.layer, input.checked).catch(fail));
      if (input.checked) toggle(input.dataset.layer, true).catch(fail);
    });
    drawLegend();
  };

  const fail = (error) => {
    if (error instanceof window.GeoInfraPilots.StaleSelection || !live()) return;
    if (status) status.textContent = `Aviso: os dados do estudo não carregaram (${error.message}). O mapa continua disponível; recarregue a página para tentar de novo.`;
  };
  start().catch(fail);

  const state = () => {
    if (!meta || !alive) return saved;
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([name, value]) => params.set(name, value));
    if (selected) params.set("corridor", key(selected.properties));
    params.set("layers", [...root.querySelectorAll("[data-layer]:checked")].map((input) => input.dataset.layer).join(","));
    try {
      const center = map.getCenter();
      params.set("view", `${center.lat},${center.lng},${map.getZoom()}`);
    } catch { /* the map has no view yet: the link simply carries none */ }
    return params;
  };
  const destroy = () => {
    alive = false;
    stopWatching();
    window.GeoInfraMap.dispose(map);
  };
  return { state, destroy };
};
