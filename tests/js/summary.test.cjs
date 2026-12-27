// Plain-language summary table (modelar-summary.js): travel time, ordering and highlights.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "../..");
const summary = require("../../site/static/js/modelar-summary.js");
const core = require("../../site/static/js/modelar-dynamic-core.js");

test("time parameters equal the sourced file in data/assumptions", () => {
  const file = JSON.parse(fs.readFileSync(path.join(ROOT, "data/assumptions/transport-time.json"), "utf8"));
  for (const [mode, p] of Object.entries(summary.TIME_PARAMS)) {
    const { origin, source_ref: ref, ...values } = file.modes[mode];
    assert.deepStrictEqual(p, values);
    assert.ok(origin && file.sources[ref], mode);
  }
  assert.deepStrictEqual(Object.keys(file.modes), Object.keys(summary.TIME_PARAMS));
});

test("trip time is loading + distance / speed + port + unloading", () => {
  assert.strictEqual(summary.tripHours("road", 130), 4);
  assert.strictEqual(summary.tripHours("truck", 130), 4);
  assert.strictEqual(summary.tripHours("rail", 180), 28);
  assert.strictEqual(summary.tripHours("ship", 277.8), 42);
  assert.strictEqual(summary.tripHours("waterway", 10), null);
  assert.strictEqual(summary.duration(4), "4,0 h");
  assert.strictEqual(summary.duration(72), "3,0 dias");
});

const price = (lcot, over) => ({ price: { lcot, km_total: 310, annual_total: 2e6, capex: null, currency: "USD", out_of_domain: false }, ...over });

test("origin-destination: legs of one mode are one trip; a pipeline has no trip time", () => {
  const rows = summary.odRows([
    price(30, { id: "OD-2", legs: [{ mode: "road", km: 65 }, { mode: "rail", km: 90 }, { mode: "rail", km: 90 }, { mode: "road", km: 65 }] }),
    price(20, { id: "OD-1", legs: [{ mode: "pipeline", km: 310 }] }),
    price(40, { id: "OD-3", legs: [{ mode: "road", km: 650 }] }),
  ]);
  assert.strictEqual(rows[0].name, "Caminhão → Trem → Caminhão");
  assert.strictEqual(rows[0].hours, 3 + 28 + 3);
  assert.strictEqual(rows[1].time, "Fluxo contínuo");
  assert.strictEqual(rows[1].hours, null);
  const { rows: sorted, cheapest, fastest } = summary.order(rows);
  assert.deepStrictEqual(sorted.map((r) => r.id), ["OD-1", "OD-2", "OD-3"]);
  assert.strictEqual(cheapest.id, "OD-1");
  assert.strictEqual(fastest.id, "OD-3");
});

test("dynamic view: tonne-weighted distance per mode, unsolved alternatives left out", () => {
  const alt = {
    id: "e", name: "Só caminhão", status: "optimal",
    level1: { objective: { total: 5e6, currency: "USD" }, cost_per_t: 25, delivered_kt_per_year: 200 },
    level2: { sources: [{ decision: "road", supply_kt: 100, km: 65, total_cost: 1 }, { decision: "road", supply_kt: 100, km: 195, total_cost: 1 }] },
  };
  const rows = summary.dynamicRows([alt, { id: "b", status: "infeasible" }], core);
  assert.strictEqual(rows.length, 1);
  assert.strictEqual(rows[0].distance, "130 km");
  assert.strictEqual(rows[0].hours, 4);
  assert.strictEqual(rows[0].how, "Caminhão (2 usinas)");
});

test("wiring: the summary script loads before the views that use it", () => {
  const html = fs.readFileSync(path.join(ROOT, "site/layouts/_default/baseof.html"), "utf8");
  const at = (name) => html.indexOf(`"js/${name}"`);
  assert.ok(at("modelar-summary.js") !== -1 && at("modelar-summary.js") < at("modelar-dynamic.js") && at("modelar-summary.js") < at("modelar-od.js"));
});

test("the block says the cheapest route first and highlights its row", () => {
  const fake = (tag) => ({ tag, textContent: "", children: [], append(...c) { this.children.push(...c); } });
  global.document = { createElement: fake };
  const texts = (n) => [n.textContent, ...n.children.flatMap(texts)];
  const block = summary.render(summary.odRows([
    price(30, { id: "OD-2", legs: [{ mode: "road", km: 65 }] }),
    price(20, { id: "OD-1", legs: [{ mode: "pipeline", km: 310 }] }),
  ]));
  const all = texts(block);
  assert.ok(all.some((t) => t.startsWith("Menor custo: OD-1 · Duto, USD 20,00 por tonelada")));
  assert.ok(all.indexOf("OD-1 · Duto") < all.indexOf("OD-2 · Caminhão"));
  assert.strictEqual(summary.render([]), null);
  const outside = price(10, { id: "OD-9", legs: [{ mode: "ship", km: 500 }] });
  outside.price.out_of_domain = true;
  assert.ok(texts(summary.render(summary.odRows([outside]))).some((t) => t.startsWith("Menor custo") && t.includes("Atenção: fora da faixa")));
});

test("cost parts: chain items per tonne, the rest is transport", () => {
  const parts = summary.costParts({ lcot: 50, annual_total: 5e6, chain_items: { liquefaction: { annual_total: 6e5 }, transfer: { annual_total: 4e5 } } });
  assert.deepStrictEqual(parts, { transport: 40, liquefaction: 6, transfer: 4 });
  assert.deepStrictEqual(summary.spread([20, 18, 25]), [18, 25]);
  assert.strictEqual(summary.spread([20, 20, 20]), null);
});

test("why: the gap to the second route, split into what each one pays more", () => {
  const items = [
    { name: "Caminhão", perT: 50, parts: { transport: 44, liquefaction: 6, transfer: 0 } },
    { name: "Duto", perT: 40, parts: { transport: 40, liquefaction: 0, transfer: 0 } },
  ];
  const text = summary.why(items, "USD");
  assert.ok(text.startsWith("Duto custa USD 40,00 por tonelada, USD 10,00 (20%) a menos que Caminhão."), text);
  assert.ok(text.includes("liquefação USD 6,00") && text.includes("transporte USD 4,00") && !text.includes("paga a menos"), text);
  assert.ok(summary.why([items[1]], "USD").includes("única rota"));
  assert.ok(!text.includes("a ordem pode mudar"));
  assert.ok(summary.why([items[0], { ...items[1], range: [30, 60] }], "USD").includes("a ordem pode mudar"));
});

test("break-even flow: found by scan and bisection; always and never are told apart", async () => {
  const at = (kt0) => async (kt) => ({ pipe: (40 * kt0) / kt, other: 40 });
  const found = await summary.breakEvenFlow(at(800));
  assert.ok(Math.abs(found.kt - 800) < 2, String(found.kt));
  assert.strictEqual((await summary.breakEvenFlow(at(10))).always, true);
  assert.strictEqual((await summary.breakEvenFlow(at(1e6))).never, true);
  const text = summary.breakEvenText({ rival: "Caminhão", central: found, low: await summary.breakEvenFlow(at(500)), high: await summary.breakEvenFlow(at(1200)) }, 1000);
  assert.ok(text.includes("a partir de cerca de 800 mil t/ano") && text.includes("entre 500 e 1.200 mil t/ano"), text);
});

test("side by side: one column per route, cheapest first and highlighted", () => {
  const fake = (tag) => ({ tag, textContent: "", className: "", children: [], append(...c) { this.children.push(...c); } });
  global.document = { createElement: fake };
  const all = (n) => [n, ...n.children.flatMap(all)];
  const block = summary.renderCompare({
    alternatives: [
      price(30, { id: "OD-2", legs: [{ mode: "road", km: 65 }] }),
      price(20, { id: "OD-1", legs: [{ mode: "pipeline", km: 310 }] }),
    ],
    ranges: { "OD-1": [18, 25] }, flow: 1000,
  });
  const texts = all(block).map((n) => n.textContent);
  assert.ok(texts.indexOf("1º · Duto") < texts.indexOf("2º · Caminhão"));
  assert.ok(texts.includes("faixa 18,00 a 25,00") && texts.includes("a fonte não dá faixa"));
  assert.ok(texts.some((t) => t.startsWith("Por que esta rota: Duto custa")));
  assert.ok(!texts.some((t) => t.startsWith("Quando o duto compensa")));
  assert.strictEqual(summary.renderCompare({ alternatives: [] }), null);
});
