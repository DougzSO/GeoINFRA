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
  querySelector() { return new Fake("div"); }
  querySelectorAll() { return []; }
  fire(type) { return Promise.all((this.handlers[type] || []).map((fn) => fn())); }
}
const walk = (node, found = []) => {
  if (node instanceof Fake) { found.push(node); node.children.forEach((c) => walk(c, found)); }
  return found;
};

// any call, property or constructor of the Leaflet stand-in answers with itself
const stub = new Proxy(function stubbed() {}, { get: (_t, key) => (key === "then" ? undefined : stub), apply: () => stub, set: () => true });

const mount = async (pilotId) => {
  const nodes = {};
  const root = {
    querySelector: (selector) => nodes[selector.match(/data-dyn="([^"]+)"/)[1]] ??= new Fake("div"),
    querySelectorAll: () => [],
  };
  const runs = [];
  class StaleSelection extends Error {}
  const core = require("../../site/static/js/modelar-dynamic-core.js");
  Object.assign(global, {
    window: global,
    document: { createElement: (tag) => new Fake(tag), createElementNS: (_ns, tag) => new Fake(tag), body: new Fake("body") },
    L: stub,
  });
  global.GeoInfraPilots = { StaleSelection };
  global.GeoInfraMap = { observe: () => () => {}, dispose: () => {} };
  global.ModelarDynamicCore = core;
  global.ModelarContext = require("../../site/static/js/modelar-context.js");
  global.ModelarEngine = { run: async (...args) => { runs.push(args); throw new Error("engine stub"); } };
  delete require.cache[require.resolve("../../site/static/js/modelar-dynamic.js")];
  require("../../site/static/js/modelar-dynamic.js");
  const load = async (file) => readJson(file.startsWith("../../modelar/") ? path.join(ROOT, "site/static", file.slice(6)) : path.join(DATA, file));
  const view = global.GeoInfraViews.dynamic(root, { pilot: { id: pilotId, bounds: [[-25, -53], [-19, -44]], data: {} }, load, isCurrent: () => true }, null);
  for (let i = 0; i < 100 && !root.querySelector('[data-dyn="state"]').textContent.startsWith("Marque"); i += 1) await new Promise((r) => setTimeout(r, 20));
  const boxes = walk(nodes.panel).filter((n) => n.type === "checkbox" && n.dataset.letter);
  return { view, nodes, runs, boxes, state: () => nodes.state.textContent, calc: nodes.calc };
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
