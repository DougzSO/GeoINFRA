// Real points near the origin, destination and route (ADR-0044): pure selection, no browser.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "../..");
const ctx = require("../../site/static/js/modelar-od-context.js");
const context = JSON.parse(fs.readFileSync(path.join(ROOT, "site/static/data/od/context.json"), "utf8"));
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, "data/od/context_manifest.json"), "utf8"));

test("defaults are the ones of the ADR: 10 km around the ends and 2 km along the route", () => {
  assert.strictEqual(ctx.DEFAULTS.nearKm, 10);
  assert.strictEqual(ctx.DEFAULTS.corridorKm, 2);
});

test("distance to a segment: on it, perpendicular, and beyond an end", () => {
  const a = [0, 0], b = [0, 1]; // [lat, lon]: one degree of longitude on the equator
  assert.ok(ctx.pointSegmentKm(0.5, 0, a, b) < 1e-9);
  assert.ok(Math.abs(ctx.pointSegmentKm(0.5, 1, a, b) - ctx.KM_PER_DEG) < 0.5); // 1 degree of latitude
  assert.ok(Math.abs(ctx.pointSegmentKm(2, 0, a, b) - ctx.KM_PER_DEG) < 0.5); // past the end b
  assert.ok(Math.abs(ctx.pointSegmentKm(0.5, 0, [0, 0], [0, 0]) - 0.5 * ctx.KM_PER_DEG) < 0.5); // degenerate
});

test("distance to a line takes the nearest segment, exact within the limit", () => {
  const line = [[0, 0], [0, 1], [1, 1]];
  assert.ok(ctx.distanceToLineKm(1, 0.5, line, 5) < 1e-9);
  assert.ok(Math.abs(ctx.distanceToLineKm(0.5, 0.2, line, 50) - 0.2 * ctx.KM_PER_DEG) < 0.5);
  assert.ok(ctx.distanceToLineKm(0.5, 0.2, line, 1) > 1); // farther than the limit: never reported as inside
});

test("the shipped file matches its manifest, has no emission value and keeps Brazil coordinates", () => {
  assert.strictEqual(context.items.length, manifest.emitters + manifest.terminals);
  assert.deepStrictEqual(context.fields, ctx.FIELDS);
  assert.ok(!JSON.stringify(context.fields).match(/co2|emiss/i), "no emission field is published");
  for (const row of context.items) {
    assert.ok(row[1] >= -74 && row[1] <= -28 && row[2] >= -34 && row[2] <= 6, row[3]);
    assert.ok(row[3].length > 0);
  }
  const counts = {};
  context.items.forEach((r) => { const id = context.groups[r[0]].id; counts[id] = (counts[id] || 0) + 1; });
  assert.deepStrictEqual(counts, manifest.counts_by_group);
});

test("origin and destination radii use straight-line km and report which end", () => {
  const santos = [-46.3, -23.96];
  const res = ctx.select(context, { origin: santos, dest: null, lines: [], nearKm: 10 });
  assert.ok(res.total > 0, "Santos has ports within 10 km");
  for (const p of res.points) {
    assert.ok(p.why.every((w) => w.to === "origin" && w.km <= 10));
    assert.ok(Math.abs(ctx.haversineKm(santos[0], santos[1], p.lon, p.lat) - p.why[0].km) < 1e-9);
  }
  const sorted = res.points.map((p) => p.nearest);
  assert.deepStrictEqual(sorted, [...sorted].sort((a, b) => a - b));
  assert.strictEqual(ctx.select(context, { origin: santos, nearKm: 0 }).total, 0);
});

test("a route selects only points inside the corridor and a wider corridor never selects fewer", () => {
  const route = [[-23.96, -46.3], [-22.76, -47.15], [-20.82, -49.38]]; // Santos, Paulínia, São José do Rio Preto
  const narrow = ctx.select(context, { lines: [route], corridorKm: 2 });
  const wide = ctx.select(context, { lines: [route], corridorKm: 10 });
  assert.ok(narrow.total <= wide.total);
  assert.ok(narrow.points.every((p) => ctx.distanceToLineKm(p.lon, p.lat, route, 2) <= 2 + 1e-9));
  assert.ok(narrow.points.every((p) => p.why.some((w) => w.to === "route")));
});

test("group switches and the cap are respected", () => {
  const route = [[-23.96, -46.3], [-15.78, -47.93]];
  const all = ctx.select(context, { lines: [route], corridorKm: 20 });
  const onlyPorts = ctx.select(context, { lines: [route], corridorKm: 20, groups: new Set(["port"]) });
  assert.ok(onlyPorts.points.every((p) => p.group === "port"));
  assert.ok(onlyPorts.total < all.total);
  const capped = ctx.select(context, { lines: [route], corridorKm: 20, maxPoints: 3 });
  assert.strictEqual(capped.points.length, 3);
  assert.strictEqual(capped.truncated, true);
  assert.strictEqual(capped.total, all.total);
});

test("the notes say what the points are not", () => {
  assert.match(ctx.EMITTER_NOTE, /não é oferta capturável/);
  assert.match(ctx.PROXIMITY_NOTE, /não significa estar conectado/);
});
