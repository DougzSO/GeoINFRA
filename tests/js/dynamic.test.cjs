// Modelar "dynamic" view, without a browser: no orphan control, defaults, origin rule,
// stale rule, result helpers, exports, and the ES published state.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const ROOT = path.join(__dirname, "../..");
const read = (...p) => fs.readFileSync(path.join(ROOT, ...p), "utf8");
const readLF = (...p) => read(...p).replace(/\r\n/g, "\n");
const core = require("../../site/static/js/modelar-dynamic-core.js");
const { createStore, DB_NAME } = require("../../site/static/js/modelar-store.js");

const costParams = JSON.parse(read("data/assumptions/cost-parameters.json"));
const registry = JSON.parse(read("site/static/data/modelar/pilots.json"));
const sha = (text) => crypto.createHash("sha256").update(text).digest("hex");

const tuple = (source, name) => {
  const m = source.match(new RegExp(`${name} = \\(([^)]*)\\)`, "s"));
  return [...m[1].matchAll(/"([a-z_]+)"/g)].map((x) => x[1]);
};
const engineSource = read("src/geoinfra/engine.py");
const netoptSource = read("src/geoinfra/netopt.py");
const ENGINE_KEYS = [...tuple(engineSource, "COST_OPTIONS"), ...tuple(engineSource, "MODEL_OPTIONS")];
const CONFIG_KEYS = [...netoptSource.match(/CONFIGS: dict\[str, str\] = \{([^}]*)\}/s)[1].matchAll(/"([a-e])":/g)].map((m) => m[1]);

// The compiled contract the page fetches (engine/pilots/<id>.json).
const contractOf = (id) => JSON.parse(read("site/static/modelar/engine/pilots", `${id}.json`));
const pilots = ["sp", "es"];

test("the JS mirror of the engine options is the engine's own list", () => {
  assert.deepStrictEqual(core.COST_OPTIONS, tuple(engineSource, "COST_OPTIONS"));
  assert.deepStrictEqual(core.MODEL_OPTIONS, tuple(engineSource, "MODEL_OPTIONS"));
});

for (const id of pilots) {
  test(`${id}: every control matches a key the engine consumes (no orphan)`, () => {
    const contract = contractOf(id);
    const { controls } = core.buildControls(contract, costParams);
    assert.ok(controls.length > 20);
    const ids = new Set();
    for (const c of controls) {
      assert.ok(!ids.has(c.id), `duplicate id ${c.id}`);
      ids.add(c.id);
      assert.ok(["instant", "fast", "preset"].includes(c.cls), c.id);
      assert.ok(c.unit && c.origin, `${c.id} lacks unit or origin`);
      const t = c.target;
      if (t.type === "option") assert.ok(ENGINE_KEYS.includes(t.key), `${c.id} -> ${t.key} is not an engine option`);
      else if (t.type === "override") {
        assert.notStrictEqual(costParams.parameters[t.key]?.value ?? null, null, `${c.id} is not an editable parameter`);
        assert.strictEqual(c.origin, costParams.parameters[t.key].origin);
      } else if (t.type === "preset") {
        const names = contract.spatial_presets.filter((p) => p.portal_graph !== false).map((p) => p.name);
        assert.deepStrictEqual(c.options, names);
        for (const name of names) {
          assert.ok(fs.existsSync(path.join(ROOT, `site/static/data/modelar/${id}/graph_${name}.json`)), `graph of ${name}`);
        }
      } else if (t.type === "configs") {
        c.options.forEach((o) => assert.ok(CONFIG_KEYS.includes(o), o));
        const allowed = contract.portal_engine?.allowed_configs;
        if (allowed) c.options.forEach((o) => assert.ok(allowed.includes(o)));
      } else if (t.type === "view") {
        assert.ok(core.VIEW_KEYS.includes(t.key));
        assert.match(read("site/static/js/modelar-dynamic.js"), new RegExp(`values\\.${t.key}\\b`), `${t.key} is never read by the view`);
      } else assert.fail(`unknown target ${t.type}`);
    }
    // Every editable parameter has a control; the unpriced ones are listed as "não incluído".
    const { notIncluded } = core.buildControls(contract, costParams);
    const overrides = controls.filter((c) => c.target.type === "override").map((c) => c.target.key);
    assert.deepStrictEqual([...overrides, ...notIncluded.map((n) => n.id)].sort(), Object.keys(costParams.parameters).sort());
  });

  test(`${id}: the default request is the engine's default plus the pilot's default configurations`, () => {
    const { controls } = core.buildControls(contractOf(id), costParams);
    const request = core.toRunRequest(controls, core.defaultValues(controls));
    // SP opens on the shared networks b and c (ADR-0028); ES only allows a (ADR-0030)
    // the second MILP solve of the multiple-optima check stays off unless the user asks (ADR-0028)
    assert.deepStrictEqual(request.params, {
      configs: id === "sp" ? ["b", "c"] : ["a"],
      options: { multiple_optima_check: false },
    });
    assert.ok(request.preset);
  });
}

test("SP default preset is the base graph; ES offers its single portal graph", () => {
  const sp = core.buildControls(contractOf("sp"), costParams).controls.find((c) => c.id === "preset");
  assert.strictEqual(sp.default, "W1-ibge");
  assert.ok(!sp.options.includes("P-cpla")); // no portal graph (ADR-0022)
  const es = core.buildControls(contractOf("es"), costParams).controls;
  assert.strictEqual(es.find((c) => c.id === "preset").default, "corridors-8E");
  assert.deepStrictEqual(es.find((c) => c.id === "configs").options, ["a"]); // ADR-0030
});

test("editing a field makes its origin USUÁRIO and puts only that key in the request", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const values = core.defaultValues(controls);
  const om = controls.find((c) => c.id === "override:PIPE-OM");
  assert.strictEqual(core.originOf(om, values[om.id]), "LITERATURA");
  values[om.id] = 0.03;
  assert.strictEqual(core.originOf(om, values[om.id]), "USUÁRIO");
  values.supply_case = "high";
  values.variant = "low";
  const { params } = core.toRunRequest(controls, values);
  assert.deepStrictEqual(params.options, { multiple_optima_check: false, supply_case: "high", variant: "low", cost_overrides: { "PIPE-OM": 0.03 } });
  core.requestKeys({ params }).forEach((k) => assert.ok(ENGINE_KEYS.includes(k)));
  values[om.id] = om.default;
  assert.strictEqual(core.originOf(om, values[om.id]), "LITERATURA");
});

test("instant controls never make the result stale; engine-bound controls do", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const values = core.defaultValues(controls);
  const first = core.toRunRequest(controls, values);
  const print = core.fingerprint(first);
  values.sort_by = "cost_per_t";
  values.map_metric = "cost_per_km";
  values.level2_rows = 5;
  assert.strictEqual(core.isStale(print, core.toRunRequest(controls, values)), false);
  values.mip_rel_gap = 0.05;
  assert.strictEqual(core.isStale(print, core.toRunRequest(controls, values)), true);
  assert.strictEqual(core.isStale(null, first), false);
});

const alt = (id, total, extra = {}) => ({
  id, name: `n${id}`, status: "optimal", warnings: [],
  level1: {
    objective: { total, network_cost: total, direct_leg_cost: 0, shortfall_penalty_cost: 0, currency: "USD", base_year: 2024, partial: true },
    delivered_kt_per_year: 100, cost_per_t: total / 100, delivery_rule: "equality", pipeline_km: 10,
  },
  level2: { sources: [{ source: "s1", total_cost: 1 }, { source: "s2", total_cost: 5 }] },
  seal: { selo: ["LITERATURA", "HIPÓTESE"] }, ...extra,
});

test("alternatives are ranked by the objective; unsolved ones go last", () => {
  const bad = alt("z", 1, { status: "infeasible" });
  const ranked = core.rank({ alternatives: [alt("a", 30), bad, alt("b", 10)] }, "objective");
  assert.deepStrictEqual(ranked.map((a) => a.id), ["b", "a", "z"]);
  assert.deepStrictEqual(core.sourcesOfLevel2(ranked[0], 1).map((r) => r.source), ["s2"]);
});

test("CAPEX annualised and OPEX come from the effective CRF and O&M", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const values = core.defaultValues(controls);
  const d = core.decompose(alt("a", 100), controls, values); // CRF 0.15, OM 0.025
  assert.ok(Math.abs(d.capex_annualized - (100 * 0.15) / 0.175) < 1e-9);
  assert.ok(Math.abs(d.capex_annualized + d.opex + d.penalty - 100) < 1e-9);
});

test("map colours by cost only between comparable alternatives", () => {
  assert.strictEqual(core.comparable([alt("a", 1), alt("b", 2)]).ok, true);
  const other = alt("c", 3);
  other.level1.delivered_kt_per_year = 50;
  assert.strictEqual(core.comparable([alt("a", 1), other]).ok, false);
  const brl = alt("d", 3);
  brl.level1.objective.currency = "BRL";
  assert.match(core.comparable([alt("a", 1), brl]).reason, /moeda/);
  const scale = core.colorScale([1, 5, 9]);
  assert.notStrictEqual(scale.color(1), scale.color(9));
});

test("warnings: out of domain and not included stay visible", () => {
  const a = alt("a", 1, { warnings: ["fora do domínio da fonte: 3 trecho(s)", "outro"] });
  assert.strictEqual(core.outOfDomain(a).length, 1);
  assert.deepStrictEqual(core.notIncluded({ warnings: ["não incluído: compressão", "x"] }), ["não incluído: compressão"]);
});

test("CSV and JSON exports carry the parameters and the seal", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const values = core.defaultValues(controls);
  values["override:PIPE-OM"] = 0.03;
  const record = {
    name: "t", created: "2026-12-15T00:00:00Z", pilot_id: "sp", values,
    request: core.toRunRequest(controls, values), result: { alternatives: [alt("a", 5)], seal: { selo: ["LITERATURA"] } },
  };
  const csv = core.toCsv(record).split("\n");
  assert.match(csv[0], /seal,params$/);
  assert.match(csv[1], /LITERATURA/);
  assert.match(csv[1], /PIPE-OM/);
  const json = JSON.parse(core.toExportJson(record, controls));
  assert.deepStrictEqual(json.request.params.options.cost_overrides, { "PIPE-OM": 0.03 });
  assert.strictEqual(json.fields.find((f) => f.id === "override:PIPE-OM").origin, "USUÁRIO");
  assert.ok(json.seal);
});

test("comparison refuses a delta across currencies or base years", () => {
  const run = (total, currency) => {
    const a = alt("a", total);
    a.level1.objective.currency = currency;
    return { result: { alternatives: [a] } };
  };
  const ok = core.compareRuns(run(10, "USD"), run(15, "USD"));
  assert.strictEqual(ok.rows[0].delta, 5);
  assert.strictEqual(ok.rows[0].delta_pct, 50);
  const bad = core.compareRuns(run(10, "USD"), run(15, "BRL"));
  assert.strictEqual(bad.rows[0].delta, null);
});

test("saved runs live in their own database, never in the scenario builder's", () => {
  assert.strictEqual(DB_NAME, "geoinfra-modelar");
  for (const file of ["modelar-store.js", "modelar-dynamic.js", "modelar-dynamic-core.js"]) {
    assert.doesNotMatch(read("site/static/js", file), /geoinfra-workspace/);
  }
  assert.strictEqual(typeof createStore, "function");
});

// ---- ES stays as published (values pinned from commit 7ce2da0) ----
test("ES: registry entry, corridors view and texts are identical to the published ones", () => {
  const es = registry.pilots.find((p) => p.id === "es");
  const canonical = JSON.stringify(sortKeys(es));
  assert.strictEqual(sha(canonical), "bd5a8c8eca6d9c36fe4105b69a383db84e9ce25df056fd68c88c554c1000f320");
  const html = readLF("site/layouts/shortcodes/modelar.html");
  const block = (open) => html.match(new RegExp(`<template ${open}>[\\s\\S]*?</template>`))[0];
  assert.strictEqual(sha(block('data-view="corridors"')), "df0b1ec1178e26f9735b56f1b1a5a1e78663089c5c188a547a49e0ede9c82427");
  assert.strictEqual(sha(block('data-pilot-intro="es"')), "677ec0f2e8e23bcb91e4bfbe58773d57cbdc0436ab3ac650acb7a5475b582ed4");
  assert.strictEqual(sha(block('data-pilot-notes="es"')), "9fda27b1ce087454719532bc6f6883f505b9911ba803b7c981025d15334e0091");
  assert.strictEqual(sha(readLF("site/static/js/modelar.js")), "da9e799ead0bd66ecaff0531a275d2b0a12678eb661771d7d76fac34b539aa5d");
  assert.strictEqual(es.view, "corridors");
});

test("the dynamic template reuses no id or data-layer of the corridors template", () => {
  const html = readLF("site/layouts/shortcodes/modelar.html");
  const block = (open) => html.match(new RegExp(`<template ${open}>[\\s\\S]*?</template>`))[0];
  const marks = (text) => new Set([...text.matchAll(/\b(?:id|data-layer|data-select)="([^"]+)"/g)].map((m) => m[1]));
  const dyn = block('data-view="dynamic"');
  assert.doesNotMatch(dyn, /\bid="/);
  const corridors = marks(block('data-view="corridors"'));
  for (const name of marks(dyn)) assert.ok(!corridors.has(name), name);
});

function sortKeys(value) {
  if (Array.isArray(value)) return value.map(sortKeys);
  if (value && typeof value === "object") return Object.fromEntries(Object.keys(value).sort().map((k) => [k, sortKeys(value[k])]));
  return value;
}

test("criteria presets: the Petrobras preset selects zero on SP-1c and mirrors the Python rule", () => {
  const table = JSON.parse(read("site/static/modelar/engine/criteria/sp.json"));
  const preset = contractOf("sp").criteria_presets.find((p) => p.name === "petrobras-criteria");
  assert.deepStrictEqual(preset.rules.trunks, ["GASBOL", "OSBRA"]);
  const none = core.selectByCriteria(table.rows, preset.rules, "central");
  assert.strictEqual(none.selected.length, 0);
  assert.ok(core.selectByCriteria(table.rows, preset.rules, "high").selected.length > 0);
  const relaxed = core.selectByCriteria(table.rows, { ...preset.rules, min_supply_kt_per_year: 150 }, "central");
  assert.ok(relaxed.selected.length > 0 && relaxed.lineKm > 0);
  // Strict comparison and a missing distance is never zero.
  const rows = [{ facility_id: "a", supply_central_kt: 200, dist_gasbol_km: 10 }, { facility_id: "b", supply_central_kt: 201, dist_gasbol_km: null }];
  const out = core.selectByCriteria(rows, { min_supply_kt_per_year: 200, max_distance_to_right_of_way_km: 100, trunks: ["GASBOL"] }, "central");
  assert.strictEqual(out.selected.length, 0);
  assert.strictEqual(out.withoutDistance, 1);
});

test("the network scope control feeds an engine option and defaults to the fast reference routes", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const scope = controls.find((c) => c.id === "network_scope");
  assert.deepStrictEqual(scope.options, ["reference_routes", "all_routes"]);
  assert.strictEqual(scope.default, "reference_routes");
  assert.ok(core.MODEL_OPTIONS.includes(scope.target.key));
  const values = { ...core.defaultValues(controls), network_scope: "all_routes" };
  assert.strictEqual(core.toRunRequest(controls, values).params.options.network_scope, "all_routes");
  assert.strictEqual(core.defaultValues(controls).configs.includes("a"), false); // a stays selectable
  assert.ok(controls.find((c) => c.id === "configs").options.includes("a"));
});

test("cost facts: trunk and branch km, currency and base year, annualised and partial", () => {
  const a = {
    level1: {
      pipeline_km_trunk: 15.9, pipeline_km_branch: 9491.6,
      objective: { total: 1, currency: "USD", base_year: 2024, per: "year", kind: "annualized", partial: true },
    },
  };
  assert.deepStrictEqual(core.costFacts(a), { trunkKm: 15.9, branchKm: 9491.6, currencyYear: "USD · 2024", kind: "anualizado (por ano), parcial" });
  const bare = core.costFacts({ level1: { objective: { total: 1 } } });
  assert.strictEqual(bare.trunkKm, null);
  assert.strictEqual(bare.currencyYear, "—");
});

test("the CSV carries trunk, branch and cost kind", () => {
  const record = {
    pilot_id: "sp", name: "n", created: "2026-12-15T00:00:00Z", request: { preset: "W1-ibge", params: {} }, values: {},
    result: { seal: { selo: [] }, alternatives: [alt("b", 5, { level1: { objective: { total: 5, currency: "USD", base_year: 2024, kind: "annualized", partial: false }, pipeline_km: 10, pipeline_km_trunk: 3, pipeline_km_branch: 7, delivered_kt_per_year: 1, cost_per_t: 1 } })] },
  };
  const [header, row] = core.toCsv(record).trim().split("\n");
  assert.ok(header.includes("pipeline_km_trunk,pipeline_km_branch,cost_kind,cost_partial"));
  assert.ok(row.includes(",10,3,7,annualized,false,"));
});
