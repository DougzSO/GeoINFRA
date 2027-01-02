// Modelar "od" view: free origin and destination (ADR-0040). Two clicks on the map, a flow, Calcular.
// Legs come from the national 1 km data (modelar-od-core.js); every cost comes from geoinfra.costs
// through the engine worker (geoinfra.od_pricing). Screening alternatives, never approved routes.
// Loading the view calculates nothing; nothing is restored on F5.
(() => {
  const core = window.ModelarOdCore;
  const ctx = window.ModelarOdContext; // real points near the ends and the route (ADR-0044)
  const OSM = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
  const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
  const BRAZIL = [[-33.8, -73.9], [5.3, -34.7]];
  const COMBO_COLOR = { pipeline: "#0b3a66", road: "#c2410c", rail: "#3aa6bd", ship: "#1d4ed8", pipeline_ship: "#7c3aed" };
  const SHIP_USD_PER_EUR = 1.1; // ordering of candidates only; the price comes from the engine
  const STORE_ID = "od"; // saved runs of this view; never mixed with the pilots' own

  const el = (tag, attrs = {}, ...children) => {
    const node = document.createElement(tag);
    Object.entries(attrs).forEach(([key, value]) => {
      if (value === false || value === null || value === undefined) return;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key === "style") node.setAttribute("style", value);
      else if (key.startsWith("data-") || key.startsWith("aria-") || key === "role" || key === "title") node.setAttribute(key, value);
      else node[key] = value;
    });
    node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
    return node;
  };
  const svg = (tag, attrs = {}, ...children) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    node.append(...children);
    return node;
  };
  const number = (v, d = 0) => (Number.isFinite(v) ? v.toLocaleString("pt-BR", { maximumFractionDigits: d, minimumFractionDigits: d }) : "—");
  const money = (v, cur) => (Number.isFinite(v) ? `${cur ?? ""} ${new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 2 }).format(v)}`.trim() : "—");
  const download = (name, mime, text) => {
    const url = URL.createObjectURL(new Blob([text], { type: mime }));
    const link = el("a", { href: url, download: name });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const DEFAULT_VALUES = Object.freeze({
    annual_kt: null,
    modes: { pipeline: true, road: true, rail: true, ship: true },
    maxTerminalKm: core.DEFAULTS.maxTerminalKm,
    maxAccessKm: core.DEFAULTS.maxAccessKm,
    marginKm: core.DEFAULTS.marginKm,
    transfer_usd: null, // null = the engine value (TRANSFER-HANDLING)
    currency: "USD",
    variant: "central",
    include_liquefaction: true,
  });

  /* Browser io of the OD data: relative paths under data/od/, ".gz" gunzipped by the browser. */
  function browserIo(base) {
    const fetchRetry = (url) => window.GeoInfraFetch.fetchRetry((u) => fetch(u), url);
    const get = async (path) => {
      const response = await fetchRetry(new URL(path, base));
      if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
      return response;
    };
    return {
      json: async (path) => (await get(path)).json(),
      bytes: async (path) => {
        const response = await get(path);
        if (!path.endsWith(".gz")) return new Uint8Array(await response.arrayBuffer());
        const stream = response.body.pipeThrough(new DecompressionStream("gzip"));
        return new Uint8Array(await new Response(stream).arrayBuffer());
      },
    };
  }

  (window.GeoInfraViews ??= {}).od = (root, context, saved) => {
    const { isCurrent } = context;
    let alive = true;
    const live = () => alive && isCurrent();
    const abort = new AbortController();
    const store = window.indexedDB ? window.ModelarStore.createStore(window.indexedDB) : null;
    const rootEl = document.getElementById("modelar");
    const dataBase = new URL("../od/", new URL(rootEl.dataset.root, location.href));
    const engineBase = new URL("../../modelar/engine/", new URL(rootEl.dataset.root, location.href));
    const od = core.createOdEngine(browserIo(dataBase));

    let values = { ...DEFAULT_VALUES, modes: { ...DEFAULT_VALUES.modes }, ...(saved && saved.values) };
    let origin = (saved && saved.origin) || null; // [lon, lat]
    let dest = (saved && saved.dest) || null;
    let run = null; // { request, fingerprint, result, timings }
    let busy = false;
    let costParams = null;
    let defaultTransfer = null;
    const shown = new Set();
    const compareSel = new Set();
    const inputs = {};

    /* ---------- layout ---------- */
    const state = el("span", { role: "status", "aria-live": "polite", "data-od": "state", text: "Marque a origem e o destino no mapa." });
    const calc = el("button", { type: "button", class: "dyn-calc", "data-od": "calc", disabled: true, text: "Calcular" });
    const clear = el("button", { type: "button", "data-od": "clear", text: "Limpar pontos" });
    const mapBox = el("div", { class: "modelar-map dyn-map", "data-od": "map", role: "region", "aria-label": "Mapa: clique para marcar a origem e o destino" });
    const ctxBox = el("div", { class: "dyn-context", "data-od": "context", hidden: true });
    const results = el("div", { class: "dyn-results", "data-od": "results" });
    const savedBox = el("div", { "data-od": "saved" });
    const exportBox = el("div", { class: "dyn-export", hidden: true },
      el("button", { type: "button", "data-od": "csv", text: "Exportar CSV" }),
      el("button", { type: "button", "data-od": "json", text: "Exportar JSON" }));
    const saveName = el("input", { type: "text", "data-od": "save-name", placeholder: "Nome da execução", "aria-label": "Nome da execução" });
    const saveBtn = el("button", { type: "button", "data-od": "save", text: "Salvar execução" });
    const panel = el("aside", { class: "dyn-panel", "aria-label": "Parâmetros" });
    root.append(el("div", { class: "dyn-layout", "data-od": "layout" }, panel,
      el("div", { class: "dyn-main" },
        el("p", { class: "dyn-notice", role: "note", text: "Triagem em grade nacional de 1 km. O duto desvia de terras indígenas, quilombos e unidades de conservação, salvo onde já há duto, ferrovia ou rodovia. Superfície de custo com o preset W1: HIPÓTESE, definido para o SP e não calibrado para o Brasil. Caminhão no grafo rodoviário IBGE BC250; ferrovia na malha IBGE BC250 (a malha ANTT não é roteável); navio por distância na rede marítima de 5 km (sem calado nem rota). Terminal ou porto a menos da distância máxima é um filtro em linha reta, não prova de ligação nem de manuseio de CO₂. Não é rota validada, orçamento nem parecer de viabilidade." }),
        el("div", { class: "dyn-bar" }, calc, clear, state),
        mapBox, ctxBox, results, exportBox,
        el("h3", { text: "Execuções salvas" }), el("div", { class: "dyn-savebar" }, saveName, saveBtn), savedBox)));

    const map = L.map(mapBox, { preferCanvas: true });
    L.tileLayer(OSM, { maxZoom: 16, opacity: 0.55, attribution: ATTRIBUTION }).addTo(map);
    L.control.scale({ imperial: false, maxWidth: 160 }).addTo(map);
    map.fitBounds(BRAZIL);
    const stopWatching = window.GeoInfraMap.observe(map, mapBox, () => alive);
    map.createPane("alternatives").style.zIndex = 420;
    const altLayer = L.layerGroup().addTo(map);
    const pointLayer = L.layerGroup().addTo(map);
    map.createPane("context").style.zIndex = 430;
    const ctxLayer = L.layerGroup().addTo(map);
    let contextData = null; // context.json, loaded at start; a failure only hides the points
    let ctxStale = false; // the points belong to the last calculation: hidden once an end moves
    const ctxOptions = { nearKm: ctx.DEFAULTS.nearKm, corridorKm: ctx.DEFAULTS.corridorKm, groups: new Set() };

    /* ---------- controls ---------- */
    const slug = (text) => String(text).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-");
    const badge = (origin_) => el("span", { class: `dyn-origin is-${slug(origin_)}`, text: origin_, title: `Origem do valor: ${origin_}` });
    // label (with the origin seal) and input on the panel grid; the hint below, full width
    const field = (id, label, input, hint, origin_) => el("div", { "data-od-field": id },
      el("div", { class: "dyn-field" }, el("label", { for: input.id, title: label }, label, origin_ ? [" ", badge(origin_)] : null), input),
      hint ? el("p", { class: "dyn-hint", text: hint }) : null);
    const num = (id, value, attrs = {}) => {
      const input = el("input", { type: "number", id: `od-${id}`, step: "any", min: 0, "data-od-input": id, ...attrs });
      input.value = value ?? "";
      inputs[id] = input;
      return input;
    };
    const coordInput = (id, label) => { const i = el("input", { type: "number", id: `od-${id}`, step: "any", "data-od-input": id, "aria-label": label }); inputs[id] = i; return i; };

    const buildPanel = () => {
      const modeBoxes = ["pipeline", "road", "rail", "ship"].map((m) => {
        const input = el("input", { type: "checkbox", "data-od-mode": m, checked: values.modes[m] });
        input.addEventListener("change", () => { values.modes[m] = input.checked; touch(); });
        inputs[`mode-${m}`] = input;
        return el("label", { class: "dyn-mode" }, input, ` ${core.MODE_LABEL[m]}`);
      });
      const cur = el("select", { id: "od-currency", "data-od-input": "currency" }, ["USD", "BRL"].map((c) => el("option", { value: c, text: c })));
      cur.value = values.currency;
      const variant = el("select", { id: "od-variant", "data-od-input": "variant" }, ["low", "central", "high"].map((c) => el("option", { value: c, text: c })));
      variant.value = values.variant;
      const liq = el("input", { type: "checkbox", id: "od-liq", "data-od-input": "include_liquefaction", checked: values.include_liquefaction });
      Object.assign(inputs, { currency: cur, variant, include_liquefaction: liq });
      const berth = (name, label) => el("fieldset", { class: "dyn-group" }, el("legend", { text: label }),
        field(`${name}-lon`, "Longitude", coordInput(`${name}-lon`, `${label}: longitude`)),
        field(`${name}-lat`, "Latitude", coordInput(`${name}-lat`, `${label}: latitude`)));
      panel.append(
        el("h3", { text: "Pontos" }),
        el("p", { class: "dyn-hint", text: "Clique no mapa: o primeiro clique marca a origem, o segundo o destino (arraste para ajustar). Também é possível digitar graus decimais (EPSG:4674)." }),
        berth("origin", "Origem"), berth("dest", "Destino"),
        el("h3", { text: "Fluxo e modais" }),
        field("annual_kt", "Vazão (kt CO₂/ano)", num("annual_kt", values.annual_kt, { min: 0.001 }), "Obrigatória: sem valor padrão.", "USUÁRIO"),
        el("fieldset", { class: "dyn-group" }, el("legend", { text: "Modais permitidos" }), modeBoxes),
        el("h3", { text: "Triagem de terminais e janela" }),
        field("maxTerminalKm", "Dist. máx. a terminal/porto (km)", num("maxTerminalKm", values.maxTerminalKm), "Distância em linha reta até o terminal ou porto: filtro, não conexão.", "HIPÓTESE"),
        field("maxAccessKm", "Acesso máx. à rodovia/ferrovia (km)", num("maxAccessKm", values.maxAccessKm), "Trecho em linha reta fora da rede, declarado e cobrado como o modal do acesso.", "HIPÓTESE"),
        field("marginKm", "Margem da janela do duto (km)", num("marginKm", values.marginKm), "Janela = caixa de origem e destino mais esta margem; só os blocos da janela são carregados.", "HIPÓTESE"),
        el("h3", { text: "Custos (motor geoinfra.costs)" }),
        field("transfer_usd", "Transbordo (USD/t por troca)", num("transfer_usd", values.transfer_usd), "Vazio: valor do motor (Stolaroff et al., 2021; só carregamento).", "LITERATURA"),
        field("currency", "Moeda", cur), field("variant", "Variante do custo do duto", variant),
        field("include_liquefaction", "Incluir liquefação", liq, "Uma vez por cadeia com caminhão, ferrovia ou navio. ZEP (2011), 5,3 EUR/t de 2009: transferência de contexto (cadeia de navio, Europa, 2,5 Mt/ano).", "LITERATURA"));
      Object.entries(inputs).forEach(([id, input]) => {
        if (id.startsWith("mode-")) return;
        input.addEventListener("input", () => { readInputs(); touch(); });
        input.addEventListener("change", () => { readInputs(); touch(); });
      });
      syncCoordInputs();
    };

    const readInputs = () => {
      const n = (id) => (inputs[id].value === "" ? null : Number(inputs[id].value));
      values.annual_kt = n("annual_kt");
      for (const k of ["maxTerminalKm", "maxAccessKm", "marginKm", "transfer_usd"]) values[k] = n(k);
      values.currency = inputs.currency.value;
      values.variant = inputs.variant.value;
      values.include_liquefaction = inputs.include_liquefaction.checked;
      const pair = (name) => { const lon = n(`${name}-lon`), lat = n(`${name}-lat`); return lon !== null && lat !== null ? [lon, lat] : null; };
      const o = pair("origin"), d = pair("dest");
      if (JSON.stringify(o) !== JSON.stringify(origin) || JSON.stringify(d) !== JSON.stringify(dest)) { origin = o; dest = d; ctxStale = true; drawContext(); drawPoints(false); }
    };
    function syncCoordInputs() {
      const set = (id, v) => { if (inputs[id]) inputs[id].value = v === null ? "" : String(v); };
      set("origin-lon", origin && +origin[0].toFixed(5)); set("origin-lat", origin && +origin[1].toFixed(5));
      set("dest-lon", dest && +dest[0].toFixed(5)); set("dest-lat", dest && +dest[1].toFixed(5));
    }

    const requestNow = () => ({
      origin, dest, annual_kt: values.annual_kt, modes: { ...values.modes },
      maxTerminalKm: values.maxTerminalKm, maxAccessKm: values.maxAccessKm, marginKm: values.marginKm,
      transfer_usd: values.transfer_usd, currency: values.currency, variant: values.variant, include_liquefaction: values.include_liquefaction,
    });
    const problem = () => {
      if (!costParams) return "Carregando parâmetros de custo e dados de rede…";
      if (!origin || !dest) return "Marque a origem e o destino no mapa.";
      if (!(values.annual_kt > 0)) return "Informe a vazão (kt CO₂/ano), maior que zero.";
      if (!Object.values(values.modes).some(Boolean)) return "Permita ao menos um modal.";
      for (const k of ["maxTerminalKm", "maxAccessKm", "marginKm"]) if (!(values[k] >= 0)) return "As distâncias e a margem devem ser números não negativos.";
      if (values.transfer_usd !== null && !(values.transfer_usd >= 0)) return "O custo de transbordo deve ser não negativo.";
      return null;
    };
    function touch() {
      const why = problem();
      calc.disabled = busy || Boolean(why);
      if (busy) return;
      if (why) state.textContent = why;
      else if (run && core.fingerprint(requestNow()) !== run.fingerprint) state.textContent = "Parâmetros alterados desde o último cálculo: clique em Calcular.";
      else if (!run) state.textContent = "Pronto: clique em Calcular.";
    }

    /* ---------- points on the map ---------- */
    const dot = (label, color) => L.divIcon({ className: "", html: `<span style="display:inline-block;padding:2px 6px;border-radius:10px;background:${color};color:#fff;font:600 11px Manrope,sans-serif">${label}</span>`, iconSize: null });
    function drawPoints(sync = true) {
      pointLayer.clearLayers();
      [[origin, "O", "#0b3a66"], [dest, "D", "#b91c1c"]].forEach(([p, label, color]) => {
        if (!p) return;
        const marker = L.marker([p[1], p[0]], { icon: dot(label === "O" ? "Origem" : "Destino", color), draggable: true, keyboard: false, title: label === "O" ? "Origem" : "Destino" }).addTo(pointLayer);
        marker.on("dragend", () => { const { lat, lng } = marker.getLatLng(); (label === "O" ? (origin = [lng, lat]) : (dest = [lng, lat])); ctxStale = true; drawContext(); syncCoordInputs(); touch(); });
      });
      if (sync) syncCoordInputs();
      touch();
    }
    map.on("click", (event) => {
      if (busy) return;
      const p = [event.latlng.lng, event.latlng.lat];
      if (!origin) origin = p;
      else if (!dest) dest = p;
      else { origin = p; dest = null; }
      ctxStale = true;
      drawContext(); // a popup would swallow the click that places the next end
      drawPoints();
    });
    clear.addEventListener("click", () => { origin = null; dest = null; ctxStale = true; drawContext(); drawPoints(); });

    /* ---------- calculation ---------- */
    const proxyRates = () => {
      const v = (id) => costParams.parameters[id].value;
      return {
        road: v("TRUCK-RATE"), rail: v("RAIL-RATE"),
        ship: ((v("SHIP-ZEP-1500") - v("SHIP-ZEP-500")) / 1000) * SHIP_USD_PER_EUR,
        pipeline: v("TRUCK-RATE") * 0.25, transfer: v("TRANSFER-HANDLING"),
      };
    };
    const engineOptions = (req) => {
      const options = { variant: req.variant, target_currency: req.currency, include_liquefaction: req.include_liquefaction };
      if (req.transfer_usd !== null && req.transfer_usd !== defaultTransfer) options.cost_overrides = { "TRANSFER-HANDLING": req.transfer_usd };
      return options;
    };
    const priceWorker = (request) => window.ModelarEngine.price(request, undefined, abort.signal);

    /* Same legs, other assumptions: the pipeline variants give the cost range, and a scan of flows
     * gives the volume from which the pipeline is not dearer than the best other route. */
    async function sensitivity(alternatives, annualT, options) {
      const summary = window.ModelarSummary;
      const ranges = {};
      if (!alternatives.length) return { ranges, breakEven: null };
      const variants = ["low", "central", "high"];
      const price = async (alts, t, variant) => (await priceWorker(core.pricingRequest(alts, t, { ...options, variant }))).result.alternatives.map((a) => a.lcot);
      const byVariant = [];
      for (const v of variants) byVariant.push(await price(alternatives, annualT, v));
      alternatives.forEach((a, i) => { ranges[a.id] = summary.spread(byVariant.map((values) => values[i])); });
      const pipe = alternatives.find((a) => a.combo === "pipeline");
      const others = alternatives.filter((a) => a.combo === "road" || a.combo === "rail" || a.combo === "ship");
      if (!pipe || !others.length) return { ranges, breakEven: null };
      const best = others.reduce((x, y) => (y.price.lcot < x.price.lcot ? y : x));
      const breakEven = { rival: summary.odRows([best])[0].name };
      for (const v of variants) {
        breakEven[v] = await summary.breakEvenFlow(async (kt) => {
          const [p, ...rest] = await price([pipe, ...others], kt * 1000, v);
          return { pipe: p, other: Math.min(...rest) };
        });
        if (!live()) break;
      }
      return { ranges, breakEven };
    }

    async function calculate() {
      const why = problem();
      if (why || busy) return;
      busy = true;
      calc.disabled = true;
      const req = requestNow();
      state.className = "";
      state.textContent = "Calculando rotas…";
      const t0 = performance.now();
      try {
        const plan = await od.plan({
          origin: req.origin, dest: req.dest, modes: req.modes, rates: proxyRates(),
          maxTerminalKm: req.maxTerminalKm, maxAccessKm: req.maxAccessKm, marginKm: req.marginKm,
        });
        if (!live()) return;
        const routeMs = performance.now() - t0;
        state.textContent = `Rotas em ${number(routeMs, 0)} ms; calculando custos…`;
        const annualT = req.annual_kt * 1000;
        const options = engineOptions(req);
        let alternatives = [];
        let basis = null;
        let curve = null;
        const tp = performance.now();
        if (plan.alternatives.length) {
          const priced = await priceWorker(core.pricingRequest(plan.alternatives, annualT, options));
          if (!live()) return;
          basis = priced.result.basis;
          alternatives = core.bestPerCombo(plan.alternatives, priced.result);
          // transport cost curve: the same legs priced at other flows (pipeline cost depends on the flow)
          const flows = core.FLOW_FACTORS.map((f) => f * req.annual_kt);
          const series = Object.fromEntries(alternatives.map((a) => [a.id, []]));
          for (const kt of flows) {
            const r = await priceWorker(core.pricingRequest(alternatives, kt * 1000, options));
            if (!live()) return;
            alternatives.forEach((a, i) => series[a.id].push(r.result.alternatives[i].lcot));
          }
          curve = { flows_kt: flows, series };
        }
        const { ranges, breakEven } = await sensitivity(alternatives, annualT, options);
        if (!live()) return;
        const totalMs = performance.now() - t0;
        const timings = { route_ms: routeMs, pricing_ms: performance.now() - tp, total_ms: totalMs, route_detail: plan.timings, window: plan.pipeline, straight_km: plan.straight_km };
        const result = { alternatives, reasons: plan.reasons, basis, curve, ranges, breakEven };
        run = { request: req, fingerprint: core.fingerprint(req), result, timings };
        console.info(`[od] cálculo de rota ${number(routeMs, 0)} ms; custos ${number(timings.pricing_ms, 0)} ms; total ${number(totalMs, 0)} ms`, timings.route_detail);
        shown.clear();
        alternatives.forEach((a) => shown.add(a.id));
        ctxStale = false;
        render();
        state.textContent = alternatives.length
          ? `${alternatives.length} alternativa(s) em ${number(totalMs, 0)} ms (rotas ${number(routeMs, 0)} ms, custos ${number(timings.pricing_ms, 0)} ms).`
          : `Nenhuma alternativa possível (${number(totalMs, 0)} ms): veja os motivos abaixo.`;
      } catch (error) {
        if (error && error.name === "AbortError") return;
        state.textContent = `Não foi possível calcular: ${error.message}`;
        state.className = "dyn-error";
      } finally {
        busy = false;
        if (live()) touch();
      }
    }
    calc.addEventListener("click", calculate);

    /* ---------- output ---------- */
    const kmCell = (a, m) => number(a.price.km_by_mode[m] || 0, 0);
    /* ---------- real points near the ends and the route (ADR-0044) ---------- */
    function contextPopup(p, group) {
      return el("div", { class: "dyn-context-popup" },
        el("strong", { text: p.name }),
        el("div", { text: [p.detail, p.place].filter(Boolean).join(" · ") }),
        el("div", { class: "dyn-hint", text: p.why.map(ctx.whyText).join("; ") }),
        el("div", { class: "dyn-hint", text: `Fonte: ${p.source}.` }),
        group.kind === "emitter" ? el("div", { class: "dyn-warn", text: ctx.EMITTER_NOTE }) : null,
        el("div", { class: "dyn-hint", text: ctx.PROXIMITY_NOTE }));
    }
    function drawContext() {
      ctxLayer.clearLayers();
      if (!contextData || !run || ctxStale) { ctxBox.hidden = true; return; }
      const groups = Object.fromEntries(contextData.groups.map((g) => [g.id, g]));
      const lines = [];
      run.result.alternatives.filter((a) => shown.has(a.id)).forEach((a) => a.legs.forEach((leg) => { if (leg.coords && leg.coords.length > 1) lines.push(leg.coords); }));
      const picked = ctx.select(contextData, { origin: run.request.origin, dest: run.request.dest, lines, nearKm: ctxOptions.nearKm, corridorKm: ctxOptions.corridorKm, groups: ctxOptions.groups });
      picked.points.forEach((p) => {
        const g = groups[p.group];
        L.circleMarker([p.lat, p.lon], { pane: "context", radius: 5, color: "#ffffff", weight: 1, fillColor: g.color, fillOpacity: 0.95 })
          .bindPopup(() => contextPopup(p, g), { maxWidth: 300 }).bindTooltip(`${p.name} · ${g.label}`).addTo(ctxLayer);
      });
      const counts = {};
      picked.points.forEach((p) => { counts[p.group] = (counts[p.group] || 0) + 1; });
      ctxBox.hidden = false;
      ctxBox.replaceChildren(
        el("h3", { text: "Pontos reais próximos" }),
        el("p", { class: "dyn-hint", text: `${picked.total} ponto(s) até ${number(ctxOptions.nearKm, 0)} km em linha reta da origem e do destino ou até ${number(ctxOptions.corridorKm, 0)} km do traçado mostrado${picked.truncated ? `; mostrando os ${picked.points.length} mais próximos` : ""}. ${ctx.PROXIMITY_NOTE}` }),
        contextControls(counts),
        el("p", { class: "dyn-warn", text: `${ctx.EMITTER_NOTE} Fontes: ${contextData.citations.ipr} ${contextData.citations.terminals}` }));
    }
    function contextControls(counts) {
      const radius = (id, label, key, max) => {
        const input = el("input", { type: "number", id: `od-ctx-${id}`, min: 0, max, step: 1, "data-od-ctx": id });
        input.value = ctxOptions[key];
        input.addEventListener("change", () => {
          const v = Number(input.value);
          ctxOptions[key] = Number.isFinite(v) && v >= 0 ? Math.min(v, max) : ctx.DEFAULTS[key];
          drawContext();
        });
        return el("label", { for: input.id }, `${label} `, input, " km ", badge("HIPÓTESE"));
      };
      const toggles = contextData.groups.map((g) => {
        const box = el("input", { type: "checkbox", checked: ctxOptions.groups.has(g.id), "aria-label": g.label, "data-ctx-group": g.id });
        box.addEventListener("change", () => { box.checked ? ctxOptions.groups.add(g.id) : ctxOptions.groups.delete(g.id); drawContext(); });
        return el("label", { class: "modelar-key" }, box, el("i", { style: `background:${g.color}` }), ` ${g.label} (${counts[g.id] || 0})`);
      });
      return el("div", { class: "dyn-keys" }, radius("near", "Raio em torno da origem e do destino", "nearKm", 200), radius("corridor", "Faixa ao longo do traçado", "corridorKm", 50), ...toggles);
    }

    function drawMap() {
      altLayer.clearLayers();
      drawContext();
      if (!run) return;
      const bounds = [];
      run.result.alternatives.filter((a) => shown.has(a.id)).forEach((a) => {
        a.legs.forEach((leg) => {
          if (!leg.coords || leg.coords.length < 2) return;
          const line = L.polyline(leg.coords, {
            pane: "alternatives", color: COMBO_COLOR[a.combo], weight: leg.mode === "pipeline" ? 4 : 3, opacity: 0.85,
            dashArray: leg.mode === "ship" ? "2 8" : leg.mode === "rail" ? "10 6" : null,
          }).addTo(altLayer);
          line.bindTooltip(`${a.id} · ${core.MODE_LABEL[leg.mode]} · ${number(leg.km, 0)} km · ${leg.role}`, { sticky: true });
          bounds.push(...leg.coords);
        });
      });
      if (origin) bounds.push([origin[1], origin[0]]);
      if (dest) bounds.push([dest[1], dest[0]]);
      if (bounds.length > 1) map.fitBounds(bounds, { padding: [20, 20], animate: false });
    }

    function table(alts, cur) {
      const head = ["", "Mostrar", "Alternativa", "Combinação", "Duto (km)", "Caminhão (km)", "Ferrovia (km)", "Navio (km)", "CAPEX", "OPEX anual", "LCOT (moeda/t)", "Custo anual", "Selos", "Domínio"];
      const rows = alts.map((a) => {
        const p = a.price;
        const check = el("input", { type: "checkbox", checked: shown.has(a.id), "aria-label": `Mostrar ${a.id} no mapa`, "data-alt": a.id });
        check.addEventListener("change", () => { check.checked ? shown.add(a.id) : shown.delete(a.id); drawMap(); });
        return el("tr", { "data-alt": a.id, "data-combo": a.combo },
          el("td", {}, el("i", { style: `display:inline-block;width:10px;height:10px;background:${COMBO_COLOR[a.combo]}` })),
          el("td", {}, check), el("td", { text: a.id }), el("td", { text: a.name }),
          ...["pipeline", "road", "rail", "ship"].map((m) => el("td", { text: kmCell(a, m), "data-mode": m })),
          el("td", { text: p.capex === null ? "n/d (tarifa)" : money(p.capex, cur), title: p.capex_scope }),
          el("td", { text: money(p.opex, cur) }),
          el("td", { class: "dyn-main-col", text: number(p.lcot, 2), "data-raw": String(p.lcot), title: "Custo anualizado ÷ CO₂ entregue; parcial: os itens não incluídos ficam fora" }),
          el("td", { text: money(p.annual_total, cur) }),
          el("td", { text: p.seal.join(" + ") }),
          el("td", { text: p.out_of_domain ? "fora do domínio da fonte" : "dentro" }));
      });
      return el("div", { class: "modelar-table-wrap" }, el("table", { class: "modelar-table", "data-od": "table" },
        el("thead", {}, el("tr", {}, head.map((h) => el("th", { text: h })))), el("tbody", {}, rows)));
    }

    function detail(a, cur) {
      const p = a.price;
      const legs = el("table", { class: "modelar-table" }, el("thead", {}, el("tr", {}, ["Modal", "km", "Trecho", "Custo anual", "Alertas"].map((h) => el("th", { text: h })))),
        el("tbody", {}, p.legs.map((l) => el("tr", {}, el("td", { text: core.MODE_LABEL[l.mode] }), el("td", { text: number(l.km, 1) }), el("td", { text: l.role }),
          el("td", { text: money(l.annual_total, cur) }), el("td", { text: l.flags.join("; ") || "—" })))));
      const chain = Object.entries(p.chain_items).map(([k, v]) => `${k === "liquefaction" ? "Liquefação" : "Transbordo"}: ${money(v.annual_total, cur)}/ano (${v.note})`);
      return el("details", { class: "dyn-detail", "data-alt": a.id }, el("summary", { text: `${a.id} · ${a.name}: detalhe por trecho, itens e escopo` }),
        legs,
        chain.length ? el("ul", {}, chain.map((c) => el("li", { text: c }))) : null,
        el("p", { class: "dyn-hint", text: `CAPEX: ${p.capex_scope}. OPEX inclui O&M do duto e as tarifas dos demais modais.` }),
        el("p", { class: "dyn-warn", text: `Itens não incluídos: ${p.not_included.join("; ")}` }),
        el("p", { class: "dyn-hint", text: `Escopo por modal: ${Object.entries(p.scope).map(([m, s]) => `${core.MODE_LABEL[m]} inclui ${s.included.join(", ")}`).join("; ")}.` }),
        a.terminals ? el("p", { class: "dyn-hint", text: `Terminais: origem “${a.terminals.origin}”, destino “${a.terminals.dest}”.` }) : null,
        el("p", { class: "dyn-hint", text: `${a.notes.join(" ")} ${a.candidates_priced > 1 ? `Escolhida entre ${a.candidates_priced} candidatas precificadas pelo motor (menor LCOT).` : ""}`.trim() }));
    }

    const AXIS = { W: 480, H: 420, L: 62, B: 40, T: 12, R: 14 };
    function plot(maxX, maxY, xTitle, yTitle, label) {
      const { W, H, L: l, B, T, R } = AXIS;
      const node = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "dyn-scatter", role: "img", "aria-label": label });
      const sx = (v) => l + ((W - l - R) * v) / maxX;
      const sy = (v) => H - B - ((H - B - T) * v) / maxY;
      const add = (tag, attrs, text) => { const c = svg(tag, attrs); if (text !== undefined) c.textContent = text; node.append(c); return c; };
      for (let i = 0; i <= 4; i += 1) {
        add("line", { x1: sx((maxX * i) / 4), x2: sx((maxX * i) / 4), y1: T, y2: H - B, stroke: "#dde3ea" });
        add("line", { x1: l, x2: W - R, y1: sy((maxY * i) / 4), y2: sy((maxY * i) / 4), stroke: "#dde3ea" });
        add("text", { x: sx((maxX * i) / 4), y: H - B + 14, "text-anchor": "middle", "font-size": 10 }, number((maxX * i) / 4, maxX < 10 ? 1 : 0));
        add("text", { x: l - 6, y: sy((maxY * i) / 4) + 3, "text-anchor": "end", "font-size": 10 }, number((maxY * i) / 4, maxY < 10 ? 1 : 0));
      }
      add("text", { x: (l + W - R) / 2, y: H - 6, "text-anchor": "middle", "font-size": 11 }, xTitle);
      add("text", { x: 12, y: (T + H - B) / 2, "text-anchor": "middle", "font-size": 11, transform: `rotate(-90 12 ${(T + H - B) / 2})` }, yTitle);
      return { node, add, sx, sy };
    }

    // chart 1: LCOT x total distance, one point per alternative, marker by main modal
    function chartDistance(alts, cur) {
      const maxX = Math.max(...alts.map((a) => a.price.km_total)) * 1.05 || 1;
      const maxY = Math.max(...alts.map((a) => a.price.lcot)) * 1.05 || 1;
      const c = plot(maxX, maxY, "distância total (km)", `LCOT (${cur}/t)`, "LCOT contra a distância total, por alternativa");
      alts.filter((a) => shown.has(a.id)).forEach((a) => {
        const x = c.sx(a.price.km_total), y = c.sy(a.price.lcot);
        const m = c.add("circle", { cx: x, cy: y, r: 5, fill: COMBO_COLOR[a.combo], "fill-opacity": 0.7, class: "dyn-point", "data-alt": a.id, "data-value": a.price.lcot });
        m.append(Object.assign(svg("title"), { textContent: `${a.id} · ${a.name} · ${number(a.price.km_total, 0)} km · ${cur} ${number(a.price.lcot, 2)}/t` }));
        c.add("text", { x: x + 7, y: y + 3, "font-size": 10 }, a.id);
      });
      return c.node;
    }
    // chart 2: LCOT x flow (kt/yr), the same legs priced by the engine at five flows
    function chartCurve(alts, curve, cur) {
      const maxX = Math.max(...curve.flows_kt) * 1.05;
      const maxY = Math.max(...alts.flatMap((a) => curve.series[a.id])) * 1.05 || 1;
      const c = plot(maxX, maxY, "vazão (kt CO₂/ano)", `LCOT (${cur}/t)`, "LCOT contra a vazão, por alternativa");
      alts.filter((a) => shown.has(a.id)).forEach((a) => {
        const pts = curve.flows_kt.map((f, i) => [c.sx(f), c.sy(curve.series[a.id][i])]);
        c.add("polyline", { points: pts.map((p) => p.join(",")).join(" "), fill: "none", stroke: COMBO_COLOR[a.combo], "stroke-width": 2, "data-alt": a.id });
        pts.forEach(([x, y], i) => c.add("circle", { cx: x, cy: y, r: 3, fill: COMBO_COLOR[a.combo], "data-alt": a.id, "data-value": curve.series[a.id][i] }));
      });
      return c.node;
    }

    function render() {
      results.replaceChildren();
      exportBox.hidden = !run;
      drawMap();
      if (!run) return;
      const { alternatives: alts, reasons, basis, curve } = run.result;
      const cur = basis ? basis.currency : run.request.currency;
      const t = run.timings;
      const summary = window.ModelarSummary.renderCompare({ alternatives: alts, ranges: run.result.ranges, breakEven: run.result.breakEven, flow: run.request.annual_kt });
      if (summary) results.append(summary);
      results.append(el("p", { class: "dyn-hint", "data-od": "timing", text: `Tempo do cálculo de rota: ${number(t.route_ms, 0)} ms (distância em linha reta ${number(t.straight_km, 0)} km${t.window ? `; janela do duto ${number(t.window.cells / 1e6, 2)} milhões de células, ${t.window.blocks_loaded} bloco(s)` : ""}); custos pelo motor: ${number(t.pricing_ms, 0)} ms.` }));
      if (alts.length) {
        const keys = el("div", { class: "dyn-keys" }, [...new Set(alts.map((a) => a.combo))].map((c) => el("span", { class: "modelar-key" }, el("i", { style: `background:${COMBO_COLOR[c]}` }), core.COMBOS[c])));
        results.append(el("h3", { text: `Detalhes técnicos (${cur} de ${basis.year}; LCOT por t de CO₂ entregue)` }), keys, table(alts, cur),
          el("p", { class: "dyn-warn", "data-od": "scope-note", text: "Escopo não equivalente: o custo de cada modal inclui itens diferentes (liquefação, transbordo, compressão, terminais). Veja “itens não incluídos” no detalhe. LCOT parcial; não inclui captura." }),
          ...alts.map((a) => detail(a, cur)),
          el("div", { class: "dyn-pair" },
            el("section", {}, el("h3", { text: "Curva LCOT × distância" }), el("div", { "data-od": "chart-distance" }, chartDistance(alts, cur))),
            el("section", {}, el("h3", { text: "Curva de custo de transporte × vazão" }), el("div", { "data-od": "chart-curve" }, curve ? chartCurve(alts, curve, cur) : null))));
      }
      if (reasons.length) {
        results.append(el("h3", { text: alts.length ? "Combinações sem alternativa" : "Nenhum modal possível" }),
          el("ul", { "data-od": "reasons" }, reasons.map((r) => el("li", { "data-combo": r.combo, text: `${core.COMBOS[r.combo] || (r.combo === "all" ? "Geral" : r.combo)}: ${r.reason}` }))));
      }
    }

    /* ---------- saved runs ---------- */
    const recordNow = (name) => ({
      id: window.ModelarStore.newId(), name, created: new Date().toISOString(), pilot_id: STORE_ID,
      request: run.request, values: JSON.parse(JSON.stringify(values)), result: run.result, timings: run.timings,
    });
    const loadRecord = (record) => {
      values = { ...DEFAULT_VALUES, modes: { ...DEFAULT_VALUES.modes }, ...JSON.parse(JSON.stringify(record.values)) };
      origin = record.request.origin; dest = record.request.dest;
      Object.entries({ annual_kt: values.annual_kt, maxTerminalKm: values.maxTerminalKm, maxAccessKm: values.maxAccessKm, marginKm: values.marginKm, transfer_usd: values.transfer_usd, currency: values.currency, variant: values.variant }).forEach(([k, v]) => { inputs[k].value = v ?? ""; });
      inputs.include_liquefaction.checked = values.include_liquefaction;
      Object.keys(values.modes).forEach((m) => { inputs[`mode-${m}`].checked = values.modes[m]; });
      run = { request: record.request, fingerprint: core.fingerprint(record.request), result: record.result, timings: record.timings };
      shown.clear();
      run.result.alternatives.forEach((a) => shown.add(a.id));
      ctxStale = false;
      drawPoints();
      render();
      state.textContent = `Execução salva “${record.name}” carregada.`;
    };
    const renderSaved = async () => {
      if (!store) { savedBox.textContent = "Este navegador não oferece IndexedDB: salvar e comparar indisponíveis."; return; }
      let records = [];
      try { records = await store.list(STORE_ID); } catch (error) { savedBox.textContent = `IndexedDB indisponível (${error.message}).`; return; }
      if (!live()) return;
      const act = (label, fn) => { const b = el("button", { type: "button", text: label }); b.addEventListener("click", fn); return b; };
      const list = el("ul", { class: "dyn-saved" }, records.map((r) => {
        const check = el("input", { type: "checkbox", checked: compareSel.has(r.id), "aria-label": `Comparar ${r.name}` });
        check.addEventListener("change", () => { check.checked ? compareSel.add(r.id) : compareSel.delete(r.id); });
        return el("li", {}, check, el("span", { text: ` ${r.name} · ${r.created.slice(0, 16).replace("T", " ")} ` }),
          act("Carregar", () => loadRecord(r)),
          act("Duplicar", async () => { await store.put({ ...r, id: window.ModelarStore.newId(), name: `${r.name} (cópia)`, created: new Date().toISOString() }); renderSaved(); }),
          act("Excluir", async () => { await store.remove(r.id); compareSel.delete(r.id); renderSaved(); }));
      }));
      const out = el("div", { class: "dyn-compare" });
      const compare = act("Comparar selecionadas", () => {
        const chosen = records.filter((r) => compareSel.has(r.id));
        if (chosen.length !== 2) { out.textContent = "Marque exatamente duas execuções."; return; }
        const diff = core.compareRuns(chosen[0], chosen[1]);
        out.replaceChildren(
          el("p", { class: diff.comparable_basis ? "dyn-hint" : "dyn-warn", text: diff.comparable_basis ? `A = ${chosen[0].name}; B = ${chosen[1].name}. LCOT por t.` : "Moeda ou ano-base diferentes: diferença não calculada." }),
          el("table", { class: "modelar-table" }, el("thead", {}, el("tr", {}, ["Combinação", "A", "B", "B − A", "%"].map((h) => el("th", { text: h })))),
            el("tbody", {}, diff.rows.map((r) => el("tr", {}, [r.name, number(r.a, 2), number(r.b, 2), number(r.delta, 2), r.delta_pct === null ? "—" : number(r.delta_pct, 1)].map((v) => el("td", { text: v })))))));
      });
      savedBox.replaceChildren(records.length ? list : el("p", { class: "dyn-hint", text: "Nenhuma execução salva neste navegador." }), compare, out);
    };
    saveBtn.addEventListener("click", async () => {
      if (!run || !store) return;
      const name = saveName.value.trim() || `OD ${new Date().toLocaleString("pt-BR")}`;
      try { await store.put(recordNow(name)); saveName.value = ""; renderSaved(); } catch (error) { state.textContent = `Não foi possível salvar: ${error.message}`; }
    });
    exportBox.querySelector('[data-od="csv"]').addEventListener("click", () => run && download("geoinfra-od.csv", "text/csv", core.toCsv(recordNow("export"))));
    exportBox.querySelector('[data-od="json"]').addEventListener("click", () => run && download("geoinfra-od.json", "application/json", core.toExportJson(recordNow("export"))));

    /* ---------- start ---------- */
    buildPanel();
    drawPoints();
    renderSaved();
    (async () => {
      try {
        const response = await window.GeoInfraFetch.fetchRetry((u) => fetch(u), new URL("context.json", dataBase));
        if (!response.ok) throw new Error(`context.json: HTTP ${response.status}`);
        contextData = await response.json();
        contextData.groups.forEach((g) => ctxOptions.groups.add(g.id));
        if (live() && run) drawContext();
      } catch (error) {
        console.warn(`[od] pontos reais indisponíveis: ${error.message}`);
      }
    })();
    (async () => {
      try {
        const response = await window.GeoInfraFetch.fetchRetry((u) => fetch(u), new URL("cost-parameters.json", engineBase));
        if (!response.ok) throw new Error(`cost-parameters.json: HTTP ${response.status}`);
        costParams = await response.json();
        defaultTransfer = costParams.parameters["TRANSFER-HANDLING"].value;
        inputs.transfer_usd.placeholder = String(defaultTransfer);
        await od.init();
        if (live()) touch();
      } catch (error) {
        if (live()) { state.textContent = `Não foi possível carregar os dados de custo e de rede (${error.message}).`; calc.disabled = true; }
      }
    })();

    return {
      state: () => ({ values: JSON.parse(JSON.stringify(values)), origin, dest }),
      destroy: () => {
        alive = false;
        abort.abort();
        stopWatching();
        map.remove();
      },
      // test hooks: no hidden state; the same functions the buttons call
      _calculate: calculate,
    };
  };
})();
