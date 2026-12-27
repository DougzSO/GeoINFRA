// Plain-language results table shown first in the dynamic and origin-destination views: cost,
// travel time, distance and alerts, cheapest route on top. Costs come from the engine; only the
// travel time is computed here (ADR-0041).
(function (root) {
  "use strict";

  // Copy of data/assumptions/transport-time.json (sources there; a test checks they are equal).
  const TIME_PARAMS = {
    road: { speed_kmh: 65, loading_h: 1, unloading_h: 1, port_h: 0 },
    rail: { speed_kmh: 18, loading_h: 6, unloading_h: 12, port_h: 0 },
    ship: { speed_kmh: 27.78, loading_h: 15, unloading_h: 15, port_h: 2 },
  };
  const MODE_NAME = { pipeline: "Duto", road: "Caminhão", rail: "Trem", ship: "Navio", waterway: "Hidrovia" };
  const canonical = (mode) => (mode === "truck" ? "road" : mode);
  // Plain names of the pilot alternatives; the engine's own name stays in the technical table.
  const PLAIN_NAME = {
    a: "Um duto para cada usina",
    b: "Rede de dutos compartilhada",
    c: "Duto principal com ramais",
    d: "Melhor opção para cada usina",
    e: "Só caminhão",
  };

  const number = (v, d = 0) => (Number.isFinite(v) ? v.toLocaleString("pt-BR", { maximumFractionDigits: d, minimumFractionDigits: d }) : "—");
  const money = (v, cur) => {
    if (!Number.isFinite(v)) return "—";
    const [scaled, unit] = Math.abs(v) >= 1e9 ? [v / 1e9, " bi"] : Math.abs(v) >= 1e6 ? [v / 1e6, " mi"] : [v, ""];
    return `${cur ?? ""} ${number(scaled, unit ? 1 : 0)}${unit}`.trim();
  };

  // One way: loading + distance / speed + port time + unloading. Null for a mode without parameters.
  function tripHours(mode, km) {
    const p = TIME_PARAMS[canonical(mode)];
    return p && Number.isFinite(km) && km >= 0 ? km / p.speed_kmh + p.loading_h + p.port_h + p.unloading_h : null;
  }

  const duration = (h) => (h === null ? "—" : h < 48 ? `${number(h, h < 10 ? 1 : 0)} h` : `${number(h / 24, 1)} dias`);

  // Consecutive legs of one mode are one trip segment (one loading and one unloading).
  function segments(legs) {
    const out = [];
    legs.forEach((leg) => {
      const mode = canonical(leg.mode);
      const last = out[out.length - 1];
      if (last && last.mode === mode) last.km += leg.km;
      else out.push({ mode, km: leg.km });
    });
    return out;
  }

  /* Origin-destination: one chain per alternative, so segment times add up. A pipeline segment is
   * continuous flow and has no trip time; `hours` is then the vehicle part only. */
  function odRows(alternatives) {
    return alternatives.map((a) => {
      const p = a.price;
      const segs = segments(a.legs);
      const moving = segs.filter((s) => s.mode !== "pipeline");
      const times = moving.map((s) => tripHours(s.mode, s.km));
      const hours = moving.length && times.every((t) => t !== null) ? times.reduce((x, y) => x + y, 0) : null;
      const piped = segs.length > moving.length;
      return {
        id: a.id,
        name: segs.map((s) => MODE_NAME[s.mode] || s.mode).join(" → "),
        distance: `${number(p.km_total)} km`,
        distanceNote: segs.length > 1 ? segs.map((s) => `${MODE_NAME[s.mode] || s.mode} ${number(s.km)}`).join(" + ") : "",
        hours: piped ? null : hours,
        time: piped ? (hours === null ? "Fluxo contínuo" : `${duration(hours)} + duto`) : duration(hours),
        timeNote: piped ? (hours === null ? "o CO₂ escoa sem viagens" : "veículos; o duto é contínuo") : "por carga, só ida",
        perT: Number.isFinite(p.lcot) ? p.lcot : null,
        annual: p.annual_total,
        capex: p.capex,
        currency: p.currency,
        delivered_kt: null,
        alerts: p.out_of_domain ? ["fora da faixa validada pela fonte de custo"] : [],
      };
    });
  }

  /* SP/ES dynamic view: an alternative serves many plants. Distance and time are the average of the
   * plants, weighted by tonnes, per mode (from the engine's level 2). */
  function dynamicRows(alternatives, core) {
    return alternatives.filter(core.hasSolution).map((a) => {
      const l1 = a.level1;
      const o = l1.objective || {};
      const modes = core.modalSummary(a).map((m) => ({ ...m, mode: canonical(m.mode), hours: tripHours(m.mode, m.meanKm) }));
      const moving = modes.filter((m) => m.mode !== "pipeline");
      const alerts = [];
      if (core.outOfDomain(a).length) alerts.push("fora da faixa validada pela fonte de custo");
      if (a.status !== "optimal") alerts.push("solução não comprovada como ótima");
      if (o.shortfall_penalty_cost > 0) alerts.push("inclui multa por CO₂ não entregue");
      const label = (m) => MODE_NAME[m.mode] || m.label;
      return {
        id: a.id,
        name: PLAIN_NAME[a.id] || a.name,
        how: modes.map((m) => `${label(m)} (${number(m.plants)} ${m.plants === 1 ? "usina" : "usinas"})`).join(" + "),
        distance: modes.map((m) => (m.meanKm === null ? "—" : `${modes.length > 1 ? `${label(m)} ` : ""}${number(m.meanKm)} km`)).join(" · ") || "—",
        distanceNote: l1.pipeline_km > 0 ? `rede de duto: ${number(l1.pipeline_km)} km` : "média por usina",
        hours: moving.length === 1 && modes.length === 1 ? moving[0].hours : null,
        time: moving.length ? moving.map((m) => `${modes.length > 1 ? `${label(m)} ` : ""}${duration(m.hours)}`).join(" · ") + (moving.length < modes.length ? " + duto" : "") : modes.length ? "Fluxo contínuo" : "—",
        timeNote: moving.length ? "média por carga, só ida" : "o CO₂ escoa sem viagens",
        perT: core.lcotOf(a),
        annual: o.total,
        capex: null,
        currency: o.currency,
        delivered_kt: l1.delivered_kt_per_year,
        alerts,
      };
    });
  }

  /* Cheapest per tonne first; `cheapest` and `fastest` name the rows to highlight. */
  function order(rows) {
    const sorted = [...rows].sort((a, b) => (a.perT ?? Infinity) - (b.perT ?? Infinity));
    const timed = sorted.filter((r) => r.hours !== null);
    const fastest = timed.length > 1 ? timed.reduce((x, y) => (y.hours < x.hours ? y : x)) : null;
    return { rows: sorted, cheapest: sorted.find((r) => r.perT !== null) || null, fastest };
  }

  const node = (tag, className, text, ...children) => {
    const n = document.createElement(tag);
    if (className) n.className = className;
    if (text) n.textContent = text;
    if (children.length) n.append(...children);
    return n;
  };
  const cell = (main, sub, className) => node("td", className, "", node("strong", "", main), ...(sub ? [node("small", "", sub)] : []));

  /* The summary block, or null when there is no route to show. */
  function render(input) {
    const { rows, cheapest, fastest } = order(input);
    if (!rows.length) return null;
    const withKt = rows.some((r) => r.delivered_kt !== null);
    const withCapex = rows.some((r) => Number.isFinite(r.capex));
    const head = ["Posição", "Rota", "Distância", "Tempo de viagem", "Custo por tonelada", "Custo total por ano", ...(withCapex ? ["Investimento em duto"] : []), ...(withKt ? ["CO₂ entregue por ano"] : [])];
    const body = rows.map((r, i) => {
      const badges = [];
      if (r === cheapest) badges.push(node("span", "modelar-badge", "Menor custo"));
      if (r === fastest) badges.push(node("span", "modelar-badge is-time", "Menor tempo de viagem"));
      const route = node("td", "", "", node("strong", "", `${r.id} · ${r.name}`), ...(r.how ? [node("small", "", r.how)] : []), ...badges,
        ...r.alerts.map((t) => node("small", "modelar-alert", `⚠ ${t}`)));
      return node("tr", r === cheapest ? "is-best" : "", "",
        cell(`${i + 1}º`), route,
        cell(r.distance, r.distanceNote),
        cell(r.time, r.timeNote),
        cell(r.perT === null ? "—" : `${r.currency ?? ""} ${number(r.perT, 2)}`.trim(), "", "modelar-key-number"),
        cell(money(r.annual, r.currency)),
        ...(withCapex ? [cell(Number.isFinite(r.capex) ? money(r.capex, r.currency) : "—", Number.isFinite(r.capex) ? "gasto único" : "sem duto ou tarifa")] : []),
        ...(withKt ? [cell(r.delivered_kt === null ? "—" : `${number(r.delivered_kt)} mil t`)] : []));
    });
    const verdict = cheapest ? `Menor custo: ${cheapest.id} · ${cheapest.name}, ${cheapest.currency ?? ""} ${number(cheapest.perT, 2)} por tonelada de CO₂ (${money(cheapest.annual, cheapest.currency)} por ano).${cheapest.alerts.length ? ` Atenção: ${cheapest.alerts.join("; ")}.` : ""}` : "Sem custo calculado.";
    return node("section", "modelar-summary", "",
      node("h3", "", "Resumo das rotas"),
      node("p", "modelar-verdict", verdict),
      node("div", "modelar-table-wrap", "", node("table", "modelar-table modelar-summary-table", "",
        node("thead", "", "", node("tr", "", "", ...head.map((h) => node("th", "", h)))),
        node("tbody", "", "", ...body))),
      node("p", "dyn-hint", "Triagem, não é rota aprovada. Os custos de cada modal incluem itens diferentes; o 1º lugar não prova que a rota é a melhor. Custo sem captura."),
      node("p", "dyn-hint", "Tempo estimado, só ida: carga + percurso + descarga (caminhão 65 km/h e 1 h + 1 h; trem 18 km/h e 6 h + 12 h; navio 27,8 km/h, 15 h + 15 h e 2 h de porto). Valores de estudos europeus (Ashkavand et al., 2025; Sievert et al., 2024), aplicados ao Brasil como hipótese. Sem filas, paradas nem retorno vazio."));
  }

  /* ---------- origin-destination: routes side by side ---------- */
  const PART_NAME = { transport: "transporte", liquefaction: "liquefação", transfer: "transbordo" };

  // Cost per tonne split into the chain items the engine adds once and the rest (the legs).
  function costParts(price) {
    const chain = price.chain_items || {};
    const perT = (key) => (chain[key] ? (chain[key].annual_total * price.lcot) / price.annual_total : 0);
    const liquefaction = perT("liquefaction"), transfer = perT("transfer");
    return { transport: price.lcot - liquefaction - transfer, liquefaction, transfer };
  }

  // Smallest and largest of the values, or null when the source gives a single value.
  function spread(values) {
    const v = values.filter(Number.isFinite);
    if (!v.length) return null;
    const lo = Math.min(...v), hi = Math.max(...v);
    return hi - lo > 0.005 ? [lo, hi] : null;
  }

  const perTonne = (v, cur) => `${cur ?? ""} ${number(v, 2)}`.trim();

  const overlaps = (x, y) => Boolean(x.range) && y.perT >= x.range[0] && y.perT <= x.range[1];

  // Why the cheapest route is the cheapest: the gap to the second one, part by part.
  function why(items, cur) {
    const [a, b] = [...items].sort((x, y) => x.perT - y.perT);
    if (!a) return null;
    if (!b) return `${a.name} é a única rota possível com os modais e limites escolhidos.`;
    const gap = b.perT - a.perT;
    const deltas = Object.keys(PART_NAME).map((k) => [PART_NAME[k], b.parts[k] - a.parts[k]]);
    const listed = (sign) => deltas.filter(([, d]) => d * sign >= 0.005).sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]))
      .map(([name, d]) => `${name} ${perTonne(Math.abs(d), cur)}`).join(", ");
    const more = listed(1), less = listed(-1);
    return `${a.name} custa ${perTonne(a.perT, cur)} por tonelada, ${perTonne(gap, cur)} (${number((100 * gap) / b.perT)}%) a menos que ${b.name}.`
      + (more ? ` A segunda rota paga a mais em: ${more}.` : "")
      + (less ? ` Em compensação, ela paga menos em: ${less}.` : "")
      + (overlaps(a, b) || overlaps(b, a) ? " A faixa de custo do duto alcança o valor da outra rota: a ordem pode mudar." : "");
  }

  /* Smallest flow (kt/yr) from which the pipeline is not dearer than the best other route, for the
   * fixed routes. `evaluate(kt)` resolves to { pipe, other } in cost per tonne. A log grid finds the
   * last crossing, bisection narrows it. */
  async function breakEvenFlow(evaluate, { min = 50, max = 20000, steps = 13, refine = 8 } = {}) {
    const grid = Array.from({ length: steps }, (_, i) => min * (max / min) ** (i / (steps - 1)));
    const wins = [];
    for (const kt of grid) {
      const { pipe, other } = await evaluate(kt);
      wins.push(pipe <= other);
    }
    const lastLoss = wins.lastIndexOf(false);
    if (lastLoss === -1) return { kt: null, always: true, never: false, min, max };
    if (lastLoss === steps - 1) return { kt: null, always: false, never: true, min, max };
    let lo = grid[lastLoss], hi = grid[lastLoss + 1];
    for (let i = 0; i < refine; i += 1) {
      const mid = Math.sqrt(lo * hi);
      const { pipe, other } = await evaluate(mid);
      if (pipe <= other) hi = mid; else lo = mid;
    }
    return { kt: hi, always: false, never: false, min, max };
  }

  const roundKt = (kt) => (kt >= 1000 ? Math.round(kt / 100) * 100 : Math.round(kt / 10) * 10);

  // One or two sentences on the volume from which a pipeline pays off.
  function breakEvenText(be, flow) {
    if (!be) return null;
    const rival = be.rival;
    const one = (r) => (r.always ? `já é mais barato a ${number(r.min)} mil t/ano` : r.never ? `não fica mais barato até ${number(r.max)} mil t/ano` : `passa a ser mais barato a partir de cerca de ${number(roundKt(r.kt))} mil t/ano`);
    let text = `O duto ${one(be.central)}, comparado a ${rival}. Sua vazão: ${number(flow)} mil t/ano.`;
    if (be.low && be.high) {
      const kts = [be.low, be.central, be.high];
      if (kts.every((r) => r.kt !== null)) {
        const [lo, hi] = [Math.min(...kts.map((r) => r.kt)), Math.max(...kts.map((r) => r.kt))];
        if (roundKt(lo) !== roundKt(hi)) text += ` Com o custo do duto nas variantes baixa e alta, esse volume fica entre ${number(roundKt(lo))} e ${number(roundKt(hi))} mil t/ano.`;
      } else if (new Set(kts.map((r) => `${r.always}|${r.never}|${r.kt === null}`)).size > 1) {
        text += " Com o custo do duto nas variantes baixa ou alta, essa conclusão muda.";
      }
    }
    return text;
  }

  /* The side-by-side block of the origin-destination view: one column per route, cheapest first. */
  function renderCompare({ alternatives, ranges = {}, breakEven = null, flow = null }) {
    if (!alternatives.length) return null;
    const byId = new Map(alternatives.map((a) => [a.id, a]));
    const { rows, cheapest, fastest } = order(odRows(alternatives));
    const items = rows.map((r) => ({ name: r.name, perT: r.perT, parts: costParts(byId.get(r.id).price), range: ranges[r.id] }));
    const head = [node("th", "", "")];
    rows.forEach((r, i) => {
      const th = node("th", r === cheapest ? "is-best" : "", "", node("strong", "", `${i + 1}º · ${r.name}`), node("small", "", r.id));
      if (r === cheapest) th.append(node("span", "modelar-badge", "Menor custo"));
      if (r === fastest) th.append(node("span", "modelar-badge is-time", "Menor tempo de viagem"));
      r.alerts.forEach((t) => th.append(node("small", "modelar-alert", `⚠ ${t}`)));
      head.push(th);
    });
    const line = (label, make, className) => node("tr", "", "", node("th", "", label),
      ...rows.map((r, i) => {
        const [main, sub] = make(r, items[i]);
        return cell(main, sub, [className, r === cheapest ? "is-best" : ""].filter(Boolean).join(" "));
      }));
    const body = [
      line("Custo por tonelada", (r) => [perTonne(r.perT, r.currency), ranges[r.id] ? `faixa ${number(ranges[r.id][0], 2)} a ${number(ranges[r.id][1], 2)}` : "a fonte não dá faixa"], "modelar-key-number"),
      line("Custo total por ano", (r) => [money(r.annual, r.currency)]),
      line("Do que é feito (por t)", (r, item) => [`Transporte ${number(item.parts.transport, 2)}`,
        [["liquefaction", "liquefação"], ["transfer", "transbordo"]].filter(([k]) => item.parts[k] > 0.005).map(([k, n]) => `${n} ${number(item.parts[k], 2)}`).join(" + ")]),
      line("Distância", (r) => [r.distance, r.distanceNote]),
      line("Tempo de viagem", (r) => [r.time, r.timeNote]),
      line("Investimento em duto", (r) => (Number.isFinite(r.capex) ? [money(r.capex, r.currency), "gasto único"] : ["—", "sem duto"])),
    ];
    const verdict = `Menor custo: ${cheapest.name}, ${perTonne(cheapest.perT, cheapest.currency)} por tonelada de CO₂ (${money(cheapest.annual, cheapest.currency)} por ano).${cheapest.alerts.length ? ` Atenção: ${cheapest.alerts.join("; ")}.` : ""}`;
    const section = node("section", "modelar-summary", "",
      node("h3", "", "Comparação das rotas"),
      node("p", "modelar-verdict", verdict),
      node("p", "modelar-why", `Por que esta rota: ${why(items, cheapest.currency)}`));
    const volume = breakEvenText(breakEven, flow);
    if (volume) section.append(node("p", "modelar-breakeven", `Quando o duto compensa: ${volume}`));
    section.append(
      node("div", "modelar-table-wrap", "", node("table", "modelar-table modelar-summary-table modelar-compare-table", "",
        node("thead", "", "", node("tr", "", "", ...head)), node("tbody", "", "", ...body))),
      node("p", "dyn-hint", "Triagem, não é rota aprovada. Os custos de cada modal incluem itens diferentes; o 1º lugar não prova que a rota é a melhor. Custo sem captura. A faixa do custo vem só das variantes baixa e alta do duto; o volume de equilíbrio mantém os mesmos traçados."),
      node("p", "dyn-hint", "Tempo estimado, só ida: carga + percurso + descarga (caminhão 65 km/h e 1 h + 1 h; trem 18 km/h e 6 h + 12 h; navio 27,8 km/h, 15 h + 15 h e 2 h de porto). Valores de estudos europeus (Ashkavand et al., 2025; Sievert et al., 2024), aplicados ao Brasil como hipótese. Sem filas, paradas nem retorno vazio."));
    return section;
  }

  const api = { TIME_PARAMS, tripHours, duration, segments, odRows, dynamicRows, order, render, costParts, spread, why, breakEvenFlow, breakEvenText, renderCompare };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarSummary = api;
})(typeof self !== "undefined" ? self : globalThis);
