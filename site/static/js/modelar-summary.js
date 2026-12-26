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

  const api = { TIME_PARAMS, tripHours, duration, segments, odRows, dynamicRows, order, render };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarSummary = api;
})(typeof self !== "undefined" ? self : globalThis);
