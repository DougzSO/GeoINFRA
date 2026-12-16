// The Leaflet part of the context layers, against a recording stand-in for Leaflet and the DOM:
// what is drawn, in which pane, what a run or the criteria fade, and the layer control.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "../..");
const DATA = path.join(ROOT, "site/static/data/modelar");
const contract = JSON.parse(fs.readFileSync(path.join(ROOT, "site/static/modelar/engine/pilots/sp.json"), "utf8"));
const specs = contract.portal.context_layers;

const drawn = [];
const chain = (record) => {
  const self = new Proxy(record, {
    get: (target, key) => (key in target ? target[key] : (...args) => { if (key === "addTo" && args[0]?.add) args[0].add(self); if (key === "bindTooltip") target.tooltip = args; return self; }),
  });
  return self;
};
const makeL = () => {
  const layer = (kind) => (...args) => chain({ kind, args });
  const features = (data, options) => {
    const own = chain({ kind: "geoJSON", options, data });
    data.features.forEach((f) => {
      if (f.geometry.type === "Point" && options.pointToLayer) {
        const m = options.pointToLayer(f, [f.geometry.coordinates[1], f.geometry.coordinates[0]]);
        m.added = true;
        drawn.push(m);
      } else if (options.onEachFeature) options.onEachFeature(f, chain({ bindPopup() { return this; } }));
    });
    return own;
  };
  return {
    layerGroup: () => { const items = []; return chain({ kind: "group", items, add: (x) => { items.push(x); drawn.push(x); }, clearLayers: () => { items.length = 0; }, remove: () => {} }); },
    circleMarker: (latlng, options) => chain({ kind: "circleMarker", latlng, options }),
    circle: (latlng, options) => chain({ kind: "circle", latlng, options }),
    polyline: (latlngs, options) => chain({ kind: "polyline", latlngs, options }),
    marker: (latlng, options) => chain({ kind: "marker", latlng, options }),
    divIcon: (options) => options,
    tooltip: (options) => chain({ kind: "tooltip", options }),
    geoJSON: features,
    svg: (o) => ({ kind: "svg", ...o }),
    canvas: (o) => ({ kind: "canvas", ...o }),
  };
};

const fakeNode = () => {
  const node = { children: [], dataset: {}, style: {}, append(...c) { this.children.push(...c); }, replaceChildren(...c) { this.children = c; }, addEventListener() {} };
  return node;
};

const setup = async () => {
  drawn.length = 0;
  global.document = { createElement: () => fakeNode() };
  global.L = makeL();
  const ctx = require("../../site/static/js/modelar-context.js");
  const panes = {};
  const map = { createPane: (name) => (panes[name] = { style: {} }) };
  const controlEl = fakeNode();
  const legendEl = fakeNode();
  const errors = [];
  const load = async (file) => JSON.parse(fs.readFileSync(path.join(DATA, file), "utf8"));
  const api = ctx.create({ map, specs, load, live: () => true, controlEl, legendEl, onError: (e) => errors.push(e) });
  await new Promise((resolve) => setTimeout(resolve, 50));
  return { api, panes, controlEl, legendEl, errors };
};

const circles = () => drawn.filter((m) => m.kind === "circleMarker" && m.options.pane === "ctx_plants");

test("every layer gets a pane below the alternatives, a checkbox and a legend entry", async () => {
  const { panes, controlEl, legendEl, errors } = await setup();
  assert.deepStrictEqual(errors, []);
  assert.strictEqual(Object.keys(panes).length, specs.length);
  assert.ok(Math.max(...Object.values(panes).map((p) => p.style.zIndex)) < 420);
  assert.strictEqual(controlEl.children.length, specs.length + 1); // legend + one label each
  assert.ok(legendEl.children.length > specs.filter((s) => s.visible).length);
});

test("plants are drawn all, faded ones included, and the criteria only fade", async () => {
  const { api, errors } = await setup();
  const all = JSON.parse(fs.readFileSync(path.join(DATA, "pilot-sp-0/plants.geojson"), "utf8")).features;
  api.update({ selectedIds: null });
  drawn.length = 0;
  api.update({ selectedIds: new Set() }); // the Petrobras preset selects zero plants
  assert.deepStrictEqual(errors, []);
  const marks = circles();
  assert.strictEqual(marks.length, all.length);
  assert.ok(marks.every((m) => m.options.fillOpacity < 0.5)); // all faded, none removed
  drawn.length = 0;
  api.update({ selectedIds: new Set(["SP-IPR4-128"]) });
  const solid = circles().filter((m) => m.options.fillOpacity === 0.7);
  assert.strictEqual(solid.length, 1);
});

test("an alternative that excludes a node fades its plant and ties follow the selection", async () => {
  const { api } = await setup();
  const nodes = JSON.parse(fs.readFileSync(path.join(DATA, "pilot-sp-0/plant-nodes.json"), "utf8"));
  drawn.length = 0;
  api.update({ selectedIds: null, alternatives: [{ level2: { sources: [{ source: nodes["SP-IPR4-128"], decision: "excluded" }] } }] });
  const faded = circles().filter((m) => m.options.fillOpacity < 0.5);
  assert.ok(faded.length >= 1);
  const ties = drawn.filter((m) => m.kind === "polyline");
  assert.ok(ties.length > 0 && ties.length <= 25);
  assert.ok(ties.every((t) => t.options.pane === "ctx_ties" && t.options.interactive === false));
  drawn.length = 0;
  api.update({ selectedIds: new Set(), alternatives: [] });
  assert.strictEqual(drawn.filter((m) => m.kind === "polyline").length, 0);
});

test("the rings are drawn around REPLAN with the radii of the contract", async () => {
  await setup();
  const rings = drawn.filter((m) => m.kind === "circle");
  assert.deepStrictEqual(rings.map((r) => r.options.radius), [100000, 200000, 300000]);
});
