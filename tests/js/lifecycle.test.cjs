// Resilience of the Modelar page: fetch with retries, and pilot-specific labels.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const SITE = path.join(__dirname, "../../site");
const { fetchRetry } = require("../../site/static/js/fetch-retry.js");
const { createLoader } = require("../../site/static/js/pilot-loader.js");
const core = require("../../site/static/js/modelar-dynamic-core.js");

const contractOf = (id) => JSON.parse(fs.readFileSync(path.join(SITE, `static/modelar/engine/pilots/${id}.json`), "utf8"));
const costParams = JSON.parse(fs.readFileSync(path.join(SITE, "static/modelar/engine/cost-parameters.json"), "utf8"));
const noWait = { waits: [0, 0], sleep: async () => {} };

test("fetchRetry: 503 twice then 200 gives the answer after three tries", async () => {
  const statuses = [503, 503, 200];
  const seen = [];
  const response = await fetchRetry(async () => ({ status: statuses[seen.push(1) - 1], ok: true }), "/x/engine.json", noWait);
  assert.strictEqual(response.status, 200);
  assert.strictEqual(seen.length, 3);
});

test("fetchRetry waits longer each time", async () => {
  const waits = [];
  await assert.rejects(
    fetchRetry(async () => ({ status: 503 }), "/x/engine.json", { waits: [500, 1500], sleep: async (ms) => waits.push(ms) })
  );
  assert.deepStrictEqual(waits, [500, 1500]);
});

test("fetchRetry: a persistent failure is a readable message that names the file and the tries", async () => {
  await assert.rejects(fetchRetry(async () => ({ status: 503 }), "/x/engine.json?v=1", noWait), (error) => {
    assert.match(error.message, /engine\.json: HTTP 503 \(3 tentativas\)/);
    return true;
  });
  await assert.rejects(fetchRetry(async () => { throw new Error("Failed to fetch"); }, "/x/wheel.whl", noWait), /wheel\.whl: Failed to fetch \(3 tentativas\)/);
});

test("fetchRetry does not retry a 404 (an absent optional file) nor a 200", async () => {
  let calls = 0;
  const response = await fetchRetry(async () => { calls += 1; return { status: 404 }; }, "/x/road_matrix.json", noWait);
  assert.strictEqual(response.status, 404);
  assert.strictEqual(calls, 1);
});

test("the pilot loader retries a 503 and then delivers the data", async () => {
  let calls = 0;
  const loader = createLoader(async () => { calls += 1; return calls < 3 ? { ok: false, status: 503 } : { ok: true, status: 200, json: async () => ({ ok: 1 }) }; }, "/d/", noWait);
  const data = await loader.select({ id: "sp", data_version: "1" }).load("a.json");
  assert.deepStrictEqual(data, { ok: 1 });
  assert.strictEqual(calls, 3);
});

// ---- no label of one pilot names the infrastructure of another ----
const PILOTS = ["sp", "es"];
// Names of each pilot's own infrastructure, read from its contract (compiled from pilot.yaml).
const own = (id) => {
  const contract = contractOf(id);
  return [
    ...core.referenceIds(contract),
    ...(contract.destinations || []).map((d) => d.node_id),
  ].filter((name) => name.length >= 4);
};
const strings = (value, out = []) => {
  if (typeof value === "string") out.push(value);
  else if (Array.isArray(value)) value.forEach((v) => strings(v, out));
  else if (value && typeof value === "object") Object.values(value).forEach((v) => strings(v, out));
  return out;
};

for (const id of PILOTS) {
  test(`${id}: control labels, hints and options do not name another pilot's infrastructure`, () => {
    const { controls } = core.buildControls(contractOf(id), costParams);
    const text = strings(controls.map((c) => ({ label: c.label, hint: c.hint, labels: c.labels, options: c.options, unit: c.unit }))).join("\n");
    for (const other of PILOTS.filter((p) => p !== id)) {
      for (const name of own(other)) {
        assert.ok(!text.includes(name), `${id} shows "${name}" (infrastructure of ${other})`);
      }
    }
  });
}

test("the reference infrastructure of the configuration c label comes from each pilot contract", () => {
  const label = (id) => core.buildControls(contractOf(id), costParams).controls.find((c) => c.id === "configs").labels.c;
  assert.match(label("sp"), /\(OSBRA\/GASBOL\)$/);
  assert.match(label("es"), /\(ES-GAS-8A\)$/);
  assert.doesNotMatch(label("es"), /OSBRA|GASBOL/);
});
