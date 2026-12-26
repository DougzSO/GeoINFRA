// Modelar "dynamic" view: parameters -> Calcular -> map, table and chart produced by the
// engine (Pyodide, in a Web Worker). Results are screening alternatives, never approved routes.
// Loading the page calculates nothing: no network configuration is marked, Calcular is disabled
// until one is, and nothing is restored on F5.
(() => {
  const core = window.ModelarDynamicCore;
  const OSM = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
  const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
  const CLASS_LABEL = { instant: "instantâneo", fast: "rápido", preset: "preset" };
  const COLS = 18; // columns of the alternatives table
  const MARKERS = { pipeline: "círculo", road: "quadrado", truck: "quadrado", rail: "triângulo" };
  const SERIES = [
    ["capex_annualized", "CAPEX anualizado", "#0b3a66"],
    ["opex", "OPEX", "#3aa6bd"],
    ["penalty", "Penalidade de déficit", "#8a96a3"],
  ];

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

  const number = (value, digits = 0) =>
    Number.isFinite(value) ? value.toLocaleString("pt-BR", { maximumFractionDigits: digits, minimumFractionDigits: digits }) : "—";
  const money = (value, currency) =>
    Number.isFinite(value) ? `${currency ?? ""} ${new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 2 }).format(value)}`.trim() : "—";
  const slug = (text) => String(text).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-");
  const latlngs = (coordinates) => coordinates.map(([lon, lat]) => [lat, lon]);

  const download = (name, mime, text) => {
    const url = URL.createObjectURL(new Blob([text], { type: mime }));
    const link = el("a", { href: url, download: name });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  (window.GeoInfraViews ??= {}).dynamic = (root, context, saved) => {
    const { pilot, load, isCurrent } = context;
    const { StaleSelection } = window.GeoInfraPilots;
    const $ = (name) => root.querySelector(`[data-dyn="${name}"]`);
    let alive = true;
    const live = () => alive && isCurrent();

    const store = window.indexedDB ? window.ModelarStore.createStore(window.indexedDB) : null;
    let controls = [];
    let notIncluded = [];
    let values = {};
    let run = null; // { request, fingerprint, result, timings }
    let stale = false;
    let busy = false;
    let generation = 0;
    let focus = null; // source node clicked on the cost curve
    let plants = new Map(); // source node -> { names, points } (context layer of the plants)
    let contractModes = {}; // modes block of the pilot contract (enabled or not, with the reason)
    let shown = new Set(); // rows marked in the table: they drive the map and both curves
    let hidden = new Set(); // series switched off in a curve legend
    const expanded = new Set();
    const compareSel = new Set();
    let chartMetric = "lcot"; // "lcot" (money per tonne delivered) or "annual" (money per year)

    // The map exists, has a view and its tiles before the contract or the engine are asked for
    // anything: a failure further on never leaves it grey. Pilot bounds first; without them the
    // state outline refines a country-wide fallback.
    const BRAZIL = [[-33.8, -73.9], [5.3, -34.7]];
    const abort = new AbortController(); // pending engine call of this mount
    const map = L.map($("map"), { preferCanvas: true });
    L.tileLayer(OSM, { maxZoom: 16, opacity: 0.55, attribution: ATTRIBUTION }).addTo(map);
    L.control.scale({ imperial: false, maxWidth: 160 }).addTo(map);
    map.fitBounds(pilot.bounds || BRAZIL);
    if (!pilot.bounds && pilot.data?.shared) {
      load(`${pilot.data.shared}state.geojson`)
        .then((outline) => { if (live() && !map._dynFitted) map.fitBounds(L.geoJSON(outline).getBounds(), { padding: [8, 8], animate: false }); })
        .catch(() => {}); // the fallback view stays
    }
    // A map shown after being hidden (tab, collapsed panel) is measured again.
    const stopWatching = window.GeoInfraMap.observe(map, $("map"), () => alive);
    // The alternatives have a pane of their own, above every context layer, and an SVG renderer so
    // that a context layer drawn below stays clickable where no alternative passes.
    map.createPane("alternatives").style.zIndex = 420;
    const altRenderer = L.svg({ pane: "alternatives" });
    const edgeLayer = L.layerGroup().addTo(map);
    // The clicked plant is ringed above every other layer.
    map.createPane("focus").style.zIndex = 640;
    const focusRenderer = L.svg({ pane: "focus" });
    const focusLayer = L.layerGroup().addTo(map);
    let contextMap = null; // context layers of the pilot contract (portal.context_layers)
    const contextState = { supplyCase: "central", selectedIds: null, trunks: [], alternatives: [] };
    const updateContext = (patch = {}) => {
      Object.assign(contextState, patch);
      if (contextMap) contextMap.update(contextState);
    };

    const setState = (text, kind = "") => {
      const node = alive ? $("state") : null;
      if (!node) return; // unmounted: nothing to write to
      node.textContent = text;
      node.dataset.kind = kind;
    };

    /* ---------- panel ---------- */
    const inputs = new Map();

    const parse = (control, node) => {
      if (control.kind === "bool") return node.checked;
      if (control.kind === "number") {
        // an empty field is a choice for the penalty (delivery as an equality), not "back to default"
        if (node.value === "") return control.alwaysSend ? null : control.default;
        const n = Number(node.value);
        return Number.isFinite(n) ? n : control.default;
      }
      return node.value;
    };

    const refreshBadge = (control) => {
      const badge = inputs.get(control.id).badge;
      const origin = core.originOf(control, values[control.id]);
      badge.textContent = origin;
      badge.className = `dyn-origin is-${slug(origin)}`;
      inputs.get(control.id).row.dataset.origin = slug(origin); // marks "saiba mais" without opening it
    };

    const onEdit = (control) => {
      refreshBadge(control);
      syncCalc();
      if (control.cls === "instant") {
        if (run) renderResults();
        return;
      }
      updateStale();
    };

    const field = (control) => {
      const entry = { badge: el("span", { class: "dyn-origin" }) };
      let node;
      if (control.kind === "select") {
        node = el("select", {}, control.options.map((o) => el("option", { value: o, text: (control.labels && control.labels[o]) || o })));
        node.value = values[control.id];
        node.addEventListener("change", () => { values[control.id] = parse(control, node); onEdit(control); });
        entry.nodes = [node];
      } else if (control.kind === "configs") {
        entry.nodes = control.options.map((letter) => {
          const box = el("input", { type: "checkbox", checked: values[control.id].includes(letter) });
          box.addEventListener("change", () => {
            values[control.id] = control.options.filter((o) => entry.nodes.find((n) => n.box.dataset.letter === o).box.checked);
            onEdit(control);
          });
          box.dataset.letter = letter;
          const label = el("label", { class: "dyn-check" }, box, ` ${letter}: ${control.labels[letter]}`);
          return Object.assign(label, { box });
        });
      } else if (control.kind === "bool") {
        node = el("input", { type: "checkbox", checked: Boolean(values[control.id]) });
        node.addEventListener("change", () => { values[control.id] = parse(control, node); onEdit(control); });
        entry.nodes = [node];
      } else {
        node = el("input", { type: "number", step: control.step, value: values[control.id] ?? "", placeholder: control.default === null ? "padrão" : "" });
        if (control.min !== undefined) node.min = control.min;
        if (control.max !== undefined) node.max = control.max;
        node.addEventListener("input", () => { values[control.id] = parse(control, node); onEdit(control); });
        entry.nodes = [node];
      }
      entry.sync = () => {
        if (control.kind === "configs") entry.nodes.forEach((n) => { n.box.checked = values[control.id].includes(n.box.dataset.letter); });
        else if (control.kind === "bool") entry.nodes[0].checked = Boolean(values[control.id]);
        else entry.nodes[0].value = values[control.id] ?? "";
      };
      inputs.set(control.id, entry);
      const unit = control.kind === "number" && control.unit !== "—" ? control.unit : "";
      const more = el("details", { class: "dyn-more" },
        el("summary", { "aria-label": `Saiba mais: ${control.label}`, title: [unit, control.hint || control.source, `origem: ${control.origin}`].filter(Boolean).join(" · "), text: "ⓘ" }),
        el("div", { class: "dyn-meta" },
          el("span", { class: "dyn-unit", text: control.unit }),
          el("span", { class: `dyn-class is-${control.cls}`, text: CLASS_LABEL[control.cls] }),
          entry.badge),
        control.source ? el("small", { text: control.source }) : null,
        control.hint ? el("small", { text: control.hint }) : null);
      const row = el("div", { class: control.kind === "configs" ? "dyn-field is-block" : "dyn-field" },
        el("span", { class: "dyn-label", title: unit ? `${control.label} (${unit})` : control.label, text: control.label },
          unit ? el("small", { class: "dyn-unit-inline", text: ` ${unit}` }) : null),
        el("div", { class: "dyn-inputs" }, entry.nodes),
        more);
      entry.row = row;
      refreshBadge(control);
      return row;
    };

    /* ---------- source-selection criteria (preset + editable thresholds) ---------- */
    // Filters the published SP-1c table by supply and straight-line distance. It does not feed
    // the engine: the run below still uses every source of the chosen graph.
    let presets = [];
    let criteriaTable = null;
    let trunkIds = []; // reference pipelines of the pilot contract (pilot.yaml)
    let destinationName = "o destino";
    const CUSTOM = "Personalizado";
    const criteriaBlock = () => {
      // Opens on "all SP-1c sources"; the Petrobras preset stays in the list (it selects zero plants).
      const initial = core.defaultCriteriaPreset(presets);
      const state = { name: initial.name, rules: { ...initial.rules }, supplyCase: "central" };
      const result = el("p", { class: "dyn-hint", role: "status", "aria-live": "polite" });
      const detail = el("p", { class: "dyn-hint" });
      const nodes = {};
      const refresh = () => {
        const r = state.rules;
        const out = core.selectByCriteria(criteriaTable.rows, r, state.supplyCase);
        const sum = number(out.totalKt, 1);
        result.textContent = `${out.selected.length} de ${out.considered} usinas · ${number(out.totalKt, 1)} kt CO₂/ano`;
        detail.textContent = out.selected.length
          ? `Cenário ${state.supplyCase}, classe C (não é fluxo). ${number(out.lineKm, 0)} km em linha reta até o tronco mais próximo.`
          : `Nenhuma fonte da base SP-1c atende aos critérios no cenário ${state.supplyCase}: é resultado, não erro. Ajuste os limiares ou o cenário.`;
        if (out.withoutDistance) detail.textContent += ` ${out.withoutDistance} fontes sem valor ou sem distância foram excluídas, não tratadas como zero.`;
        updateContext({ supplyCase: state.supplyCase, selectedIds: new Set(out.selected.map((s) => s.facility_id)), trunks: r.trunks || [] });
      };
      const edited = () => { state.name = CUSTOM; nodes.preset.value = CUSTOM; refresh(); };
      const fill = () => {
        const r = state.rules;
        nodes.min.value = r.min_supply_kt_per_year ?? "";
        nodes.max.value = r.max_distance_to_right_of_way_km ?? "";
        nodes.dest.value = r.max_distance_to_destination_km ?? "";
        trunkIds.forEach((trunk) => { nodes[trunk].checked = (r.trunks || []).includes(trunk); });
      };
      const num = (node, key) => () => {
        if (node.value === "") delete state.rules[key]; else state.rules[key] = Number(node.value);
        edited();
      };
      nodes.preset = el("select", {}, [...presets.map((p) => p.name), CUSTOM].map((n) => el("option", { value: n, text: n })));
      nodes.preset.value = initial.name;
      nodes.preset.addEventListener("change", () => {
        const chosen = presets.find((p) => p.name === nodes.preset.value);
        if (!chosen) return;
        state.name = chosen.name;
        state.rules = { ...chosen.rules };
        fill();
        refresh();
      });
      nodes.min = el("input", { type: "number", min: 0, step: 10, placeholder: "sem mínimo" });
      nodes.max = el("input", { type: "number", min: 0, step: 10, placeholder: "sem limite" });
      nodes.dest = el("input", { type: "number", min: 0, step: 10, placeholder: "sem limite" });
      nodes.min.addEventListener("input", num(nodes.min, "min_supply_kt_per_year"));
      nodes.max.addEventListener("input", num(nodes.max, "max_distance_to_right_of_way_km"));
      nodes.dest.addEventListener("input", num(nodes.dest, "max_distance_to_destination_km"));
      const trunkBoxes = trunkIds.map((trunk) => {
        nodes[trunk] = el("input", { type: "checkbox" });
        nodes[trunk].addEventListener("change", () => {
          state.rules.trunks = trunkIds.filter((x) => nodes[x].checked);
          edited();
        });
        return el("label", {}, nodes[trunk], ` ${trunk}`);
      });
      const caseSelect = el("select", {}, ["low", "central", "high"].map((c) => el("option", { value: c, text: c })));
      caseSelect.value = "central";
      caseSelect.addEventListener("change", () => { state.supplyCase = caseSelect.value; refresh(); });
      const row = (label, ...children) => el("div", { class: "dyn-field" }, el("label", { text: label }), ...children);
      fill();
      refresh();
      return el("details", { class: "dyn-group" },
        el("summary", { text: "Critérios de seleção de fontes" }),
        row("Preset", nodes.preset),
        row("Cenário de oferta", caseSelect),
        row("Oferta acima de (kt/ano)", nodes.min),
        row("A menos de (km) do tronco", nodes.max),
        row("Troncos", el("div", { class: "dyn-inline" }, trunkBoxes)),
        row(`A menos de (km) de ${destinationName}`, nodes.dest),
        result,
        el("details", { class: "dyn-more is-text" }, el("summary", { text: "saiba mais" }),
          detail,
          el("p", { class: "dyn-hint", text: "Filtra a tabela SP-1c por oferta (kt CO₂/ano) e distância em linha reta (km) até o tronco. Critérios estritos (mais de / menos de). Não altera o cálculo, não prova conexão nem viabilidade. Origem do preset Petrobras: HIPÓTESE (ADR-0025)." })));
    };

    const buildPanel = () => {
      const panel = $("panel");
      const order = [];
      controls.forEach((c) => { const t = core.groupTitle(c); if (!order.includes(t)) order.push(t); });
      order.sort((a, b) => (a === core.GROUPS.model) - (b === core.GROUPS.model)); // "Avançado" last
      const blocks = order.map((title) => {
        const block = el("details", { class: "dyn-group", open: title === core.GROUPS.scenario }, el("summary", { text: title }));
        controls.filter((c) => core.groupTitle(c) === title).forEach((c) => block.append(field(c)));
        return block;
      });
      const missing = el("details", { class: "dyn-group" },
        el("summary", { text: `Não incluído no custo (${notIncluded.length})` }),
        el("p", { class: "dyn-hint", text: "Sem valor rastreável: não estimados nem somados." }),
        el("ul", {}, notIncluded.map((m) => el("li", { title: m.note || m.unit }, el("details", {}, el("summary", { text: m.id }), el("small", { text: m.note || m.unit }))))));
      panel.replaceChildren(
        el("details", { class: "dyn-more is-text" }, el("summary", { text: "saiba mais" }),
          el("p", { class: "dyn-hint", text: "Classes: instantâneo recalcula a exibição; rápido e preset exigem Calcular. Campo editado passa a origem USUÁRIO (ⓘ em laranja); hipótese, ⓘ tracejado." })),
        ...(criteriaTable && presets.length ? [criteriaBlock()] : []), ...blocks, missing);
    };

    const request = () => core.toRunRequest(controls, values);
    const NO_CONFIG = "Marque uma ou mais configurações e clique em Calcular.";
    // Calcular needs a marked configuration and no run in progress.
    const syncCalc = () => {
      const calc = alive ? $("calc") : null;
      if (calc) calc.disabled = busy || !core.canCalculate(values);
    };
    const updateStale = () => {
      stale = Boolean(run) && core.isStale(run.fingerprint, request());
      $("results").classList.toggle("is-stale", stale);
      $("calc").classList.toggle("is-pending", stale);
      syncCalc();
      if (!core.canCalculate(values)) setState(run ? `Nenhuma configuração marcada; resultado desatualizado. ${NO_CONFIG}` : NO_CONFIG, run ? "stale" : "idle");
      else if (stale) setState("Parâmetros alterados, resultado desatualizado. Clique em Calcular.", "stale");
      else if (run) setState(describeRun(), "ok");
      else setState("Configurações marcadas. Clique em Calcular.", "idle");
    };

    const describeRun = () => {
      const t = run.timings || {};
      const alts = (run.result && run.result.alternatives) || [];
      const without = alts.filter((a) => !core.hasSolution(a));
      const tail = without.length
        ? ` ${without.length} de ${alts.length} alternativas sem solução: ${without.map((a) => `${a.id} ${(core.STATUS_LABELS[a.status] || a.status)}`).join("; ")}.`
        : "";
      return `Resultado de ${run.request.preset}; cálculo ${number((t.solve_ms || 0) / 1000, 1)} s${t.cold ? " (inclui carga do motor)" : ""}.${tail}`;
    };

    /* ---------- run ---------- */
    const calculate = async () => {
      if (busy || !controls.length || !core.canCalculate(values)) return;
      busy = true;
      const mine = ++generation;
      const req = request();
      syncCalc();
      $("results").setAttribute("aria-busy", "true");
      setState(window.ModelarEngineWarm ? "Calculando…" : "Calculando; a primeira execução carrega o motor Pyodide (pode levar um minuto)…", "busy");
      try {
        const started = performance.now();
        const answer = await window.ModelarEngine.run(pilot.id, req.preset, req.params, undefined, abort.signal);
        if (!live() || mine !== generation) return;
        const cold = !window.ModelarEngineWarm;
        window.ModelarEngineWarm = true;
        run = {
          request: req, fingerprint: core.fingerprint(req), result: answer.result,
          values: JSON.parse(JSON.stringify(values)),
          timings: { ...answer.timings, cold, wall_ms: performance.now() - started },
        };
        focus = null;
        shown = new Set();
        hidden = new Set();
        renderResults();
        updateStale();
      } catch (error) {
        if (error instanceof StaleSelection || error.name === "AbortError" || !live()) return;
        // The engine is one part of the page: its failure is a warning, the map and layers stay.
        setState(`Aviso: o motor de cálculo não respondeu (${error.message}). O mapa e as camadas de contexto continuam disponíveis; use Calcular para tentar de novo.`, "warn");
      } finally {
        busy = false;
        if (alive) {
          syncCalc();
          const results = $("results");
          if (results) results.removeAttribute("aria-busy");
        }
      }
    };

    /* ---------- results ---------- */
    const sealBadges = (alt) =>
      el("span", { class: "dyn-seals" }, ((alt.seal && alt.seal.selo) || []).map((s) => el("span", { class: `dyn-origin is-${slug(s)}`, text: s })));

    // "duto: 12 usinas (340 kt/ano) + rodoviário (caminhão): 119 usinas (8.082 kt/ano)"
    const modalCounts = (alt) => {
      if (alt.id === "d" && core.hasSolution(alt) && !core.scopeDeclared(alt)) return "escopo não declarado: modal escolhido não apresentado";
      const parts = core.modalSummary(alt).map((s) => `${s.label}: ${s.plants} usina${s.plants === 1 ? "" : "s"} (${number(s.kt, 0)} kt/ano)`);
      return parts.length ? parts.join(" + ") : core.modalsOf(alt).join(" + ");
    };

    const selection = (ranked) => core.effectiveSelection(ranked, shown);

    const drawMap = (ranked) => {
      edgeLayer.clearLayers();
      const { alts, auto } = selection(ranked);
      const note = $("selection-note");
      note.textContent = auto
        ? `Nenhuma alternativa marcada: mapa e curvas mostram a de menor LCOT (${alts[0].id}). Marque linhas na tabela para comparar.`
        : "";
      note.hidden = !auto;
      const picked = alts.filter((a) => a.geojson);
      picked.forEach((alt, index) => {
        L.geoJSON(alt.geojson, {
          pane: "alternatives",
          renderer: altRenderer,
          style: (f) => ({
            color: core.altColor(alt.id),
            // the first is drawn widest, so that shared stretches keep every colour visible
            weight: 3 + 3 * (picked.length - 1 - index),
            dashArray: f.properties.mode === "road" ? "2 7" : f.properties.reference ? "6 4" : null,
            lineCap: f.properties.mode === "road" ? "round" : "butt",
            opacity: 0.9,
          }),
          onEachFeature: (f, layer) => layer.bindTooltip(
            `${alt.id} · modal do trecho: ${core.modalLabel(f.properties.mode || "pipeline")}${f.properties.source ? ` (usina ${f.properties.source} → ${f.properties.to})` : ""} — ${number(f.properties.km, 1)} km, custo ${money(f.properties.cost, alt.level1.objective.currency)}/ano — ${f.properties.geometry_kind}`),
        }).addTo(edgeLayer);
      });
      updateContext({ alternatives: picked });
      const legend = $("legend-alternatives");
      legend.replaceChildren();
      if (picked.length) {
        legend.append(el("div", { class: "dyn-keys" }, picked.map((a) =>
          el("span", { class: "modelar-key", "data-alt": a.id }, el("i", { style: `background:${core.altColor(a.id)}` }), `${a.id} ${a.name}`))),
        el("p", { class: "dyn-modal-legend" }, el("strong", { text: "Modal dos trechos: " }),
          picked.map((a) => `${a.id} ${modalCounts(a)}`).join("; ") + ". Linha cheia ou tracejada longa: duto; pontilhada: caminhão (os km vêm da matriz rodoviária). Retas esquemáticas, não traçados."));
      } else {
        legend.append(el("p", { text: ranked.some(core.hasSolution) ? "Nenhuma alternativa no mapa." : "Nenhuma alternativa com solução: nada a desenhar no mapa (veja o motivo na tabela)." }));
      }
      const layer = L.featureGroup(edgeLayer.getLayers());
      if (layer.getLayers().length && !map._dynFitted) {
        map.fitBounds(layer.getBounds(), { padding: [20, 20], animate: false }); // no zoom animation: a view unmounted mid-animation would fail
        map._dynFitted = true;
      }
    };

    // Horizontal bars in HTML: the full label wraps, the value sits in its own column (never
    // clipped, also for the longest bar), and every row carries its raw value for the tests.
    const drawChart = (ranked) => {
      const box = $("chart");
      box.replaceChildren();
      const lcot = chartMetric === "lcot";
      $("chart-title").textContent = lcot ? "LCOT por alternativa (moeda por t de CO₂ entregue)" : "Custo anual por alternativa";
      const rows = ranked.map((a) => ({ a, d: core.decompose(a, controls, run.values) })).filter((r) => r.d);
      if (!rows.length) {
        box.append(el("p", { class: "dyn-hint", text: "Gráfico indisponível: nenhuma alternativa tem solução (veja o motivo na tabela)." }));
        return;
      }
      const cur = rows[0].a.level1.objective.currency;
      const total = (d) => (d.capex_annualized ?? d.network) + (d.opex ?? 0) + d.penalty;
      const raw = ({ a, d }) => (lcot ? core.lcotOf(a) : total(d));
      const max = Math.max(1e-9, ...rows.map((r) => raw(r) ?? 0));
      const list = el("div", { class: "dyn-bars", role: "list" });
      rows.forEach((row) => {
        const { a, d } = row;
        const value = raw(row);
        const label = `${a.id} · ${a.name} (${core.modalsOf(a).join(" + ")})`;
        const track = el("div", { class: "dyn-bar-track" });
        if (value !== null && lcot) {
          track.append(el("span", { class: "dyn-seg", style: `width:${(100 * value) / max}%;background:${SERIES[0][2]}`, title: `LCOT: ${cur} ${number(value, 2)}/t entregue` }));
        } else if (value !== null) {
          const parts = d.derived ? [d.capex_annualized, d.opex, d.penalty] : [d.network + d.legs, 0, d.penalty];
          parts.forEach((v, k) => {
            if (v > 0) track.append(el("span", { class: "dyn-seg", style: `width:${(100 * v) / max}%;background:${SERIES[k][2]}`, title: `${SERIES[k][1]}: ${money(v, cur)}/ano` }));
          });
        }
        const text = value === null ? "sem valor (nada entregue)" : lcot ? `${cur ?? ""} ${number(value, 2)}/t`.trim() : `${money(value, cur)}/ano`;
        list.append(el("div", { class: "dyn-bar-row", role: "listitem", "data-alt": a.id, "data-raw": value === null ? "" : String(value) },
          el("span", { class: "dyn-bar-label", text: label }), track, el("span", { class: "dyn-bar-value", text })));
      });
      // only the parts some bar actually draws get a key
      const partsOf = (d) => (d.derived ? [d.capex_annualized, d.opex, d.penalty] : [d.network + d.legs, 0, d.penalty]);
      const keys = lcot ? [[null, "LCOT = custo anualizado de transporte ÷ CO₂ entregue", SERIES[0][2]]] : SERIES.filter((_, k) => rows.some(({ d }) => partsOf(d)[k] > 0));
      box.append(list, el("div", { class: "dyn-keys" }, keys.map(([, label, color]) =>
        el("span", { class: "modelar-key" }, el("i", { style: `background:${color}` }), label))),
      el("p", { class: "dyn-hint", text: lcot
        ? `LCOT em ${cur ?? "—"} por tonelada de CO₂ entregue (custo anualizado de transporte do sistema ÷ entrega anual). Parcial: itens não incluídos no custo ficam fora; não inclui captura. Alternativas com valores iguais no gráfico têm o mesmo valor bruto (conferido no teste de fumaça).`
        : `Valores em ${cur ?? "—"} por ano. A divisão CAPEX/OPEX deriva do objetivo e dos parâmetros PIPE-CRF e PIPE-OM efetivos; custos de caminhão e ferrovia entram como OPEX.` }));
    };

    /* ---------- the two charts tied to the metric toggle ---------- */
    const plantName = (source) => (plants.get(source) ? plants.get(source).names.join(" + ") : String(source));
    const modeKeys = (modes) => el("div", { class: "dyn-keys" }, modes.map((m) =>
      el("span", { class: "modelar-key" }, el("i", { style: `background:${core.modeColor(m)}` }), core.modalLabel(m))));
    const perUnit = (value, currency) =>
      chartMetric === "lcot" ? `${currency ?? ""} ${number(value, 2)}/t`.trim() : `${money(value, currency)}/ano`;
    const yTitle = (currency) => (chartMetric === "lcot" ? `LCOT (${currency}/t)` : `custo anual (${currency}/ano)`);

    // Axes of both charts: same size, so the two read side by side.
    const plot = (maxX, maxY, xTitle, currency, label) => {
      const W = 480, H = 480, L = 62, B = 40, T = 12, R = 14;
      const node = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "dyn-scatter", role: "img", "aria-label": label, "data-metric": chartMetric });
      const add = (tag, attrs, text) => {
        const child = svg(tag, attrs);
        if (text !== undefined) child.textContent = text;
        node.append(child);
        return child;
      };
      const sx = (v) => L + ((W - L - R) * v) / maxX;
      const sy = (v) => H - B - ((H - B - T) * v) / maxY;
      const tick = (v) => (chartMetric === "lcot" ? number(v, maxY < 10 ? 1 : 0) : money(v));
      for (let i = 0; i <= 4; i += 1) {
        const x = (maxX * i) / 4;
        const y = (maxY * i) / 4;
        add("line", { x1: sx(x), x2: sx(x), y1: T, y2: H - B, stroke: "#dde3ea" });
        add("line", { x1: L, x2: W - R, y1: sy(y), y2: sy(y), stroke: "#dde3ea" });
        add("text", { x: sx(x), y: H - B + 14, "text-anchor": "middle", "font-size": 10 }, number(x, 0));
        add("text", { x: L - 6, y: sy(y) + 3, "text-anchor": "end", "font-size": 10 }, tick(y));
      }
      add("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle", "font-size": 11 }, xTitle);
      add("text", { x: 12, y: (T + H - B) / 2, "text-anchor": "middle", "font-size": 11, transform: `rotate(-90 12 ${(T + H - B) / 2})` }, yTitle(currency));
      return { node, add, sx, sy };
    };

    // Series legend: one button per selected alternative, click to hide or show it in both curves.
    const seriesKeys = (ranked, alts) => el("div", { class: "dyn-keys" }, alts.map((a) => {
      const on = !hidden.has(a.id);
      const button = el("button", { type: "button", class: "modelar-key dyn-series", "data-alt": a.id, "aria-pressed": String(on), title: on ? "Ocultar a série" : "Mostrar a série" },
        el("i", { style: `background:${core.altColor(a.id)}` }), `alternativa ${a.id}`);
      button.addEventListener("click", () => {
        hidden.has(a.id) ? hidden.delete(a.id) : hidden.add(a.id);
        drawDistance(ranked);
        drawCurve(ranked);
      });
      return button;
    }));

    // Point marker by modal: circle (pipeline), square (truck), triangle (rail), diamond (other).
    const marker = (chart, mode, x, y, attrs) => {
      if (mode === "pipeline") return chart.add("circle", { ...attrs, cx: x, cy: y, r: 3.2 });
      if (mode === "road" || mode === "truck") return chart.add("rect", { ...attrs, x: x - 3, y: y - 3, width: 6, height: 6 });
      return chart.add("path", { ...attrs, d: mode === "rail" ? `M${x} ${y - 4}l4 7h-8z` : `M${x} ${y - 4}l4 4l-4 4l-4-4z` });
    };

    // Cost x distance: one series per selected alternative (colour), one marker shape per modal.
    const drawDistance = (ranked) => {
      const box = $("chart-distance");
      box.replaceChildren();
      const lcot = chartMetric === "lcot";
      $("distance-title").textContent = lcot ? "Curva LCOT × distância" : "Curva custo anual × distância";
      const { alts } = selection(ranked);
      const value = (p) => core.metricValue(p, chartMetric);
      const points = core.lcotDistancePoints(alts.filter((a) => !hidden.has(a.id))).filter((p) => Number.isFinite(value(p)));
      if (!points.length) {
        const off = alts.some((a) => hidden.has(a.id));
        box.append(el("p", { class: "dyn-hint", text: off ? "Nenhum ponto nas séries visíveis: clique na legenda para mostrar as ocultas." : "Curva por distância indisponível: nenhuma usina atendida com distância conhecida." }));
        if (off) box.append(seriesKeys(ranked, alts));
        return;
      }
      const cur = alts[0].level1.objective.currency;
      const chart = plot(Math.max(...points.map((p) => p.km)) * 1.05 || 1, Math.max(...points.map(value)) * 1.05 || 1,
        "distância (km)", cur, `${yTitle(cur)} contra a distância em km, por alternativa`);
      points.forEach((p) => {
        const c = marker(chart, p.mode, chart.sx(p.km), chart.sy(value(p)), { class: "dyn-point", fill: core.altColor(p.alt), "fill-opacity": 0.55, "data-mode": p.mode, "data-alt": p.alt, "data-value": value(p) });
        c.append(Object.assign(svg("title"), { textContent: `${p.alt} · ${plantName(p.source)} (${p.source}) · ${core.modalLabel(p.mode)} · ${number(p.km, 1)} km · ${perUnit(value(p), cur)} · ${number(p.kt, 1)} kt/ano` }));
      });
      const modes = [...new Set(points.map((p) => p.mode))];
      const shapes = modes.map((m) => `${MARKERS[m] || "losango"}: ${core.modalLabel(m)}`).join("; ");
      const counts = modes.map((m) => `${core.modalLabel(m)}: ${points.filter((p) => p.mode === m).length} pontos`);
      box.append(chart.node, seriesKeys(ranked, alts),
        el("p", { class: "dyn-hint", text: `Marcadores (${shapes}). Um ponto por usina atendida em cada alternativa selecionada (${counts.join("; ")}). Eixo x: km do trecho de caminhão ou distância média ponderada pelo fluxo no duto; eixo y: ${lcot ? "custo por t" : "custo anual alocado"} da usina. No caminhão o custo por t é linear na distância (taxa por t-km, ${alts.some(core.roadHasLiquefaction) ? "mais a liquefação por t, transferência de contexto" : "sem liquefação"}; sem terminais); no duto depende do fluxo agregado, não só da distância. Triagem, não validação.` }));
    };

    // Transport cost curves of the selected alternatives: overlaid steps by source, cheapest first.
    const drawCurve = (ranked) => {
      const box = $("chart-curve");
      box.replaceChildren();
      const lcot = chartMetric === "lcot";
      const { alts } = selection(ranked);
      $("curve-title").textContent = lcot ? "Curva de custo de transporte por usina (LCOT alocado)" : "Curva de custo anual de transporte por usina";
      const series = alts.filter((a) => !hidden.has(a.id)).map((alt) => ({ alt, ...core.supplyCurve(alt, chartMetric) })).filter((c) => c.steps.length);
      if (!series.length) {
        const off = alts.some((a) => hidden.has(a.id));
        box.append(el("p", { class: "dyn-hint", text: off ? "Nenhuma usina nas séries visíveis: clique na legenda para mostrar as ocultas." : "Curva por usina indisponível: nenhuma usina atendida." }));
        if (off) box.append(seriesKeys(ranked, alts));
        return;
      }
      const cur = series[0].alt.level1.objective.currency;
      const chart = plot(Math.max(...series.map((c) => c.totalKt)), Math.max(...series.flatMap((c) => c.steps.map((s) => s.value))) * 1.05 || 1,
        "CO₂ acumulado (kt/ano)", cur, `${yTitle(cur)} por usina contra o CO₂ acumulado em kt por ano, alternativas ${series.map((c) => c.alt.id).join(", ")}`);
      const fill = series.length > 1 ? 0.18 : 0.45;
      series.forEach(({ alt, steps }) => {
        const color = core.altColor(alt.id);
        let previous = chart.sy(0);
        steps.forEach((s) => {
          const on = focus === s.source;
          const rect = chart.add("rect", {
            x: chart.sx(s.x0), y: chart.sy(s.value), width: chart.sx(s.x1) - chart.sx(s.x0), height: chart.sy(0) - chart.sy(s.value),
            fill: color, "fill-opacity": fill, stroke: on ? "#ffb300" : "none", "stroke-width": on ? 2.5 : 0,
            class: "dyn-step", tabindex: 0, role: "button", "aria-pressed": String(on),
            "aria-label": `Destacar ${plantName(s.source)}`, "data-alt": alt.id, "data-source": s.source, "data-mode": s.mode, "data-kt": s.kt, "data-value": s.value,
          });
          rect.append(Object.assign(svg("title"), { textContent: `${alt.id} · ${plantName(s.source)} (${s.source}) · ${number(s.kt, 1)} kt/ano · ${perUnit(s.value, cur)} · ${core.modalLabel(s.mode)}` }));
          rect.addEventListener("click", () => pick(ranked, s.source));
          rect.addEventListener("keydown", (event) => {
            if (event.key !== "Enter" && event.key !== " ") return;
            event.preventDefault();
            pick(ranked, s.source);
          });
          // outline of the step, dotted where the source goes by truck
          const edge = { stroke: color, "stroke-width": 1.5, "pointer-events": "none" };
          chart.add("line", { ...edge, x1: chart.sx(s.x0), x2: chart.sx(s.x0), y1: previous, y2: chart.sy(s.value) });
          chart.add("line", { ...edge, x1: chart.sx(s.x0), x2: chart.sx(s.x1), y1: chart.sy(s.value), y2: chart.sy(s.value), ...(s.mode === "road" ? { "stroke-dasharray": "3 2" } : {}) });
          previous = chart.sy(s.value);
        });
      });
      const off = focus && !plants.get(focus) ? " (sem posição no mapa)" : "";
      const sizes = series.map((c) => `${c.alt.id}: ${c.steps.length} origens, ${number(c.totalKt, 1)} kt/ano`).join("; ");
      box.append(chart.node, seriesKeys(ranked, alts),
        el("p", { class: "dyn-hint", role: "status", text: focus ? `Destacada: ${plantName(focus)} (${focus})${off}; linha marcada no nível 2 da tabela.` : "Clique numa usina para destacá-la no mapa e na tabela." }),
        el("p", { class: "dyn-hint", text: `Um degrau por nó de origem (pode reunir mais de uma usina), do mais barato ao mais caro; a largura é a oferta (${sizes}). Contorno pontilhado: caminhão. ${lcot ? "Custo alocado à usina ÷ sua oferta; não inclui a penalidade de déficit." : "Custo anual alocado à usina."} Triagem, não validação.` }));
    };

    const drawFocus = () => {
      focusLayer.clearLayers();
      const plant = focus && plants.get(focus);
      if (!plant) return;
      plant.points.forEach((point, k) => {
        const marker = L.circleMarker(point, { pane: "focus", renderer: focusRenderer, radius: 12, color: "#ffb300", weight: 4, fill: false, interactive: false });
        marker.bindTooltip(plant.names[k], { permanent: true, direction: "top", className: "modelar-mill" }).addTo(focusLayer);
      });
      map.panInside(plant.points[0], { padding: [40, 40], animate: false });
    };

    const pick = (ranked, source) => {
      focus = source;
      selection(ranked).alts.forEach((a) => expanded.add(a.id));
      drawTable(ranked);
      drawCurve(ranked);
      drawFocus();
    };

    // The selection changed: map and both curves follow it together.
    const applySelection = (ranked) => {
      focus = null;
      drawTable(ranked);
      drawMap(ranked);
      drawDistance(ranked);
      drawCurve(ranked);
      drawFocus();
    };

    const level2 = (alt, on) => {
      const o = alt.level1.objective;
      const l2sources = (alt.level2 && alt.level2.sources) || [];
      const ex = (alt.level1.territorial && alt.level1.territorial.exposed_km) || {};
      const rows = core.sourcesOfLevel2(alt, values.level2_rows);
      const marked = on ? focus : null;
      // the clicked plant is always listed, even beyond the row limit
      if (marked && !rows.some((r) => r.source === marked)) rows.push(...l2sources.filter((r) => r.source === marked));
      return el("div", { class: "dyn-l2" },
        el("p", { class: "dyn-modal-summary", text: `Modal por usina: ${modalCounts(alt)}.` }),
        core.singleModalNote(alt, run.result) ? el("p", { class: "dyn-hint", text: core.singleModalNote(alt, run.result) }) : null,
        el("p", {}, `Equilíbrio de massa: ${alt.balance && alt.balance.closed ? "fechado" : "NÃO fechado"}; entregue ${number(alt.level1.delivered_kt_per_year, 1)} kt/ano. Custo parcial (itens não incluídos ficam fora do total).`),
        Object.keys(ex).length ? el("p", { text: "Exposição territorial (km, triagem; não é validação): " + Object.entries(ex).map(([k, v]) => `${k} ${number(v, 1)}`).join("; ") }) : null,
        el("table", { class: "modelar-table" },
          el("thead", {}, el("tr", {}, ["Fonte", "Oferta (kt/ano)", "Modal / decisão", "Custo compartilhado", "Custo direto", "Total", `${o.currency}/t`].map((h) => el("th", { text: h })))),
          el("tbody", {}, rows.map((r) => el("tr", { class: r.source === marked ? "is-focus" : "", "data-source": r.source }, [r.source, number(r.supply_kt, 1), r.decision === "excluded" ? "excluída" : core.modalLabel(r.decision), money(r.shared_cost, o.currency), money(r.direct_cost, o.currency), money(r.total_cost, o.currency), number(r.cost_per_t, 1)].map((v) => el("td", { text: v })))))),
        el("p", { class: "dyn-hint", text: `Mostrando ${rows.length} de ${l2sources.length} fontes (maior custo primeiro).` }));
    };

    // What each compared mode's cost includes and lacks, and why two modes are not equivalent.
    const scopeCell = (alt) => {
      const unequal = core.scopeMismatch([alt]);
      return el("td", { class: "dyn-scope" },
        ...core.scopeLines(alt).map((line) => el("div", { text: line })),
        unequal.length ? el("div", { class: "dyn-warn", text: `escopo não equivalente: ${unequal.join("; ")}` }) : null);
    };

    const drawTable = (ranked) => {
      const unequal = core.scopeMismatch(ranked);
      $("scope-note").textContent = unequal.length ? `Comparação entre modais, escopo não equivalente: ${unequal.join("; ")}.` : "";
      const body = $("table").querySelector("tbody");
      body.replaceChildren();
      ranked.forEach((alt) => {
        // One broken alternative never takes the others down: it becomes a readable row.
        try { drawRow(body, ranked, alt); } catch (error) {
          body.append(el("tr", { class: "dyn-unsolved" }, el("td", { colSpan: COLS, text: `${alt && alt.id}: não foi possível exibir esta alternativa (${error.message}). Status do motor: ${alt && alt.status}.` })));
        }
      });
    };

    const solverCells = (alt) => {
      const f = core.solverFacts(alt);
      const gap = f.gap === null ? "—" : f.gap === 0 ? "0 %" : f.gap < 1e-6 ? "< 0,0001 %" : `${number(100 * f.gap, 4)} %`;
      return [
        el("td", { class: "dyn-minor", text: f.seconds === null ? "—" : `${number(f.seconds, 2)} s` }),
        el("td", { class: "dyn-minor", text: gap }),
        el("td", { class: "dyn-minor", text: f.stop }),
      ];
    };

    const drawRow = (body, ranked, alt) => {
      {
        const o = (alt.level1 && alt.level1.objective) || {};
        const info = core.statusInfo(alt, run.request);
        if (info && !core.hasSolution(alt)) {
          // No solution: status, the engine's reason and what to try; no costs, no km, no flow.
          const showBox = el("input", { type: "checkbox", disabled: true, "aria-label": `${alt.id} sem solução: nada a mostrar no mapa` });
          body.append(el("tr", { class: "dyn-unsolved", "data-status": String(alt.status) },
            el("td", {}), el("td", {}, showBox),
            el("td", { text: `${alt.id} · ${alt.name || ""}` }),
            el("td", { text: core.modalsOf(alt).join(" + ") }),
            scopeCell(alt),
            el("td", { class: "dyn-status is-bad", text: info.label }),
            ...solverCells(alt),
            ...Array.from({ length: 7 }, () => el("td", { text: "—" })),
            el("td", {}, sealBadges(alt)), el("td", { text: "—" })));
          body.append(el("tr", { class: "dyn-unsolved-detail" }, el("td", { colSpan: COLS },
            el("p", { class: "dyn-warn", text: `${alt.id}: ${info.label}. Motivo informado pelo motor: ${info.reason}` }),
            info.tips.length ? el("ul", { class: "dyn-tips" }, info.tips.map((t) => el("li", { text: t }))) : null)));
          return;
        }
        const ood = core.outOfDomain(alt);
        const facts = core.costFacts(alt);
        const open = expanded.has(alt.id);
        const toggle = el("button", { type: "button", class: "dyn-toggle", "aria-expanded": String(open), text: open ? "▾" : "▸" });
        const on = selection(ranked).alts.some((a) => a.id === alt.id);
        const showBox = el("input", { type: "checkbox", checked: shown.has(alt.id), "aria-label": `Mostrar ${alt.id} no mapa e nos gráficos` });
        showBox.addEventListener("change", () => { showBox.checked ? shown.add(alt.id) : shown.delete(alt.id); applySelection(ranked); });
        toggle.addEventListener("click", () => { open ? expanded.delete(alt.id) : expanded.add(alt.id); drawTable(ranked); });
        const choose = el("button", { type: "button", class: "dyn-select", "aria-pressed": String(on), title: "Mostrar só esta alternativa no mapa e nas curvas (a caixa soma outras)", text: `${alt.id} · ${alt.name}` });
        const row = el("tr", { class: on ? "is-selected" : "", "data-alt": alt.id },
          el("td", {}, toggle), el("td", {}, showBox),
          el("td", {}, el("i", { class: "dyn-swatch", style: `background:${core.altColor(alt.id)}` }), choose),
          el("td", { class: "dyn-modal", text: modalCounts(alt) }),
          scopeCell(alt),
          el("td", { class: alt.status === "optimal" ? "dyn-status" : "dyn-status is-warn", text: core.STATUS_LABELS[alt.status] || alt.status }),
          ...solverCells(alt),
          el("td", { class: "dyn-main-col", text: core.lcotOf(alt) === null ? "—" : `${o.currency ?? ""} ${number(core.lcotOf(alt), 2)}/t`.trim() }),
          el("td", { text: number(alt.level1.delivered_kt_per_year, 1) }),
          el("td", { class: "dyn-minor", text: money(o.total).trim() }),
          el("td", { class: "dyn-minor", text: facts.currencyYear }),
          el("td", { class: "dyn-minor", text: facts.kind }),
          el("td", { class: "dyn-minor", text: number(facts.trunkKm, 0) }),
          el("td", { class: "dyn-minor", text: number(facts.branchKm, 0) }),
          el("td", {}, sealBadges(alt)),
          el("td", {}, ood.length ? el("span", { class: "dyn-flag", title: ood.join("\n"), text: `fora do domínio (${ood.length})` }) : "—"));
        // the whole row selects it alone; its own controls keep their meaning
        row.addEventListener("click", (event) => {
          if (event?.target?.closest?.("input, .dyn-toggle")) return;
          shown = new Set([alt.id]);
          applySelection(ranked);
        });
        body.append(row);
        if (info) {
          body.append(el("tr", { class: "dyn-unsolved-detail" }, el("td", { colSpan: COLS },
            el("p", { class: "dyn-warn", text: `${alt.id}: ${info.label}. ${info.reason}` }),
            info.tips.length ? el("ul", { class: "dyn-tips" }, info.tips.map((t) => el("li", { text: t }))) : null)));
        }
        if (open) body.append(el("tr", {}, el("td", { colSpan: COLS }, level2(alt, on), ood.map((w) => el("p", { class: "dyn-warn", text: w })))));
      }
    };

    function renderResults() {
      const result = run.result;
      const ranked = core.rank(result, values.sort_by);
      const missing = core.notIncluded(result);
      const box = $("not-included");
      box.replaceChildren(...missing.map((w) => el("p", { class: "dyn-warn", text: w })));
      if (result.portal_notice) box.append(el("p", { class: "dyn-hint", text: result.portal_notice }));
      const omitted = Object.entries(result.omitted_configurations || {});
      if (omitted.length) box.append(el("p", { class: "dyn-hint", text: "Configurações omitidas: " + omitted.map(([k, v]) => `${k} (${v})`).join("; ") }));
      // each part on its own: a failure in one never blanks the page, it says what failed
      const failures = [];
      const part = (name, fn) => { try { fn(); } catch (error) { failures.push(`${name}: ${error.message}`); } };
      part("resumo", () => {
        const block = window.ModelarSummary.render(window.ModelarSummary.dynamicRows(ranked, core));
        $("summary").replaceChildren(...(block ? [block] : []));
      });
      part("tabela", () => drawTable(ranked));
      part("mapa", () => drawMap(ranked));
      part("gráfico", () => drawChart(ranked));
      part("curva por distância", () => drawDistance(ranked));
      part("curva por usina", () => drawCurve(ranked));
      part("destaque no mapa", drawFocus);
      part("modais não habilitados", () => {
        const off = Object.entries(contractModes).filter(([, m]) => m && m.enabled === false && m.note).map(([k, m]) => `${core.modalLabel(k)}: ${m.note}`);
        if (off.length) box.append(el("p", { class: "dyn-hint", text: "Modais não habilitados neste piloto: " + off.join(" | ") }));
      });
      if (failures.length) box.append(el("p", { class: "dyn-warn", role: "alert", text: `Parte do resultado não pôde ser exibida (${failures.join("; ")}). Os demais dados continuam disponíveis.` }));
      $("export").hidden = false;
    }

    /* ---------- saved runs ---------- */
    const recordNow = (name) => ({
      id: window.ModelarStore.newId(), name, created: new Date().toISOString(), pilot_id: pilot.id,
      request: run.request, values: run.values, result: run.result,
    });

    const loadRecord = (record) => {
      values = { ...core.defaultValues(controls), ...JSON.parse(JSON.stringify(record.values)) };
      inputs.forEach((entry, id) => { entry.sync(); refreshBadge(controls.find((c) => c.id === id)); });
      run = { request: record.request, fingerprint: core.fingerprint(record.request), result: record.result, values: record.values, timings: {} };
      focus = null;
      shown = new Set();
      hidden = new Set();
      renderResults();
      updateStale();
      setState(`Execução salva “${record.name}” carregada.`, "ok");
    };

    const renderSaved = async () => {
      const box = $("saved");
      if (!store) { box.textContent = "Este navegador não oferece IndexedDB: salvar e comparar indisponíveis."; return; }
      let records = [];
      try { records = await store.list(pilot.id); } catch (error) { box.textContent = `IndexedDB indisponível (${error.message}).`; return; }
      if (!live()) return;
      const list = el("ul", { class: "dyn-saved" }, records.map((r) => {
        const check = el("input", { type: "checkbox", checked: compareSel.has(r.id), "aria-label": `Comparar ${r.name}` });
        check.addEventListener("change", () => { check.checked ? compareSel.add(r.id) : compareSel.delete(r.id); });
        const act = (label, fn) => { const b = el("button", { type: "button", text: label }); b.addEventListener("click", fn); return b; };
        return el("li", {}, check, el("span", { text: ` ${r.name} · ${r.request.preset} · ${r.created.slice(0, 16).replace("T", " ")} ` }),
          act("Carregar", () => loadRecord(r)),
          act("Duplicar", async () => { await store.put({ ...r, id: window.ModelarStore.newId(), name: `${r.name} (cópia)`, created: new Date().toISOString() }); renderSaved(); }),
          act("Excluir", async () => { await store.remove(r.id); compareSel.delete(r.id); renderSaved(); }));
      }));
      const compare = el("button", { type: "button", text: "Comparar selecionadas" });
      const out = el("div", { class: "dyn-compare" });
      compare.addEventListener("click", async () => {
        const chosen = records.filter((r) => compareSel.has(r.id));
        if (chosen.length !== 2) { out.textContent = "Marque exatamente duas execuções."; return; }
        const diff = core.compareRuns(chosen[0], chosen[1]);
        out.replaceChildren(
          el("p", { class: diff.comparable_basis ? "dyn-hint" : "dyn-warn", text: diff.comparable_basis ? `A = ${chosen[0].name}; B = ${chosen[1].name}. Objetivo anual.` : "Moeda ou ano-base diferentes: diferença não calculada." }),
          el("table", { class: "modelar-table" }, el("thead", {}, el("tr", {}, ["Alternativa", "A", "B", "B − A", "%"].map((h) => el("th", { text: h })))),
            el("tbody", {}, diff.rows.map((r) => el("tr", {}, [r.id, money(r.a), money(r.b), money(r.delta), r.delta_pct === null ? "—" : number(r.delta_pct, 1)].map((v) => el("td", { text: v })))))));
      });
      box.replaceChildren(records.length ? list : el("p", { class: "dyn-hint", text: "Nenhuma execução salva neste navegador." }), compare, out);
    };

    const wire = () => {
      $("calc").addEventListener("click", calculate);
      $("toggle-panel").addEventListener("click", () => {
        const hide = !$("layout").classList.contains("is-panel-hidden");
        $("layout").classList.toggle("is-panel-hidden", hide);
        $("toggle-panel").setAttribute("aria-expanded", String(!hide));
        $("toggle-panel").textContent = hide ? "Mostrar parâmetros" : "Ocultar parâmetros";
        setTimeout(() => map.invalidateSize(), 0);
      });
      root.querySelectorAll('input[name="dyn-chart-metric"]').forEach((radio) => radio.addEventListener("change", () => {
        if (!radio.checked) return;
        chartMetric = radio.value;
        if (!run) return;
        const ranked = core.rank(run.result, values.sort_by);
        drawChart(ranked);
        drawDistance(ranked);
        drawCurve(ranked);
      }));
      $("reset").addEventListener("click", () => {
        values = core.defaultValues(controls);
        inputs.forEach((entry, id) => { entry.sync(); refreshBadge(controls.find((c) => c.id === id)); });
        updateStale(); // back to "no configuration marked": nothing is calculated until Calcular
      });
      $("save").addEventListener("click", async () => {
        if (!run || !store) return;
        const name = $("save-name").value.trim() || `${pilot.id} ${run.request.preset} ${new Date().toLocaleString("pt-BR")}`;
        try { await store.put(recordNow(name)); $("save-name").value = ""; renderSaved(); } catch (error) { setState(`Não foi possível salvar: ${error.message}`, "error"); }
      });
      $("csv").addEventListener("click", () => run && download(`geoinfra-${pilot.id}-${run.request.preset}.csv`, "text/csv", core.toCsv(recordNow("export"))));
      $("json").addEventListener("click", () => run && download(`geoinfra-${pilot.id}-${run.request.preset}.json`, "application/json", core.toExportJson(recordNow("export"), controls)));
    };

    const start = async () => {
      const [contract, costParams] = await Promise.all([
        load(`../../modelar/engine/pilots/${pilot.id}.json`),
        load("../../modelar/engine/cost-parameters.json"),
      ]);
      if (!live()) return;
      ({ controls, notIncluded } = core.buildControls(contract, costParams));
      contractModes = contract.modes || {};
      trunkIds = core.referenceIds(contract);
      destinationName = contract.destinations?.[0]?.node_id ?? destinationName;
      // Fixed notice of the pilot (portal_engine.notice): shown before and after any run.
      const fixedNotice = contract.portal_engine && contract.portal_engine.notice;
      if (fixedNotice && $("notice")) { $("notice").textContent = String(fixedNotice).replace(/\s+/g, " ").trim(); $("notice").hidden = false; }
      presets = (contract.criteria_presets || []).map((p) => ({ ...p, rules: p.rules || {} }));
      const contextSpecs = (contract.portal && contract.portal.context_layers) || [];
      if (contextSpecs.length) {
        contextMap = window.ModelarContext.create({
          map, specs: contextSpecs, links: contract.portal.trunk_links, load, live,
          controlEl: $("context-layers"), legendEl: $("legend-context"),
          onError: (error) => { if (!(error instanceof StaleSelection) && live()) setState(`Aviso: uma camada de contexto não carregou (${error.message}). As demais continuam no mapa.`, "warn"); },
        });
        contextMap.update(contextState);
      }
      // Names and positions of the plants behind each source node (cost curve and map highlight).
      const plantSpec = contextSpecs.find((s) => s.id_field && s.node_map);
      if (plantSpec) {
        Promise.all([load(plantSpec.file), load(plantSpec.node_map)]).then(([data, nodeMap]) => {
          if (!live()) return;
          plants = core.plantsByNode(data.features, nodeMap, plantSpec.id_field, plantSpec.label_field);
          if (!run) return;
          const ranked = core.rank(run.result, values.sort_by);
          drawDistance(ranked);
          drawCurve(ranked);
        }).catch(() => {}); // without them the curve shows the node ids; the context layer reports the failure
      }
      criteriaTable = presets.length ? await load(`../../modelar/engine/criteria/${pilot.id}.json`).catch(() => null) : null;
      if (!live()) return;
      values = saved && saved.dynamic ? { ...core.defaultValues(controls), ...saved.values } : core.defaultValues(controls);
      buildPanel();
      wire();
      renderSaved();
      if (saved && saved.dynamic && saved.run) { run = saved.run; renderResults(); }
      updateStale(); // a fresh load calculates nothing: it says to mark a configuration
    };
    start().catch((error) => {
      if (error instanceof StaleSelection) return;
      setState(`Aviso: o contrato do piloto não carregou (${error.message}). O mapa continua disponível; recarregue a página para tentar de novo.`, "warn");
    });

    return {
      state: () => ({ dynamic: true, values, run }),
      destroy: () => {
        alive = false;
        generation += 1;
        abort.abort(); // drops the pending engine call; its late answer is ignored
        stopWatching();
        if (contextMap) contextMap.destroy();
        window.GeoInfraMap.dispose(map);
      },
    };
  };
})();
