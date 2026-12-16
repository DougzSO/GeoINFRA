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
  const api = ctx.create({ map, specs, links: contract.portal.trunk_links, load, live: () => true, controlEl, legendEl, onError: (e) => errors.push(e) });
  await new Promise((resolve) => setTimeout(resolve, 50));
  return { api, panes, controlEl, legendEl, errors };
};

const circles = () => drawn.filter((m) => m.kind === "circleMarker" && m.options.pane === "ctx_plants");

test("every layer gets a pane below the alternatives, a checkbox and a legend entry", async () => {
  const { panes, controlEl, legendEl, errors } = await setup();
  assert.deepStrictEqual(errors, []);
  assert.strictEqual(Object.keys(panes).length, specs.length + 1); // one pane per layer, plus the links
  assert.ok(panes.ctx_trunk_links);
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

test("an alternative that excludes a node fades its plant and the links leave it out", async () => {
  const { api } = await setup();
  const nodes = JSON.parse(fs.readFileSync(path.join(DATA, "pilot-sp-0/plant-nodes.json"), "utf8"));
  await api.update({ selectedIds: null, trunks: ["GASBOL"] });
  const before = links().length;
  drawn.length = 0;
  await api.update({ selectedIds: null, trunks: ["GASBOL"], alternatives: [{ level2: { sources: [{ source: nodes["SP-IPR4-128"], decision: "excluded" }] } }] });
  const faded = circles().filter((m) => m.options.fillOpacity < 0.5);
  assert.ok(faded.length >= 1);
  assert.strictEqual(links().length, before - 1); // SP-IPR4-128 is drawn solid and linked without the run
  drawn.length = 0;
  await api.update({ selectedIds: new Set(), alternatives: [] });
  assert.strictEqual(links().length, 0); // every plant faded by the criteria: nothing to link
});

// Links expected for a selection, counted from the data files and not from the code under test:
// plants with an estimate, each with a straight-line distance to a marked trunk and an end point.
const expectedLinks = (trunks, selected = null) => {
  const plantsData = JSON.parse(fs.readFileSync(path.join(DATA, "pilot-sp-0/plants.geojson"), "utf8")).features;
  const ends = JSON.parse(fs.readFileSync(path.join(DATA, "pilot-sp-0/ties.json"), "utf8"));
  const byTrunk = Object.fromEntries(trunks.map((t) => [t, 0]));
  plantsData.forEach(({ properties: p }) => {
    if (p.supply_central_kt === null || p.supply_central_kt === undefined) return;
    if (selected && !selected.has(p.plant_id)) return;
    const near = trunks
      .filter((t) => p[`dist_${t.toLowerCase()}_km`] !== null && p[`dist_${t.toLowerCase()}_km`] !== undefined && ends[p.plant_id]?.[t])
      .sort((a, b) => p[`dist_${a.toLowerCase()}_km`] - p[`dist_${b.toLowerCase()}_km`])[0];
    if (near) byTrunk[near] += 1;
  });
  return byTrunk;
};
const links = () => drawn.filter((m) => m.kind === "polyline");
const colourOf = (trunk) => specs.find((s) => s.id === "ctx_corridors").style.color_by.values[trunk][0];

test("the links come only from the Troncos selection: none, one or both trunks marked", async () => {
  const { api, errors } = await setup();
  const check = async (trunks) => {
    drawn.length = 0;
    await api.update({ selectedIds: null, trunks });
    const expected = expectedLinks(trunks);
    const total = Object.values(expected).reduce((a, b) => a + b, 0);
    assert.strictEqual(links().length, total, `trunks ${JSON.stringify(trunks)}`);
    assert.strictEqual(api.linkCount(), total);
    trunks.forEach((t) => assert.strictEqual(links().filter((l) => l.options.color === colourOf(t)).length, expected[t], t));
    assert.ok(links().every((l) => l.options.pane === "ctx_trunk_links" && l.options.interactive === false));
    return total;
  };
  assert.strictEqual(await check([]), 0); // no trunk marked, no link (the corridors layer stays)
  const gasbol = await check(["GASBOL"]);
  const osbra = await check(["OSBRA"]);
  assert.ok(gasbol > 0 && osbra > 0);
  const both = await check(["GASBOL", "OSBRA"]); // both trunks have links, none is hidden by the other
  assert.strictEqual(both, gasbol); // each plant is linked once, to the nearer marked trunk
  const split = expectedLinks(["GASBOL", "OSBRA"]);
  assert.ok(split.GASBOL > 0 && split.OSBRA > 0);
  assert.strictEqual(await check([]), 0); // unmarking removes them again
  assert.deepStrictEqual(errors, []);
});

test("the links follow the criteria selection of plants and ignore the ones faded by it", async () => {
  const { api } = await setup();
  drawn.length = 0;
  await api.update({ selectedIds: new Set(["SP-IPR4-128", "SP-IPR4-312"]), trunks: ["GASBOL", "OSBRA"] });
  assert.strictEqual(links().length, Object.values(expectedLinks(["GASBOL", "OSBRA"], new Set(["SP-IPR4-128", "SP-IPR4-312"]))).reduce((a, b) => a + b, 0));
  assert.strictEqual(links().length, 2);
});

test("the trunk layer is its own context layer, independent of the links; there is no ties layer", async () => {
  assert.ok(!specs.some((s) => s.type === "ties" || s.id === "ctx_ties"));
  const { api, controlEl } = await setup();
  assert.ok(specs.some((s) => s.id === "ctx_corridors" && s.visible));
  await api.update({ selectedIds: null, trunks: [] });
  assert.strictEqual(api.linkCount(), 0);
  assert.strictEqual(controlEl.children.length, specs.length + 1); // the links add no checkbox
});

test("the legend names the links only while some are drawn", async () => {
  const { api, legendEl } = await setup();
  const text = () => legendEl.children.map((c) => c.textContent ?? "").join("|");
  await api.update({ selectedIds: null, trunks: [] });
  assert.ok(!text().includes("Ligações"));
  await api.update({ selectedIds: null, trunks: ["OSBRA"] });
  assert.ok(text().includes("Ligações"));
});

test("the rings are drawn around REPLAN with the radii of the contract", async () => {
  await setup();
  const rings = drawn.filter((m) => m.kind === "circle");
  assert.deepStrictEqual(rings.map((r) => r.options.radius), [100000, 200000, 300000]);
});
