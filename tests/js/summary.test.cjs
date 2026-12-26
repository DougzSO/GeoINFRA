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
