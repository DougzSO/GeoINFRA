// Free origin-destination (ADR-0040), without a browser: projection, window, surface search,
// access snap, modal combinations on the real national data, and the result helpers.
// Costs are not tested here: they come from geoinfra.costs (tests/test_od_pricing.py, with the
// Pyodide parity of the same numbers).
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const zlib = require("node:zlib");

const ROOT = path.join(__dirname, "../..");
const BASE = path.join(ROOT, "site/static/data/od");
const core = require("../../site/static/js/modelar-od-core.js");

const io = {
  json: async (p) => JSON.parse(fs.readFileSync(path.join(BASE, p), "utf8")),
  bytes: async (p) => {
    const raw = fs.readFileSync(path.join(BASE, p));
    return new Uint8Array(p.endsWith(".gz") ? zlib.gunzipSync(raw) : raw);
  },
};

// pyproj (EPSG:4674 -> the grid's Albers, surface_index.json grid.crs_proj4): [lon, lat, x, y]
const PYPROJ = [
  [-46.63, -23.55, 756444.3279347195, -1299345.5100945241],
  [-40.34, -20.32, 1419102.1382456033, -966356.5319099459],
  [-47.93, -15.78, 641804.9797261301, -431322.5302373231],
  [-60.02, -3.1, -667064.8389387663, 988069.6492515431],
  [-51.2, -30.03, 280371.93103169126, -1994561.221566524],
  [-34.88, -8.05, 2079465.3616234465, 372114.8755656204],
  [-72.5, -9.5, -2001394.1504692237, 214463.16250774547],
  [-54, -12, 0, 0],
];
const PAIRS = {
  "dentro de SP": { o: [-47.15, -22.76], d: [-49.38, -20.82] }, // Paulínia -> São José do Rio Preto
  "SP–ES": { o: [-47.15, -22.76], d: [-40.34, -20.32] }, // Paulínia -> Vitória
  "litoral–interior": { o: [-46.3, -23.96], d: [-47.93, -15.78] }, // Santos -> Brasília
};
const COASTAL = { o: [-46.3, -23.96], d: [-40.25, -20.29] }; // Santos -> Tubarão (two ports)
const ALL = { pipeline: true, road: true, rail: true, ship: true };

let engine = null;
const planner = () => (engine ??= core.createOdEngine(io));
const plan = (pair, extra = {}) => planner().plan({ origin: pair.o, dest: pair.d, modes: { ...ALL }, ...extra });

test("Albers matches pyproj to the millimetre, forward and inverse", () => {
  const albers = core.makeAlbers();
  for (const [lon, lat, x, y] of PYPROJ) {
    const [px, py] = albers.forward(lon, lat);
    assert.ok(Math.hypot(px - x, py - y) < 1e-3, `forward ${lon},${lat}`);
    const [l2, a2] = albers.inverse(x, y);
    assert.ok(Math.hypot(l2 - lon, a2 - lat) < 1e-9, `inverse ${x},${y}`);
  }
});

test("window: box of the points plus the margin, clamped to the grid, with its blocks", async () => {
  const index = await io.json("surface_index.json");
  const albers = core.makeAlbers();
  const small = core.windowFor(index.grid, albers, [PAIRS["dentro de SP"].o, PAIRS["dentro de SP"].d], 0);
  const wide = core.windowFor(index.grid, albers, [PAIRS["dentro de SP"].o, PAIRS["dentro de SP"].d], 100);
  assert.ok(wide.rows >= small.rows + 199 && wide.cols >= small.cols + 199, "100 km of margin is 100 cells on each side at 1 km");
  assert.ok(wide.blocks.length >= small.blocks.length);
  const huge = core.windowFor(index.grid, albers, [[-46, -23]], 100000);
  assert.deepStrictEqual([huge.r0, huge.c0, huge.r1, huge.c1], [0, 0, index.grid.rows - 1, index.grid.cols - 1]);
  // every block of the window is inside the grid
  for (const [br, bc] of wide.blocks) assert.ok(br >= 0 && bc >= 0 && br * 256 < index.grid.rows && bc * 256 < index.grid.cols);
});

test("only the blocks of the window are loaded, and a block without land stays NoData", async () => {
  const index = await io.json("surface_index.json");
  const albers = core.makeAlbers();
  const pair = PAIRS["SP–ES"];
  const win = core.windowFor(index.grid, albers, [pair.o, pair.d], 100);
  const loaded = [];
  const counting = { ...io, bytes: async (p) => { loaded.push(p); return io.bytes(p); } };
  const surf = await core.loadWindow(counting, index, win, null);
  assert.ok(loaded.length <= win.blocks.length && loaded.length === surf.blocks_loaded);
  assert.ok(loaded.length < index.blocks.length / 4, "far fewer blocks than the 172 of the country");
  assert.ok(loaded.every((p) => p.startsWith("surface/b_")));
  assert.strictEqual(surf.q.length, win.rows * win.cols);
  assert.ok(surf.q.some((v) => v > 0) && surf.q.some((v) => v === 0), "land and sea both present on the SP–ES window");
});

test("surface search: step = length x mean multiplier, 8 neighbours, NoData blocked, no squeeze", () => {
  const n = 7;
  const q = new Uint8Array(n * n).fill(1); // multiplier 1
  const at = (r, c) => r * n + c;
  const straight = core.gridDijkstra(q, n, n, 1, at(3, 0), [at(3, 6)]);
  assert.ok(Math.abs(straight.dist[at(3, 6)] - 6) < 1e-12);
  const diagonal = core.gridDijkstra(q, n, n, 1, at(0, 0), [at(6, 6)]);
  assert.ok(Math.abs(diagonal.dist[at(6, 6)] - 6 * Math.SQRT2) < 1e-12);
  // multiplier 5 (q = 254) on the straight line: the path bends around it when cheaper
  const hill = q.slice();
  for (let c = 1; c < 6; c += 1) hill[at(3, c)] = 254;
  const around = core.gridDijkstra(hill, n, n, 1, at(3, 0), [at(3, 6)]);
  assert.ok(around.dist[at(3, 6)] < 6 * 5, "went around the expensive row");
  assert.ok(around.dist[at(3, 6)] > 6, "but not for free");
  // a wall of NoData with a one-cell gap: through the gap only
  const wall = q.slice();
  for (let r = 0; r < n; r += 1) if (r !== 3) wall[at(r, 3)] = 0;
  const gap = core.gridDijkstra(wall, n, n, 1, at(0, 0), [at(0, 6)]);
  assert.ok(Number.isFinite(gap.dist[at(0, 6)]));
  const path = core.tracePath(gap.prev, at(0, 6));
  assert.ok(path.includes(at(3, 3)), "the path crosses at the gap");
  // two NoData cells touching only at a corner: no diagonal squeeze between them
  const diag = new Uint8Array(4 * 4).fill(1);
  diag[1 * 4 + 2] = 0; diag[2 * 4 + 1] = 0;
  const sq = core.gridDijkstra(diag, 4, 4, 1, 1 * 4 + 1, [2 * 4 + 2]);
  assert.ok(sq.dist[2 * 4 + 2] > Math.SQRT2 + 1e-9, "(1,1) -> (2,2) may not squeeze between (1,2) and (2,1)");
  // unreachable
  const island = q.slice();
  for (let r = 0; r < n; r += 1) island[at(r, 3)] = 0;
  const cut = core.gridDijkstra(island, n, n, 1, at(0, 0), [at(0, 6)]);
  assert.strictEqual(cut.dist[at(0, 6)], Infinity);
});

test("access: a point snaps to a road within the limit, with the straight distance declared", async () => {
  const eng = planner();
  await eng.init();
  await eng.internals.ensureRoad();
  const snapper = eng.internals.roadSnap;
  const road = eng.internals.road;
  const [lon, lat] = PAIRS["SP–ES"].o;
  const s = snapper.query(lon, lat, 50);
  assert.ok(s && s.km <= 50 && s.km >= 0);
  assert.ok(Math.abs(core.haversineKm(lon, lat, s.lon, s.lat) - s.km) < 1e-6, "km is the straight line to the snapped vertex");
  assert.ok(s.frac >= 0 && s.frac <= 1);
  const seeds = core.seedsOf(road, s);
  assert.ok(seeds.every(([, km]) => km >= 0) && Math.abs(seeds[0][1] + seeds[1][1] - road.km[s.edge]) < 1e-3);
  // a tighter limit than the real distance finds nothing; the open sea finds nothing
  assert.strictEqual(snapper.query(lon, lat, Math.max(0, s.km - 0.01)), null);
  assert.strictEqual(snapper.query(-30, -25, 50), null);
  // the geometry starts at the node u of its edge (it is drawn u -> v)
  const e = s.edge;
  const k0 = road.geomOffsets[e];
  assert.ok(core.haversineKm(road.geom[2 * k0] * 1e-5, road.geom[2 * k0 + 1] * 1e-5, road.lon[road.u[e]], road.lat[road.u[e]]) < 1);
});

for (const [name, pair] of Object.entries(PAIRS)) {
  test(`smoke ${name}: at least two alternatives, or a readable reason; route time recorded`, async () => {
    const r = await plan(pair);
    const readable = r.reasons.every((x) => typeof x.reason === "string" && x.reason.length > 10);
    assert.ok(r.alternatives.length >= 2 || (readable && r.reasons.length > 0), `${name}: ${r.alternatives.length} alternatives, ${r.reasons.length} reasons`);
    assert.ok(readable);
    assert.ok(Number.isFinite(r.timings.plan_ms) && r.timings.plan_ms > 0, "route time is recorded");
    const combos = new Set(r.alternatives.map((a) => a.combo));
    assert.ok(combos.has("road") && combos.has("pipeline"), `${name}: pipeline and road exist`);
    for (const a of r.alternatives) {
      assert.ok(a.legs.length >= 1 && a.legs.every((l) => Number.isFinite(l.km) && l.km >= 0), "every leg has a km");
      assert.ok(a.legs.some((l) => l.coords && l.coords.length >= 2), "something to draw");
    }
    // the pipeline is not shorter than the straight line, and not absurdly longer on a 1 km grid
    const pipe = r.alternatives.find((a) => a.combo === "pipeline");
    assert.ok(pipe.legs[0].km >= r.straight_km * 0.98 && pipe.legs[0].km < r.straight_km * 1.5);
    console.log(`  [tempo] ${name}: rota ${r.timings.plan_ms.toFixed(0)} ms; ${r.alternatives.length} candidatas; ${r.straight_km.toFixed(0)} km em linha reta`);
  });
}

test("no port near the destination: explicit reason, with the distance", async () => {
  const r = await plan(PAIRS["litoral–interior"]);
  const reasons = r.reasons.map((x) => `${x.combo}: ${x.reason}`);
  assert.ok(reasons.some((x) => /^ship: nenhum porto marítimo a menos de 100 km do destino/.test(x)), reasons.join(" | "));
  assert.ok(r.alternatives.every((a) => a.combo !== "ship" && a.combo !== "pipeline_ship"));
});

test("two coastal points offer ship and pipeline + ship, each priced by legs per modal", async () => {
  const r = await plan(COASTAL);
  const combos = new Set(r.alternatives.map((a) => a.combo));
  for (const c of ["pipeline", "road", "rail", "ship", "pipeline_ship"]) assert.ok(combos.has(c), `missing ${c}`);
  for (const a of r.alternatives) {
    const modes = new Set(a.legs.map((l) => l.mode));
    if (a.combo === "road") assert.deepStrictEqual([...modes], ["road"]);
    if (a.combo === "rail") assert.ok(modes.has("rail") && modes.has("road") && a.transfers === 2);
    if (a.combo === "ship") assert.ok(modes.has("ship") && a.transfers === 2);
    if (a.combo === "pipeline_ship") assert.ok(modes.has("pipeline") && modes.has("ship") && modes.has("road") && a.transfers === 2);
    if (a.combo === "pipeline") assert.strictEqual(a.transfers, 0);
    // off-road access is its own declared leg
    assert.ok(a.legs.filter((l) => /fora da rodovia/.test(l.role)).every((l) => l.mode === "road" && l.coords === null));
  }
  const ship = r.alternatives.find((a) => a.combo === "ship");
  assert.ok(ship.legs.find((l) => l.mode === "ship").km > 500, "Santos to Tubarão by sea is long");
});

test("modals not allowed are reported, and limits are honoured", async () => {
  const noShip = await planner().plan({ origin: COASTAL.o, dest: COASTAL.d, modes: { ...ALL, ship: false } });
  assert.ok(noShip.alternatives.every((a) => !/ship/.test(a.combo)));
  assert.ok(noShip.reasons.some((x) => x.combo === "ship" && /não permitido/.test(x.reason)));
  const noRoad = await planner().plan({ origin: COASTAL.o, dest: COASTAL.d, modes: { ...ALL, road: false } });
  assert.ok(noRoad.alternatives.every((a) => a.combo === "pipeline"));
  assert.ok(noRoad.reasons.some((x) => x.combo === "rail" && /caminhão/.test(x.reason)));
  const tiny = await planner().plan({ origin: COASTAL.o, dest: COASTAL.d, modes: { ...ALL }, maxTerminalKm: 0.5 });
  assert.ok(tiny.reasons.some((x) => /nenhum porto marítimo a menos de 0.5 km/.test(x.reason)));
  assert.ok(tiny.alternatives.every((a) => a.combo === "pipeline" || a.combo === "road"));
  const noAccess = await planner().plan({ origin: [-30, -25], dest: COASTAL.d, modes: { ...ALL } });
  assert.ok(noAccess.reasons.some((x) => /nenhuma rodovia do grafo a menos de 50 km da origem/.test(x.reason)));
  assert.ok(noAccess.reasons.some((x) => x.combo === "pipeline" && /fora do domínio terrestre/.test(x.reason)));
  const same = await planner().plan({ origin: COASTAL.o, dest: COASTAL.o, modes: { ...ALL } });
  assert.strictEqual(same.alternatives.length, 0);
  assert.match(same.reasons[0].reason, /coincidem/);
});

test("a window above the cell limit is refused with the reason, not run", async () => {
  const r = await planner().plan({ origin: PAIRS["SP–ES"].o, dest: PAIRS["SP–ES"].d, modes: { pipeline: true }, maxCells: 1000 });
  assert.ok(r.reasons.some((x) => x.combo === "pipeline" && /excede o limite/.test(x.reason)));
});

test("rail legs stay on the published IBGE graph and say the terminal link is not verified", async () => {
  const r = await plan(COASTAL);
  const rail = r.alternatives.find((a) => a.combo === "rail");
  assert.ok(rail.legs.some((l) => l.mode === "rail" && /ligação não verificada/.test(l.role)));
  assert.ok(rail.notes.some((n) => /filtro, não prova/.test(n)));
});

test("result helpers: best candidate per combination by LCOT, CSV, JSON, comparison", () => {
  const cands = [
    { combo: "road", legs: [{ mode: "road", km: 10, role: "x" }], transfers: 0, notes: [] },
    { combo: "rail", legs: [{ mode: "rail", km: 10, role: "x" }], transfers: 2, notes: [] },
    { combo: "rail", legs: [{ mode: "rail", km: 12, role: "x" }], transfers: 2, notes: [] },
  ];
  const mk = (id, lcot) => ({
    id: String(id), lcot, km_total: 10 + id, km_by_mode: { road: 10 }, capex: null, capex_annualized: 0, opex: lcot * 1000,
    annual_total: lcot * 1000, currency: "USD", year: 2024, seal: ["LITERATURA"], out_of_domain: false, not_included: ["a"], legs: [], chain_items: {}, scope: {},
  });
  const request = core.pricingRequest(cands, 1000, { variant: "central" });
  assert.deepStrictEqual(request.alternatives.map((a) => a.id), ["0", "1", "2"]);
  assert.strictEqual(request.alternatives[1].transfers, 2);
  const best = core.bestPerCombo(cands, { alternatives: [mk(0, 50), mk(1, 40), mk(2, 30)] });
  assert.deepStrictEqual(best.map((a) => [a.id, a.combo, a.price.lcot, a.candidates_priced]), [["OD-1", "rail", 30, 2], ["OD-2", "road", 50, 1]]);
  const record = { name: "t", created: "2026-12-20T00:00:00Z", pilot_id: "od", request: { origin: [1, 2], dest: [3, 4], annual_kt: 1 }, timings: { route_ms: 1 }, result: { alternatives: best, reasons: [], basis: { currency: "USD", year: 2024 } } };
  const lines = core.toCsv(record).trim().split("\n");
  assert.strictEqual(lines.length, 3);
  assert.match(lines[0], /^alternative,combination,km_total/);
  assert.ok(lines[1].startsWith("OD-1,"));
  const json = JSON.parse(core.toExportJson(record));
  assert.strictEqual(json.schema, "geoinfra.modelar-od-run/1");
  assert.match(json.status, /TRIAGEM/);
  const other = { ...record, result: { ...record.result, alternatives: [{ ...best[1], price: { ...best[1].price, lcot: 60 } }] } };
  const diff = core.compareRuns(record, other);
  assert.strictEqual(diff.comparable_basis, true);
  assert.deepStrictEqual(diff.rows.map((r) => [r.combo, r.a, r.b, r.delta]), [["rail", 30, null, null], ["road", 50, 60, 10]]);
  const other2 = { ...other, result: { ...other.result, alternatives: [{ ...best[1], price: { ...best[1].price, currency: "BRL" } }] } };
  assert.strictEqual(core.compareRuns(record, other2).comparable_basis, false);
});

test("wiring: the page loads the OD core before its view and both before the shell; both pilots offer the tab", () => {
  const base = fs.readFileSync(path.join(ROOT, "site/layouts/_default/baseof.html"), "utf8");
  const at = (name) => base.indexOf(name);
  assert.ok(at("modelar-od-core.js") !== -1 && at("modelar-od-core.js") < at("modelar-od.js") && at("modelar-od.js") < at("modelar-shell.js"));
  const registry = JSON.parse(fs.readFileSync(path.join(ROOT, "site/static/data/modelar/pilots.json"), "utf8"));
  for (const p of registry.pilots) assert.ok(p.view_tabs.some((t) => t.view === "od"), `${p.id} has the od tab`);
  const worker = fs.readFileSync(path.join(ROOT, "site/static/js/modelar-engine-worker.js"), "utf8");
  assert.match(worker, /type === "price"/);
  assert.match(fs.readFileSync(path.join(ROOT, "site/static/js/modelar-engine.js"), "utf8"), /price: \(request/);
});
