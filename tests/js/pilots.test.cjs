const test = require("node:test");
const assert = require("node:assert");
const { createLoader, StaleSelection } = require("../../site/static/js/pilot-loader.js");
const { selectRows, highlight, nearestDuct } = require("../../site/static/js/modelar-inventory.js");

const sp = { id: "sp", data_version: "1" };
const es = { id: "es", data_version: "1" };

const fakeFetch = () => {
  const calls = [];
  const pending = [];
  const fetch = (url) => {
    calls.push(url);
    return new Promise((resolve) =>
      pending.push((ok = true) => resolve({ ok, status: ok ? 200 : 404, json: async () => url }))
    );
  };
  return { fetch, calls, answer: (ok) => pending.shift()(ok) };
};

test("an answer for the previous pilot is rejected and the current one is kept", async () => {
  const server = fakeFetch();
  const loader = createLoader(server.fetch, "/d/");
  const first = loader.select(es);
  const late = first.load("es/meta.json");
  const second = loader.select(sp);
  const fresh = second.load("sp/meta.json");
  server.answer();
  server.answer();
  await assert.rejects(late, StaleSelection);
  assert.strictEqual(await fresh, "/d/sp/meta.json");
  assert.strictEqual(first.isCurrent(), false);
});

test("data are cached per pilot and version", async () => {
  const server = fakeFetch();
  const loader = createLoader(server.fetch, "/d/");
  const ask = async (pilot) => {
    const promise = loader.select(pilot).load("same.json");
    if (server.calls.length > loader.cached().length - 1) {
      try {
        server.answer();
      } catch {
        /* served from the cache: nothing pending */
      }
    }
    return promise;
  };
  await ask(sp);
  await ask(sp);
  assert.strictEqual(server.calls.length, 1);
  await ask(es);
  await ask({ id: "sp", data_version: "2" });
  assert.strictEqual(server.calls.length, 3);
});

test("a failure is reported and not cached", async () => {
  const server = fakeFetch();
  const loader = createLoader(server.fetch, "/d/");
  const context = loader.select(sp);
  const failed = context.load("absent.json");
  server.answer(false);
  await assert.rejects(failed, /absent.json: HTTP 404/);
  assert.deepStrictEqual(loader.cached(), []);
});

test("selection criteria are strict and optional", () => {
  const rows = [
    { e: 50, a: 10, b: 500 },
    { e: 51, a: 40, b: 39 },
    { e: 500, a: 300, b: 300 }
  ];
  const run = (minKt, maxKm) => selectRows(rows, { emission: "e", distances: ["a", "b"], minKt, maxKm });
  assert.strictEqual(run(null, null).length, 3);
  assert.deepStrictEqual(run(50, 40), [rows[1]]);
});

test("highlighting and schematic ties follow the selection", () => {
  const rows = [{ e: 0 }, { e: 5 }, { e: 9 }];
  assert.deepStrictEqual(highlight(rows, "e", 1), [rows[2]]);
  assert.strictEqual(highlight(rows, "e", 10).length, 2);
  const row = { dist_osbra_km: 80, dist_gasbol_km: 20, dist_replan_km: 5 };
  assert.strictEqual(nearestDuct(row, ["dist_osbra_km", "dist_gasbol_km"]), "GASBOL");
  assert.strictEqual(nearestDuct(row, ["dist_osbra_km"]), "OSBRA");
  assert.strictEqual(nearestDuct(row, ["dist_replan_km"]), "GASBOL");
});
