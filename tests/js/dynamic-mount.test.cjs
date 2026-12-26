// Mounts the dynamic view (modelar-dynamic.js) against a recording DOM, with the real contracts and
// context files: a fresh load calculates nothing, and Calcular needs a marked configuration.
// Leaflet is a universal stub here (its drawing is covered by context-map.test.cjs).
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "../..");
const DATA = path.join(ROOT, "site/static/data/modelar");
const readJson = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const NO_CONFIG = "Marque uma ou mais configurações e clique em Calcular.";

class Fake {
  constructor(tag) {
    Object.assign(this, { tagName: tag, children: [], dataset: {}, style: {}, handlers: {}, attrs: {}, textContent: "" });
    this.classList = { toggle() {}, contains: () => false, add() {}, remove() {} };
  }
  append(...c) { this.children.push(...c); }
  replaceChildren(...c) { this.children = c; }
  setAttribute(k, v) { this.attrs[k] = v; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(type, fn) { (this.handlers[type] ??= []).push(fn); }
  querySelector(selector) { return ((this.found ??= {})[selector] ??= new Fake("div")); }
  querySelectorAll() { return []; }
  fire(type, event) { return Promise.all((this.handlers[type] || []).map((fn) => fn(event))); }
}
const walk = (node, found = []) => {
  if (node instanceof Fake) { found.push(node); node.children.forEach((c) => walk(c, found)); }
  return found;
};

// any call, property or constructor of the Leaflet stand-in answers with itself
const stub = new Proxy(function stubbed() {}, { get: (_t, key) => (key === "then" ? undefined : stub), apply: () => stub, set: () => true });

const mount = async (pilotId, result, leaflet = stub) => {
  const nodes = {};
  const radios = ["lcot", "annual"].map((value) => Object.assign(new Fake("input"), { value, checked: value === "lcot" }));
  const root = {
    radios,
    querySelector: (selector) => nodes[selector.match(/data-dyn="([^"]+)"/)[1]] ??= new Fake("div"),
    querySelectorAll: () => radios,
  };
  const runs = [];
  class StaleSelection extends Error {}
  const core = require("../../site/static/js/modelar-dynamic-core.js");
  Object.assign(global, {
    window: global,
    document: { createElement: (tag) => new Fake(tag), createElementNS: (_ns, tag) => new Fake(tag), body: new Fake("body") },
    L: leaflet,
  });
  global.GeoInfraPilots = { StaleSelection };
  global.GeoInfraMap = { observe: () => () => {}, dispose: () => {} };
  global.ModelarDynamicCore = core;
  global.ModelarSummary = require("../../site/static/js/modelar-summary.js");
  global.ModelarContext = require("../../site/static/js/modelar-context.js");
  global.ModelarEngine = { run: async (...args) => { runs.push(args); if (!result) throw new Error("engine stub"); return { result, timings: {} }; } };
  delete require.cache[require.resolve("../../site/static/js/modelar-dynamic.js")];
  require("../../site/static/js/modelar-dynamic.js");
  const load = async (file) => readJson(file.startsWith("../../modelar/") ? path.join(ROOT, "site/static", file.slice(6)) : path.join(DATA, file));
  const view = global.GeoInfraViews.dynamic(root, { pilot: { id: pilotId, bounds: [[-25, -53], [-19, -44]], data: {} }, load, isCurrent: () => true }, null);
  for (let i = 0; i < 100 && !root.querySelector('[data-dyn="state"]').textContent.startsWith("Marque"); i += 1) await new Promise((r) => setTimeout(r, 20));
  const boxes = walk(nodes.panel).filter((n) => n.type === "checkbox" && n.dataset.letter);
  return { view, root, nodes, runs, boxes, state: () => nodes.state.textContent, calc: nodes.calc };
};

for (const pilotId of ["sp", "es"]) {
  test(`${pilotId}: a fresh load runs no engine call, marks no configuration and disables Calcular`, async () => {
    const m = await mount(pilotId);
    assert.deepStrictEqual(m.runs, []); // the engine is not even asked
    assert.strictEqual(m.state(), NO_CONFIG);
    assert.ok(m.boxes.length >= 2);
    assert.ok(m.boxes.every((b) => !b.checked)); // a to e (ES) or b to e (SP): all unmarked
    assert.strictEqual(m.calc.disabled, true);
    await m.calc.fire("click"); // a click on a disabled button must still do nothing
    assert.deepStrictEqual(m.runs, []);
    m.view.destroy();
  });

  test(`${pilotId}: marking a configuration enables Calcular, which then asks the engine for exactly that one`, async () => {
    const m = await mount(pilotId);
    const letter = m.boxes[0].dataset.letter;
    m.boxes[0].checked = true;
    await m.boxes[0].fire("change");
    assert.strictEqual(m.calc.disabled, false);
    await m.calc.fire("click");
    assert.strictEqual(m.runs.length, 1);
    assert.deepStrictEqual(m.runs[0][2].configs, [letter]);
    // unmarking it again disables Calcular and says why; the engine is not asked again
    m.boxes[0].checked = false;
    await m.boxes[0].fire("change");
    assert.strictEqual(m.calc.disabled, true);
    assert.strictEqual(m.state(), NO_CONFIG);
    await m.calc.fire("click");
    assert.strictEqual(m.runs.length, 1);
    m.view.destroy();
  });

  test(`${pilotId}: "Restaurar padrão" unmarks everything and calculates nothing`, async () => {
    const m = await mount(pilotId);
    m.boxes[0].checked = true;
    await m.boxes[0].fire("change");
    await m.nodes.reset.fire("click");
    assert.ok(m.boxes.every((b) => !b.checked));
    assert.strictEqual(m.calc.disabled, true);
    assert.strictEqual(m.runs.length, 0);
    assert.strictEqual(m.state(), NO_CONFIG);
    m.view.destroy();
  });
}

const source = (id, decision, kt, perT, km) => ({ source: id, decision, supply_kt: kt, cost_per_t: perT, total_cost: perT * kt * 1000, km });
const alternative = (id, total, sources) => ({ id, name: `alt ${id}`, status: "optimal", warnings: [],
  level1: { objective: { total, currency: "USD", base_year: 2024, network_cost: total, direct_leg_cost: 0, shortfall_penalty_cost: 0 }, cost_per_t: total / 1000, delivered_kt_per_year: sources.reduce((s, r) => s + r.supply_kt, 0) },
  level2: { sources },
  geojson: { type: "FeatureCollection", features: [{ type: "Feature", properties: { mode: "pipeline", km: 1, cost: 1 }, geometry: { type: "LineString", coordinates: [[-47, -22], [-48, -22]] } }] } });

test("selecting 1, 2 and 3 alternatives changes the map and both curves; legends hide a series", async () => {
  const result = { alternatives: [
    alternative("b", 3, [source("N1", "pipeline", 100, 30, 80)]),
    alternative("c", 2, [source("N2", "road", 70, 45, 150), source("N3", "pipeline", 10, 50, 20)]),
    alternative("e", 9, [source("N4", "road", 20, 60, 60)]),
  ] };
  // Leaflet stand-in that records the colour of every alternative drawn since the last clear
  let onMap = [];
  const record = (_data, options) => { if (options?.pane === "alternatives") onMap.push(options.style({ properties: {} }).color); return stub; };
  let groups = 0; // the first layer group of the view is the one of the alternatives
  const layerGroup = () => {
    const first = (groups += 1) === 1;
    const group = new Proxy({}, { get: (_t, key) => (key === "addTo" ? () => group : key === "clearLayers" ? () => { if (first) onMap = []; } : stub) });
    return group;
  };
  const leaflet = new Proxy(function () {}, { get: (_t, key) => (key === "geoJSON" ? record : key === "layerGroup" ? layerGroup : stub[key]) });
  const view = await mount("sp", result, leaflet);
  view.boxes[0].checked = true;
  await view.boxes[0].fire("change");
  await view.calc.fire("click");

  const nodes = () => view.nodes;
  const all = (name, test) => walk(nodes()[name]).filter(test);
  const altsOf = (list) => [...new Set(list.map((n) => n.attrs["data-alt"]))].sort();
  const curve = () => altsOf(all("chart-curve", (n) => n.attrs.class === "dyn-step"));
  const dots = () => altsOf(all("chart-distance", (n) => n.attrs.class === "dyn-point"));
  const check = async (id, on) => {
    const row = nodes().table.querySelector("tbody").children.find((tr) => tr.attrs["data-alt"] === id);
    const box = walk(row).find((n) => n.type === "checkbox");
    box.checked = on;
    await box.fire("change");
  };
  const shows = (ids) => {
    assert.strictEqual(onMap.length, ids.length);
    assert.strictEqual(new Set(onMap).size, ids.length); // one colour each
    assert.deepStrictEqual(curve(), ids);
    assert.deepStrictEqual(dots(), ids);
  };

  shows(["c"]); // nothing marked: the lowest LCOT, and the page says so
  assert.strictEqual(nodes()["selection-note"].hidden, false);
  assert.match(nodes()["selection-note"].textContent, /menor LCOT \(c\)/);
  await check("b", true);
  shows(["b"]);
  assert.strictEqual(nodes()["selection-note"].hidden, true);
  await check("c", true);
  shows(["b", "c"]);
  await check("e", true);
  shows(["b", "c", "e"]);

  // the chart legend hides and brings back one series; the map keeps it
  const key = () => all("chart-curve", (n) => n.tagName === "button" && n.attrs["data-alt"] === "c")[0];
  await key().fire("click");
  assert.deepStrictEqual(curve(), ["b", "e"]);
  assert.deepStrictEqual(dots(), ["b", "e"]);
  assert.strictEqual(key().attrs["aria-pressed"], "false");
  assert.strictEqual(onMap.length, 3);
  await key().fire("click");
  shows(["b", "c", "e"]);
  view.view.destroy();
});

test("the metric toggle changes both charts; the selected row drives the cost curve; a click marks the plant's row", async () => {
  const result = { alternatives: [
    alternative("b", 1, [source("N1", "pipeline", 100, 30, 80), source("N2", "road", 20, 45, 150)]),
    alternative("c", 2, [source("N3", "road", 70, 12, 60)]),
  ] };
  const m = await mount("sp", result);
  m.boxes[0].checked = true;
  await m.boxes[0].fire("change");
  await m.calc.fire("click");
  const curve = () => walk(m.nodes["chart-curve"]).filter((n) => n.tagName === "rect");
  const dots = () => walk(m.nodes["chart-distance"]).filter((n) => n.attrs.class === "dyn-point");
  const titles = () => [m.nodes["distance-title"].textContent, m.nodes["curve-title"].textContent];
  const widths = () => curve().reduce((s, n) => s + Number(n.attrs["data-kt"]), 0);
  assert.strictEqual(widths(), 120); // the delivered kt of the first alternative
  const before = { curve: curve().map((n) => n.attrs["data-value"]), dots: dots().map((n) => n.attrs["data-value"]), titles: titles() };
  const [lcot, annual] = m.root.radios;
  lcot.checked = false;
  annual.checked = true;
  await annual.fire("change");
  assert.notDeepStrictEqual(curve().map((n) => n.attrs["data-value"]), before.curve);
  assert.notDeepStrictEqual(dots().map((n) => n.attrs["data-value"]), before.dots);
  titles().forEach((t, i) => { assert.notStrictEqual(t, before.titles[i]); assert.match(t, /custo anual/i); });
  assert.strictEqual(widths(), 120);

  const body = () => m.nodes.table.querySelector("tbody");
  const row = (id) => body().children.find((tr) => walk(tr).some((n) => n.textContent === `${id} · alt ${id}`));
  await row("c").fire("click", { target: {} });
  assert.deepStrictEqual(curve().map((n) => n.attrs["data-source"]), ["N3"]);
  assert.strictEqual(row("c").className, "is-selected");
  await curve()[0].fire("click");
  const marked = walk(body()).filter((n) => n.className === "is-focus");
  assert.deepStrictEqual(marked.map((n) => n.attrs["data-source"]), ["N3"]);
  assert.strictEqual(curve()[0].attrs["aria-pressed"], "true");
  m.view.destroy();
});
