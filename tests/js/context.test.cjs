// Context layers of the dynamic map: fading, exclusion by the run, highlights, popups, ring sums.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "../..");
const ctx = require("../../site/static/js/modelar-context.js");
const contract = JSON.parse(fs.readFileSync(path.join(ROOT, "site/static/modelar/engine/pilots/sp.json"), "utf8"));
const specs = contract.portal.context_layers;
const plants = specs.find((s) => s.id === "ctx_plants");

const row = (id, central, extra = {}) => ({ plant_id: id, name: id, supply_central_kt: central, supply_low_kt: central && central - 1, supply_high_kt: central && central + 1, dist_osbra_km: 10, dist_gasbol_km: 40, dist_replan_km: 90, __id: id, ...extra });
const state = (extra = {}) => ({ supplyCase: "central", selectedIds: null, trunks: [], alternatives: [], ...extra });

test("the compiled contract has the layers and the page script is loaded", () => {
  assert.ok(specs.length >= 9);
  const base = fs.readFileSync(path.join(ROOT, "site/layouts/_default/baseof.html"), "utf8");
  assert.ok(base.indexOf("modelar-context.js") !== -1 && base.indexOf("modelar-context.js") < base.indexOf("modelar-dynamic.js"));
});

test("a plant outside the criteria, without estimate or excluded by the run is faded, never dropped", () => {
  const rows = [row("A", 100), row("B", 50), row("C", null)];
  const s = state({ selectedIds: new Set(["A"]) });
  assert.deepStrictEqual(ctx.fadeReasons(plants, rows[0], s, new Set()), []);
  assert.deepStrictEqual(ctx.fadeReasons(plants, rows[1], s, new Set()), ["fora dos critérios de seleção"]);
  assert.match(ctx.fadeReasons(plants, rows[2], s, new Set())[0], /sem estimativa/);
  assert.match(ctx.fadeReasons(plants, rows[0], s, new Set(["A"]))[0], /excluída pelo cálculo/);
  assert.deepStrictEqual(ctx.fadeReasons(plants, rows[1], state(), new Set()), []); // no criteria: nothing faded
});

test("the run excludes a plant only if every shown alternative leaves its node out", () => {
  const alt = (...ids) => ({ level2: { sources: ids.map((source) => ({ source, decision: "excluded" })).concat([{ source: "N9", decision: "pipeline" }]) } });
  const nodes = { A: "N1", B: "N2", C: "N9" };
  assert.deepStrictEqual([...ctx.excludedIds([alt("N1", "N2"), alt("N1")], nodes)].sort(), ["A"]);
  assert.deepStrictEqual([...ctx.excludedIds([alt("N1", "N2")], nodes)].sort(), ["A", "B"]);
  assert.strictEqual(ctx.excludedIds([], nodes).size, 0);
  assert.strictEqual(ctx.excludedIds([{ level1: {} }], nodes).size, 0);
});

test("highlights are the largest non-faded plants of the chosen case", () => {
  const rows = [row("A", 10), row("B", 90), row("C", 50), row("D", 70)];
  const small = { ...plants, highlight_top: { count: 2, rank_by: "supply_{case}_kt" } };
  const s = state({ selectedIds: new Set(["A", "B", "C"]) });
  assert.deepStrictEqual(ctx.highlighted(small, rows, s, new Set()).map((r) => r.plant_id), ["B", "C"]);
  assert.deepStrictEqual(ctx.highlighted(small, rows, s, new Set(["B"])).map((r) => r.plant_id), ["C", "A"]);
  assert.deepStrictEqual(ctx.highlighted(small, rows, state({ supplyCase: "high" }), new Set()).map((r) => r.plant_id), ["B", "D"]);
});

test("the plant popup shows name, supply of the chosen case, class and distances", () => {
  const props = row("P1", 80, { evidence_class: "C", subsector: "Etanol", supply_low_kt: 70, quality_flags: "" });
  const rows = Object.fromEntries(ctx.popupRows(plants, props, "low"));
  assert.strictEqual(rows["Unidade"], "P1");
  assert.match(Object.keys(rows).find((k) => k.startsWith("Oferta")), /cenário low/);
  assert.strictEqual(rows[Object.keys(rows).find((k) => k.startsWith("Oferta"))], "70 kt CO₂/ano");
  assert.strictEqual(rows["Classe"], "C");
  assert.strictEqual(rows["Até OSBRA (linha reta)"], "10 km");
  assert.strictEqual(rows["Ressalvas"], "não informado");
});

test("the popup heading is not repeated as a row", () => {
  const { title, rows } = ctx.popupContent(plants, row("P1", 80, { evidence_class: "C" }), "central");
  assert.strictEqual(title, "P1");
  assert.ok(!rows.some(([label]) => label === "Unidade"));
  assert.ok(rows.some(([label]) => label === "Classe"));
  const duct = specs.find((s) => s.id === "ctx_corridors");
  const d = ctx.popupContent(duct, { corridor: "OSBRA", name: "X" }, "central");
  assert.strictEqual(d.title, "OSBRA");
  assert.ok(!d.rows.some(([label]) => label === "Duto"));
});

test("nearest trunk uses the criteria trunks, straight-line distance only", () => {
  const p = row("A", 1, { dist_osbra_km: 30, dist_gasbol_km: 20 });
  assert.strictEqual(ctx.nearestTrunk(p, ["OSBRA", "GASBOL"]), "GASBOL");
  assert.strictEqual(ctx.nearestTrunk(p, ["OSBRA"]), "OSBRA");
  assert.strictEqual(ctx.nearestTrunk({ ...p, dist_osbra_km: null }, ["OSBRA"]), null);
});

test("ring sums add the estimates of the plants inside the radius and the criteria", () => {
  const rings = specs.find((s) => s.id === "ctx_rings");
  const rows = [row("A", 100, { dist_replan_km: 50 }), row("B", 40, { dist_replan_km: 150 }), row("C", null, { dist_replan_km: 20 })];
  assert.strictEqual(ctx.ringSum(rings, rows, 100, state()), 100);
  assert.strictEqual(ctx.ringSum(rings, rows, 200, state()), 140);
  assert.strictEqual(ctx.ringSum(rings, rows, 200, state({ selectedIds: new Set(["B"]) })), 40);
});

test("radius grows with the square root of the supply of the chosen case", () => {
  assert.strictEqual(ctx.radiusOf(plants.style, row("A", 0), "central"), 3);
  assert.ok(ctx.radiusOf(plants.style, row("A", 100), "central") > ctx.radiusOf(plants.style, row("A", 25), "central"));
  assert.strictEqual(ctx.radiusOf(plants.style, row("A", null), "central"), 3);
});

test("the alternatives pane sits above every context pane", () => {
  const source = fs.readFileSync(path.join(ROOT, "site/static/js/modelar-dynamic.js"), "utf8");
  const above = Number(source.match(/createPane\("alternatives"\)\.style\.zIndex = (\d+)/)[1]);
  const highest = Math.max(...specs.map((s) => 300 + s.draw_order * 4));
  assert.ok(above > highest);
});
