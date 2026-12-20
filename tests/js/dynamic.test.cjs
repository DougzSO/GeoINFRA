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

  test(`${id}: no configuration is marked by default, so Calcular stays disabled until one is`, () => {
    const { controls } = core.buildControls(contractOf(id), costParams);
    const values = core.defaultValues(controls);
    assert.deepStrictEqual(values.configs, []);
    assert.strictEqual(core.canCalculate(values), false);
    assert.strictEqual(core.canCalculate({ ...values, configs: ["b"] }), true);
    assert.strictEqual(core.canCalculate({}), false);
    assert.strictEqual(core.originOf(controls.find((c) => c.id === "configs"), []), "PADRÃO DO MOTOR"); // empty is the default, not an edit
  });

  test(`${id}: marking configurations puts exactly them in the request, in the panel order`, () => {
    const { controls } = core.buildControls(contractOf(id), costParams);
    const request = core.toRunRequest(controls, { ...core.defaultValues(controls), configs: ["b", "c", "d", "e"] });
    // Both pilots allow the shared networks b and c (ADR-0028) and the truck ones d and e
    // (road mode enabled, HIPÓTESE); ES allows a to e since ADR-0036 (it allowed only a in ADR-0030).
    // The second MILP solve of the multiple-optima check stays off unless the user asks (ADR-0028);
    // delivery by shortfall penalty (HIPÓTESE) so no preset leaves the equality infeasible.
    assert.deepStrictEqual(request.params, {
      configs: ["b", "c", "d", "e"],
      options: { multiple_optima_check: false, shortfall_penalty_per_kt: core.DEFAULT_SHORTFALL_PENALTY },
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
  assert.deepStrictEqual(es.find((c) => c.id === "configs").options, ["a", "b", "c", "d", "e"]); // ADR-0036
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
  assert.deepStrictEqual(params.options, { multiple_optima_check: false, shortfall_penalty_per_kt: core.DEFAULT_SHORTFALL_PENALTY, supply_case: "high", variant: "low", cost_overrides: { "PIPE-OM": 0.03 } });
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

test("the selection is the marked rows with a solution; with none, the lowest LCOT, flagged", () => {
  const cheapTotal = alt("a", 1);
  cheapTotal.level1.cost_per_t = 9;
  const cheapLcot = alt("b", 2);
  const none = { id: "c", status: "infeasible" };
  const ranked = [cheapTotal, cheapLcot, none];
  const ids = (sel) => sel.alts.map((a) => a.id);
  const empty = core.effectiveSelection(ranked, new Set());
  assert.deepStrictEqual([ids(empty), empty.auto], [["b"], true]);
  const two = core.effectiveSelection(ranked, new Set(["a", "b", "c"]));
  assert.deepStrictEqual([ids(two), two.auto], [["a", "b"], false]);
  assert.deepStrictEqual(core.effectiveSelection([none], new Set(["c"])).alts, []);
  assert.strictEqual(new Set(["a", "b", "c", "d", "e"].map(core.altColor)).size, 5);
});

test("solver facts: time, gap reached and why it stopped", () => {
  assert.deepStrictEqual(core.solverFacts({ status: "optimal", solver: { seconds: 0.5, mip_gap: 0 } }), { seconds: 0.5, gap: 0, stop: "ótimo provado" });
  assert.strictEqual(core.solverFacts({ status: "feasible_not_proven", solver: { seconds: 60, mip_gap: 0.02 } }).stop, "limite de tempo");
  assert.deepStrictEqual(core.solverFacts({ id: "b" }), { seconds: null, gap: null, stop: "não informado" });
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

// ---- ES stays as published (values pinned from commit 7ce2da0; re-pinned 2026-12-16) ----
// 2026-12-16 (ADR-0036): ES opens on the dynamic view. The pin ignores the fields that changed on
// purpose (view, view_tabs, indicators_view, modules, runs, explainer, modes, case_document); the
// corridors data fields, the corridors template, intro, notes and modelar.js stay pinned.
// 2026-12-16 (readable page): ES data is unchanged. Presentation changed on purpose: the long
// warning moved verbatim into the collapsed "Sobre este caso de estudo" block (notes template),
// the intro became one line, the side panel is a <details>. The registry pin below ignores the two
// presentation fields added that day (modes, case_document); modes is checked against pilot.yaml in
// tests/test_pilots.py.
// 2026-12-16 (map always works): the registry pin changed only by `bounds` (the ES state outline,
// rounded outwards, so the dynamic map has a view without the engine); modelar.js changed on purpose
// (view and filters exist on mount, safe state(), unmount, ADI line looked up in the notes block);
// the corridors data, template, intro and notes pins are untouched.
test("ES: registry entry, corridors view and texts are identical to the published ones", () => {
  const es = registry.pilots.find((p) => p.id === "es");
  const { modes, case_document, view, view_tabs, indicators_view, modules, runs, explainer, ...data } = es;
  assert.ok(modes && case_document && explainer && runs);
  assert.deepStrictEqual(view_tabs.map((t) => t.view), ["dynamic", "corridors", "od"]);
  assert.strictEqual(indicators_view, "corridors");
  assert.ok(modules.includes("corridors") && modules.includes("routing_runs"));
  const canonical = JSON.stringify(sortKeys(data));
  assert.strictEqual(sha(canonical), "7b23d7a89ce0d7e2adcc799d9b0f2c2d272728393dce22087f52df533f55b3c7");
  const html = readLF("site/layouts/shortcodes/modelar.html");
  const block = (open) => html.match(new RegExp(`<template ${open}>[\\s\\S]*?</template>`))[0];
  assert.strictEqual(sha(block('data-view="corridors"')), "f19c2add189235aab47cc703b2e0b0c1bb3e2d9c5043917d95314914cb2200b1");
  assert.strictEqual(sha(block('data-pilot-intro="es"')), "07c2494611349961e8c990e9c5cf0bffcf2152cea4c299a0f024c84b6ba21718");
  assert.strictEqual(sha(block('data-pilot-notes="es"')), "0bbbf4f9734e3e257a29692da871848299976fa41e6942234d41a078e06d850c");
  // the warning text itself, word for word, still reaches the page (inside the about block)
  assert.match(block('data-pilot-notes="es"'), /Nenhum está construído, autorizado, em operação ou demonstrado como viável, e não há traçado de engenharia, custo nem otimização\. “Requer avaliação específica” indica que há pontos a examinar; <strong>não significa impedimento legal nem inviabilidade ambiental<\/strong>\. Nenhum traçado é localização preferencial: os pesos não são calibrados e mudar seus valores muda o caminho\. Esta triagem não é parecer jurídico\./);
  assert.strictEqual(sha(readLF("site/static/js/modelar.js")), "2136b734f35fc4c652fcd893ed9fa30eac804c74e6de15505ea1565e1d658db7");
  assert.strictEqual(view, "dynamic"); // ADR-0036; the corridors view is the second tab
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
  assert.deepStrictEqual(core.defaultValues(controls).configs, []); // none marked; a stays selectable
  assert.ok(controls.find((c) => c.id === "configs").options.includes("a"));
});

test("cost facts: trunk and branch km, currency and base year, annualised and partial", () => {
  const a = {
    status: "optimal",
    level1: {
      pipeline_km_trunk: 15.9, pipeline_km_branch: 9491.6,
      objective: { total: 1, currency: "USD", base_year: 2024, per: "year", kind: "annualized", partial: true },
    },
  };
  assert.deepStrictEqual(core.costFacts(a), { trunkKm: 15.9, branchKm: 9491.6, currencyYear: "USD · 2024", kind: "anualizado (por ano), parcial" });
  const bare = core.costFacts({ status: "optimal", level1: { objective: { total: 1 } } });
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

// ---- every engine status is readable and never breaks a reader (skeleton of netopt._unsolved_*) ----
const unsolved = (status, extra = {}) => ({
  id: "b", name: "rede compartilhada", status, warnings: ["x"], solver: { network_scope: "reference_routes", mip_gap: null },
  level1: {
    status_reason: status === "infeasible" ? "sem solução viável: meta de igualdade" : status === "no_solution_in_time" ? "limite de tempo" : null,
    objective: { total: null, transport_cost: null, network_cost: null, direct_leg_cost: null, shortfall_penalty_cost: null, currency: "USD", base_year: 2024, per: "year", kind: "annualized", partial: true },
    delivered_kt_per_year: null, target_kt_per_year: null, delivery_rule: "equality", unserved_kt_per_year: null, cost_per_t: null,
    decisions: null, pipeline_km: null, pipeline_km_trunk: null, pipeline_km_branch: null, pipeline_km_by_class: null,
    territorial: { evaluated: false, exposed_km: null, crossings: null }, multiple_optima: { checked: false },
  },
  level2: { sources: [{ source: "s1", supply_kt: 5, decision: "excluded", reason: "alternativa sem solução" }], edges: [], legs: [] },
  geojson: { type: "FeatureCollection", features: [] }, balance: { closed: null, note: "sem solução para conferir", delivered_kt: null },
  ...extra,
});

test("statusInfo: every status has a label, the engine's reason and a suggestion; none breaks", () => {
  const request = { preset: "W2-ibge", params: { configs: ["b"] } };
  const bad = core.statusInfo(unsolved("infeasible"), request);
  assert.strictEqual(bad.label, "inviável");
  assert.match(bad.reason, /igualdade/);
  const text = bad.tips.join(" ");
  assert.match(text, /penalidade de déficit/);
  assert.match(text, /todas as rotas/);
  assert.match(text, /outro preset/);
  // with the penalty already on and all routes, only the preset is left to try
  const tried = core.statusInfo(unsolved("infeasible", { solver: { network_scope: "all_routes" } }),
    { preset: "W2-ibge", params: { options: { shortfall_penalty_per_kt: 1e6 } } });
  assert.deepStrictEqual(tried.tips.length, 1);
  const slow = core.statusInfo(unsolved("no_solution_in_time"), request);
  assert.strictEqual(slow.label, "sem solução no limite de tempo");
  assert.match(slow.tips.join(" "), /limite de tempo/);
  const open = core.statusInfo(unsolved("feasible_not_proven", {
    solver: { mip_gap: 0.04 },
    level1: { ...unsolved("optimal").level1, objective: { ...unsolved("optimal").level1.objective, total: 10 } },
  }), request);
  assert.strictEqual(open.label, "viável, ótimo não provado");
  assert.match(open.reason, /4\.0 %/);
  assert.strictEqual(core.statusInfo(alt("a", 5), request), null); // a proven optimum needs no note
  // statuses the page does not know, and a result with no alternative at all
  assert.strictEqual(core.statusInfo({ id: "z", status: "banana" }, request).known, false);
  assert.match(core.statusInfo({ id: "z" }, request).label, /ausente/);
  assert.ok(core.statusInfo(undefined, request).label);
  // an "optimal" without a total is not trusted
  assert.ok(core.statusInfo(unsolved("optimal"), request));
});

test("an alternative without a solution gives no cost, km, flow, scale or ranking advantage", () => {
  const good = alt("a", 5);
  const alts = ["infeasible", "no_solution_in_time", "banana"].map((s) => unsolved(s, { id: s }));
  const result = { alternatives: [alts[0], good, alts[1], alts[2]] };
  assert.strictEqual(core.rank(result, "objective")[0].id, "a");
  assert.strictEqual(core.rank(result, "cost_per_t")[0].id, "a");
  const withNoPerT = { alternatives: [alts[0], good] };
  assert.strictEqual(core.rank(withNoPerT, "objective").at(-1).id, "infeasible");
  for (const a of alts) {
    assert.strictEqual(core.hasSolution(a), false);
    assert.strictEqual(core.decompose(a, [], {}), null);
    assert.deepStrictEqual(core.outOfDomain(a), ["x"].filter((w) => /^fora do domínio/.test(w)));
    const facts = core.costFacts(a);
    assert.strictEqual(facts.trunkKm, null);
    assert.strictEqual(facts.branchKm, null);
    assert.deepStrictEqual(core.effectiveSelection([good, a], new Set([a.id])).alts, [good]);
    assert.doesNotThrow(() => core.sourcesOfLevel2(a, 5));
  }
  // skeleton fields absent altogether (an older saved run) still cannot throw
  for (const bare of [{ id: "b", status: "infeasible" }, { id: "b" }, { id: "b", status: "optimal", level1: {} }]) {
    assert.doesNotThrow(() => core.rank({ alternatives: [bare, good] }, "objective"));
    assert.doesNotThrow(() => core.costFacts(bare));
    assert.doesNotThrow(() => core.statusInfo(bare, { params: {} }));
    assert.doesNotThrow(() => core.toCsv({ pilot_id: "sp", request: { preset: "p", params: {} }, result: { alternatives: [bare, good] } }));
    assert.doesNotThrow(() => core.compareRuns({ result: { alternatives: [bare] } }, { result: { alternatives: [good] } }));
  }
});

test("CSV and comparison carry the status and the reason, with empty figures", () => {
  const record = { pilot_id: "sp", name: "n", created: "2026-12-15T00:00:00Z", request: { preset: "W2-ibge", params: {} }, values: {},
    result: { seal: { selo: [] }, alternatives: [unsolved("infeasible")] } };
  const [header, row] = core.toCsv(record).trim().split("\n");
  assert.ok(header.includes("status_reason"));
  assert.match(row, /infeasible/);
  assert.match(row, /sem solução viável: meta de igualdade/);
  const diff = core.compareRuns(record, { result: { alternatives: [alt("b", 5)] } });
  assert.strictEqual(diff.rows[0].a, null);
  assert.strictEqual(diff.rows[0].delta, null);
});

test("the page opens on all SP-1c sources; Petrobras stays available but is not the default", () => {
  const presets = contractOf("sp").criteria_presets;
  assert.ok(presets.some((p) => p.name === "petrobras-criteria"));
  assert.strictEqual(core.defaultCriteriaPreset(presets).name, "all-sp1c-sources");
  assert.strictEqual(core.defaultCriteriaPreset([{ name: "x", rules: { a: 1 } }]).name, "x");
  assert.strictEqual(core.defaultCriteriaPreset([]), null);
});

test("an empty penalty field means delivery as an equality; the default sends the declared hypothesis", () => {
  const { controls } = core.buildControls(contractOf("sp"), costParams);
  const values = core.defaultValues(controls);
  const penalty = controls.find((c) => c.id === "shortfall_penalty_per_kt");
  assert.strictEqual(penalty.origin, "HIPÓTESE");
  assert.strictEqual(core.originOf(penalty, values.shortfall_penalty_per_kt), "HIPÓTESE");
  assert.strictEqual(core.toRunRequest(controls, values).params.options.shortfall_penalty_per_kt, core.DEFAULT_SHORTFALL_PENALTY);
  values.shortfall_penalty_per_kt = null;
  assert.ok(!("shortfall_penalty_per_kt" in core.toRunRequest(controls, values).params.options));
  values.shortfall_penalty_per_kt = 5;
  assert.strictEqual(core.originOf(penalty, 5), "USUÁRIO");
});

test("modal and LCOT: the modal comes from the decisions, the LCOT from the engine's cost per tonne", () => {
  const solved = (id, decisions, perT) => ({ id, status: "optimal", level1: { objective: { total: 10 }, decisions, cost_per_t: perT } });
  assert.deepStrictEqual(core.modalsOf(solved("c", { pipeline: 4, excluded: 2 }, 5)), ["duto"]);
  assert.deepStrictEqual(core.modalsOf(solved("d", { pipeline: 3, road: 1 }, 5)), ["duto", "rodoviário (caminhão)"]);
  assert.deepStrictEqual(core.modalsOf({ id: "e", status: "infeasible", level1: {} }), ["rodoviário (caminhão)"]);
  assert.deepStrictEqual(core.modalsOf({ id: "b", status: "infeasible" }), ["duto"]);
  assert.strictEqual(core.lcotOf(solved("a", { pipeline: 1 }, 12.5)), 12.5);
  assert.strictEqual(core.lcotOf(solved("a", { pipeline: 1 }, null)), null);
  assert.strictEqual(core.lcotOf({ id: "a", status: "infeasible", level1: { cost_per_t: 3 } }), null);
});

test("modal per source: summary counts, single-modal explanation and LCOT x distance points", () => {
  const src = (source, decision, kt, perT, extra = {}) => ({ source, decision, supply_kt: kt, cost_per_t: perT, total_cost: perT * kt * 1000, ...extra });
  const mixed = { id: "d", status: "optimal", level1: { objective: { total: 1, currency: "USD", base_year: 2024 }, decisions: { pipeline: 2, road: 1 }, cost_per_t: 5 },
    level2: { sources: [src("A", "pipeline", 100, 30, { mean_haul_km: 80 }), src("B", "pipeline", 50, 40, { mean_haul_km: 120 }), src("C", "road", 20, 10, { km: 150 }), { source: "X", decision: "excluded", supply_kt: null }] } };
  const summary = core.modalSummary(mixed);
  assert.deepStrictEqual(summary.map((s) => [s.mode, s.plants, s.kt]), [["pipeline", 2, 150], ["road", 1, 20]]);
  assert.ok(Math.abs(summary[0].meanKm - (80 * 100 + 120 * 50) / 150) < 1e-9);
  assert.strictEqual(core.singleModalNote(mixed, { alternatives: [mixed] }), null); // two modals: nothing to explain
  const scope = { compared: ["pipeline", "road"], declared: true, modes: {
    pipeline: { included: ["duto"], missing: ["compressão", "condicionamento"] },
    road: { included: ["frete", "liquefação"], missing: ["condicionamento", "terminais"] } } };
  const onlyTruck = { id: "d", status: "optimal", level1: { scope, objective: { total: 1, currency: "USD", base_year: 2024 }, decisions: { road: 2 }, cost_per_t: 6 },
    level2: { sources: [src("C", "road", 20, 10, { km: 150 }), src("D", "road", 30, 12, { km: 200 })] } };
  const b = { id: "b", status: "optimal", level1: { objective: { total: 1, currency: "USD", base_year: 2024 }, decisions: { pipeline: 2 }, cost_per_t: 90 }, level2: { sources: [] } };
  const note = core.singleModalNote(onlyTruck, { alternatives: [onlyTruck, b] });
  assert.ok(/um só modal/.test(note) && /transferência de contexto/.test(note) && /compressão \(falta em: duto\)/.test(note) && /b 90/.test(note));
  // no chosen-modal result without both scopes declared
  assert.strictEqual(core.singleModalNote({ ...onlyTruck, level1: { ...onlyTruck.level1, scope: { ...scope, declared: false } } }, { alternatives: [] }), null);
  assert.deepStrictEqual(core.scopeMismatch([onlyTruck]), ["compressão (falta em: duto)", "terminais (falta em: caminhão)"]);
  assert.strictEqual(core.scopeLines(onlyTruck).length, 2);
  assert.strictEqual(core.singleModalNote({ ...onlyTruck, id: "e" }, { alternatives: [] }), null);
  const points = core.lcotDistancePoints([mixed]);
  assert.deepStrictEqual(points.map((p) => [p.source, p.mode, p.km, p.lcot]), [["A", "pipeline", 80, 30], ["B", "pipeline", 120, 40], ["C", "road", 150, 10]]);
});

test("cost curve by plant: cheapest first, widths add up to the delivered kt, order follows the metric", () => {
  const src = (source, decision, kt, perT) => ({ source, decision, supply_kt: kt, cost_per_t: perT, total_cost: perT * kt * 1000 });
  const chosen = { id: "d", status: "optimal", level1: { objective: { total: 1 }, delivered_kt_per_year: 170.5 },
    level2: { sources: [src("A", "pipeline", 100, 30), src("B", "road", 50.5, 40), src("C", "road", 20, 45), { source: "X", decision: "excluded", supply_kt: 9 }, { source: "Y", decision: "excluded", supply_kt: null }] } };
  for (const metric of ["lcot", "annual"]) {
    const { steps, totalKt } = core.supplyCurve(chosen, metric);
    const values = steps.map((s) => s.value);
    assert.deepStrictEqual(values, [...values].sort((a, b) => a - b), metric);
    assert.ok(Math.abs(steps.reduce((sum, s) => sum + (s.x1 - s.x0), 0) - chosen.level1.delivered_kt_per_year) < 1e-9, metric);
    assert.strictEqual(totalKt, chosen.level1.delivered_kt_per_year);
    steps.slice(1).forEach((s, i) => assert.strictEqual(s.x0, steps[i].x1));
  }
  assert.deepStrictEqual(core.supplyCurve(chosen, "lcot").steps.map((s) => s.source), ["A", "B", "C"]);
  assert.deepStrictEqual(core.supplyCurve(chosen, "annual").steps.map((s) => s.source), ["C", "B", "A"]);
  assert.deepStrictEqual(core.supplyCurve({ ...chosen, status: "infeasible" }, "lcot"), { steps: [], totalKt: 0 });
});

test("plants by source node: a node may hold more than one plant; unmapped plants are left out", () => {
  const plant = (plant_id, name, lon) => ({ properties: { plant_id, name }, geometry: { coordinates: [lon, -22] } });
  const out = core.plantsByNode([plant("p1", "Um", -48), plant("p2", "Dois", -47), plant("p3", "Fora", -46)], { p1: "N1", p2: "N1" }, "plant_id", "name");
  assert.deepStrictEqual([...out], [["N1", { names: ["Um", "Dois"], points: [[-22, -48], [-22, -47]] }]]);
});
