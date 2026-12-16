/* Modelar "dynamic" view: pure logic (no DOM), shared by the page and by the Node tests.
 *
 * Controls are built from the pilot contract (pilots/<id>.json, compiled from pilot.yaml)
 * and from cost-parameters.json. Every control names the engine key it feeds
 * (`target`), so a test can prove that no control is an orphan.
 *
 * Classes: instant (re-renders the last result, no engine call), fast (an engine option:
 * needs Calcular), preset (chooses the spatial graph or the configurations: needs Calcular).
 * Result = screening alternatives, never an approved route.
 */
(function (root) {
  "use strict";

  // Mirror of geoinfra.engine.COST_OPTIONS / MODEL_OPTIONS (tests/js/dynamic.test.cjs checks it against engine.py).
  const COST_OPTIONS = ["k", "variant", "target_year", "target_currency", "cost_overrides", "include_liquefaction"];
  const MODEL_OPTIONS = [
    "supply_case", "supply_override_kt", "target_kt", "shortfall_penalty_per_kt",
    "reference_reduction", "allocation", "network_scope", "max_branch_km", "time_limit_s", "mip_rel_gap", "multiple_optima_check",
  ];
  // Keys of the view state that the renderer reads (instant controls).
  const VIEW_KEYS = ["sort_by", "map_metric", "level2_rows"];
  // Configurations of geoinfra.netopt.CONFIGS. The defaults are the shared-network ones, b and c
  // on the reference routes (ADR-0028), plus the truck ones, d and e, when the pilot enables the
  // road mode (they solve in seconds); a stays available for comparison.
  const CONFIG_NAMES = {
    a: "rotas independentes (comparação)",
    b: "rede compartilhada (rotas de referência)",
    c: "ramais até a faixa + tronco pela faixa de referência ({reference})",
    d: "misto (rede, caminhão ou ferrovia), por MILP",
    e: "só caminhão",
  };
  // No configuration is marked on load (nothing is calculated until the user marks one and clicks
  // Calcular), whatever the pilot: the page never decides which networks to run.
  const DEFAULT_CONFIGS = [];

  /* Name of the pilot's reference infrastructure, from its contract (pilot.yaml:
   * reference_infrastructure.pipelines[].id). No pilot is named in this file. */
  function referenceIds(contract) {
    const pipelines = (contract && contract.reference_infrastructure && contract.reference_infrastructure.pipelines) || [];
    return pipelines.map((p) => p.id).filter(Boolean);
  }
  function referenceLabel(contract) {
    const ids = referenceIds(contract);
    return ids.length ? ids.join("/") : "infraestrutura de referência do piloto";
  }
  // CONFIG_NAMES with the reference infrastructure of this pilot filled in.
  function configLabels(contract) {
    const label = referenceLabel(contract);
    return Object.fromEntries(Object.entries(CONFIG_NAMES).map(([key, text]) => [key, text.replace("{reference}", label)]));
  }
  // Candidate edges of the network configurations (geoinfra.netopt.SCOPES).
  const SCOPE_LABELS = {
    reference_routes: "só rotas de referência (R0): rápida, ótimo provado",
    all_routes: "todas as rotas do grafo: lenta, pode não provar o ótimo no limite de tempo",
  };
  const ENGINE_DEFAULT = "PADRÃO DO MOTOR";
  /* HIPÓTESE (no source): 1,000,000 currency units per kt = 1,000 per t, roughly ten times the mean
   * cost per tonne measured on the SP base preset. Large enough that serving a source is always
   * preferred when the network can carry it; the delivery equality stays an option (empty field). */
  const DEFAULT_SHORTFALL_PENALTY = 1000000;
  const USER = "USUÁRIO";

  const GROUPS = {
    scenario: "Cenário",
    model: "Modelo e solver",
    cost: "Base de custo",
    view: "Exibição",
  };

  // A run needs at least one marked configuration: Calcular is disabled otherwise.
  function canCalculate(values) {
    return Array.isArray(values && values.configs) && values.configs.length > 0;
  }

  function overrideGroup(id) {
    if (id.startsWith("PIPE-")) return "Parâmetros de dutos (literatura e hipóteses)";
    if (id.startsWith("TRUCK") || id.startsWith("RAIL") || id.startsWith("LIQ")) return "Parâmetros de caminhão e ferrovia";
    return "Outros parâmetros de custo";
  }

  /* contract: compiled pilot.yaml; costParams: cost-parameters.json.
   * Returns { controls, notIncluded, presets }. */
  function buildControls(contract, costParams) {
    const defaults = (costParams && costParams.defaults) || {};
    const controls = [];
    const add = (c) => controls.push({ step: "any", hint: "", ...c });

    const presets = ((contract && contract.spatial_presets) || [])
      .filter((p) => p.portal_graph !== false)
      .map((p) => ({ name: p.name, base: Boolean(p.base), note: p.note || "" }));
    if (presets.length) {
      const base = presets.find((p) => p.base) || presets[0];
      add({
        id: "preset", label: "Grafo espacial (preset)", group: "scenario", cls: "preset",
        kind: "select", options: presets.map((p) => p.name), default: base.name,
        unit: "—", origin: "CONTRATO DO PILOTO", target: { type: "preset" },
        hint: "Rede de triagem pré-calculada do piloto.",
      });
    }
    const allowed = (contract && contract.portal_engine && contract.portal_engine.allowed_configs) || Object.keys(CONFIG_NAMES);
    add({
      id: "configs", label: "Configurações de rede", group: "scenario", cls: "preset",
      kind: "configs", options: allowed.filter((a) => CONFIG_NAMES[a]), labels: configLabels(contract),
      default: [...DEFAULT_CONFIGS],
      unit: "—", origin: ENGINE_DEFAULT, target: { type: "configs" },
      hint: "Nenhuma vem marcada: marque uma ou mais e clique em Calcular. b e c resolvem em menos de 2 s nas rotas de referência; a (rotas independentes) serve de comparação.",
    });
    add({
      id: "supply_case", label: "Cenário de oferta", group: "scenario", cls: "fast", kind: "select",
      options: ["low", "central", "high"], default: "central", unit: "cenário anual (kt CO₂/ano)",
      origin: (contract && contract.sources && contract.sources.origin) || ENGINE_DEFAULT, target: { type: "option", key: "supply_case" },
    });
    add({
      id: "variant", label: "Variante de custo de duto (baixo, central, alto)", group: "scenario", cls: "fast",
      kind: "select", options: ["low", "central", "high"], default: "central", unit: "variante da literatura",
      origin: "LITERATURA", target: { type: "option", key: "variant" },
    });
    add({
      id: "target_kt", label: "Meta de entrega", group: "model", cls: "fast", kind: "number", min: 0,
      default: null, unit: "kt CO₂/ano", origin: ENGINE_DEFAULT, target: { type: "option", key: "target_kt" },
      hint: "Vazio: todas as fontes atendíveis.",
    });
    add({
      id: "shortfall_penalty_per_kt", label: "Penalidade de déficit", group: "model", cls: "fast", kind: "number",
      min: 0, default: allowed.some((a) => a === "b" || a === "c") ? DEFAULT_SHORTFALL_PENALTY : null, unit: "moeda do cálculo por kt", origin: "HIPÓTESE",
      alwaysSend: true, target: { type: "option", key: "shortfall_penalty_per_kt" },
      hint: "Valor padrão = HIPÓTESE de triagem, sem fonte (grande o bastante para que atender uma fonte seja sempre preferível): "
        + "permite entregar menos que a oferta quando a rede não comporta tudo, em vez de ficar inviável. "
        + "Vazio: entrega obrigatória (igualdade); pode sair inviável.",
    });
    add({
      id: "reference_reduction", label: "Redução de custo na infraestrutura de referência", group: "model",
      cls: "fast", kind: "number", min: 0, max: 0.99, step: 0.05, default: 0, unit: "fração (0 a <1)",
      origin: ENGINE_DEFAULT, target: { type: "option", key: "reference_reduction" },
    });
    add({
      id: "max_branch_km", label: "Distância máxima do ramal até a faixa (c)", group: "model", cls: "fast",
      kind: "number", min: 0, default: null, unit: "km", origin: ENGINE_DEFAULT,
      target: { type: "option", key: "max_branch_km" },
      hint: "Vazio: sem limite. Fontes cujo ramal até a faixa de referência passa do limite ficam fora da rede c.",
    });
    add({
      id: "allocation", label: "Rateio do custo da rede compartilhada", group: "model", cls: "fast", kind: "select",
      options: ["flow_km", "flow"], default: "flow_km", unit: "regra", origin: ENGINE_DEFAULT,
      target: { type: "option", key: "allocation" },
    });
    add({
      id: "network_scope", label: "Trechos candidatos da rede (b, c)", group: "model", cls: "fast", kind: "select",
      options: Object.keys(SCOPE_LABELS), labels: SCOPE_LABELS, default: "reference_routes", unit: "escopo",
      origin: ENGINE_DEFAULT, target: { type: "option", key: "network_scope" },
      hint: "A versão completa é lenta: o limite de tempo abaixo vale e o resultado pode sair como ótimo não provado.",
    });
    add({
      id: "time_limit_s", label: "Limite de tempo do solver", group: "model", cls: "fast", kind: "number", min: 1,
      default: 60, unit: "s", origin: ENGINE_DEFAULT, target: { type: "option", key: "time_limit_s" },
    });
    add({
      id: "mip_rel_gap", label: "Gap relativo do MILP", group: "model", cls: "fast", kind: "number", min: 0, max: 1,
      step: 0.001, default: 0.01, unit: "fração", origin: ENGINE_DEFAULT,
      target: { type: "option", key: "mip_rel_gap" },
    });
    add({
      id: "multiple_optima_check", label: "Verificar ótimos múltiplos", group: "model", cls: "fast", kind: "bool",
      default: false, unit: "—", origin: ENGINE_DEFAULT, target: { type: "option", key: "multiple_optima_check" },
    });
    add({
      id: "k", label: "Número de classes de capacidade de duto", group: "cost", cls: "fast", kind: "number",
      min: 1, max: 12, step: 1, default: defaults.classes_k ?? 6, unit: "classes", origin: ENGINE_DEFAULT,
      target: { type: "option", key: "k" },
    });
    add({
      id: "target_year", label: "Ano-base de harmonização", group: "cost", cls: "fast", kind: "number", step: 1,
      default: null, unit: "ano", origin: ENGINE_DEFAULT, target: { type: "option", key: "target_year" },
      hint: "Vazio: último ano completo das séries de índices.",
    });
    add({
      id: "target_currency", label: "Moeda", group: "cost", cls: "fast", kind: "select",
      options: defaults.currencies || ["USD", "BRL"], default: "USD", unit: "moeda", origin: ENGINE_DEFAULT,
      target: { type: "option", key: "target_currency" },
    });

    add({
      id: "include_liquefaction", label: "Caminhão: incluir liquefação (ZEP 2011, valor de navio, Europa, EUR 2009)",
      group: "cost", cls: "fast", kind: "bool", default: true, unit: "—", origin: "LITERATURA",
      target: { type: "option", key: "include_liquefaction" },
      hint: "Transferência de contexto: o valor é da cadeia de navio na Europa e é aplicado ao caminhão, sem efeito de escala. Não inclui terminais.",
    });

    const notIncluded = [];
    Object.entries((costParams && costParams.parameters) || {}).forEach(([id, p]) => {
      if (p.value === null || p.value === undefined) {
        notIncluded.push({ id, unit: p.unit, origin: p.origin, note: p.note || "" });
        return;
      }
      add({
        id: `override:${id}`, label: id, group: overrideGroup(id), cls: "fast", kind: "number",
        default: p.value, unit: p.unit, origin: p.origin, source: p.source_ref || "",
        base_year: p.base_year ?? null, note: p.note || "",
        target: { type: "override", key: id },
      });
    });

    [
      ["sort_by", "Ordenar alternativas por", "select", ["objective", "cost_per_t"], "objective", "critério"],
      ["map_metric", "Cor das linhas do mapa", "select", ["cost", "cost_per_km"], "cost", "métrica"],
      ["level2_rows", "Linhas do nível 2", "number", null, 25, "linhas"],
    ].forEach(([id, label, kind, options, def, unit]) => {
      add({
        id, label, group: "view", cls: "instant", kind, options: options || undefined, default: def, unit,
        origin: "EXIBIÇÃO", min: 5, step: 5, target: { type: "view", key: id },
      });
    });
    return { controls, notIncluded, presets };
  }

  function groupTitle(control) {
    return GROUPS[control.group] || control.group;
  }

  function defaultValues(controls) {
    return Object.fromEntries(controls.map((c) => [c.id, Array.isArray(c.default) ? [...c.default] : c.default]));
  }

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  function isEdited(control, value) {
    return !same(value, control.default);
  }

  /* Edited fields become origin USUÁRIO, in the panel and in the seal. */
  function originOf(control, value) {
    return control.cls === "instant" || !isEdited(control, value) ? control.origin : USER;
  }

  /* Values -> the exact arguments of ModelarEngine.run: { preset, params: { options?, configs } }. */
  function toRunRequest(controls, values) {
    // The multiple-optima check is a second MILP solve (about as long as the first, and
    // longer on the shared networks): the view leaves it off unless the user turns it on.
    const options = { multiple_optima_check: false };
    const overrides = {};
    let preset = null;
    let configs = [...DEFAULT_CONFIGS];
    controls.forEach((c) => {
      const value = values[c.id];
      if (c.target.type === "preset") preset = value;
      else if (c.target.type === "configs") configs = [...value];
      else if (c.target.type === "override") {
        if (isEdited(c, value) && Number.isFinite(Number(value))) overrides[c.target.key] = Number(value);
      } else if (c.target.type === "option") {
        const present = value !== null && value !== "" && value !== undefined;
        if ((c.alwaysSend || isEdited(c, value)) && present) {
          options[c.target.key] = c.kind === "number" ? Number(value) : value;
        }
      }
    });
    if (Object.keys(overrides).length) options.cost_overrides = overrides;
    const params = { configs };
    if (Object.keys(options).length) params.options = options;
    return { preset, params };
  }

  /* Engine keys the request uses: every one must be accepted by the engine. */
  function requestKeys(request) {
    return Object.keys(request.params.options || {});
  }

  function fingerprint(request) {
    return JSON.stringify([request.preset, request.params]);
  }

  /* The stale rule: only engine-bound controls matter; instant ones never do. */
  function isStale(lastFingerprint, request) {
    return lastFingerprint !== null && lastFingerprint !== fingerprint(request);
  }

  /* ---- results ---- */

  /* Statuses that carry a solution. Anything else (infeasible, no_solution_in_time, a status the
   * page does not know) has no figures: every reader goes through hasSolution(). */
  const SOLVED = ["optimal", "feasible_not_proven"];
  const STATUS_LABELS = {
    optimal: "ótimo",
    feasible_not_proven: "viável, ótimo não provado",
    infeasible: "inviável",
    no_solution_in_time: "sem solução no limite de tempo",
  };

  const objectiveTotal = (alt) => {
    const total = alt && alt.level1 && alt.level1.objective ? alt.level1.objective.total : null;
    return Number.isFinite(total) ? total : null;
  };
  function hasSolution(alt) {
    return !!alt && SOLVED.includes(alt.status) && objectiveTotal(alt) !== null;
  }
  const objectiveOf = (alt) => (objectiveTotal(alt) === null ? Infinity : objectiveTotal(alt));
  const perTOf = (alt) => (alt.level1 && Number.isFinite(alt.level1.cost_per_t) ? alt.level1.cost_per_t : Infinity);

  /* Readable text for an alternative without figures: label, the engine's reason and what to try.
   * Returns null only for a proven optimum; feasible_not_proven keeps its figures AND gets a note. */
  function statusInfo(alt, request) {
    if (alt && alt.status === "optimal" && hasSolution(alt)) return null;
    if (!alt) return { status: undefined, known: false, label: "alternativa ausente", reason: "o motor não devolveu a alternativa", tips: [] };
    const status = alt.status;
    const options = (request && request.params && request.params.options) || {};
    const solver = alt.solver || {};
    const scope = solver.network_scope || options.network_scope || "reference_routes";
    const penalty = Number.isFinite(options.shortfall_penalty_per_kt);
    const known = Object.prototype.hasOwnProperty.call(STATUS_LABELS, status);
    const label = known ? STATUS_LABELS[status] : `status desconhecido (${status === undefined ? "ausente" : status})`;
    const gap = alt.solver && Number.isFinite(alt.solver.mip_gap) ? ` (folga ${(100 * alt.solver.mip_gap).toFixed(1)} %)` : "";
    const reason = (alt.level1 && alt.level1.status_reason)
      || (status === "feasible_not_proven" ? `há solução, mas o ótimo não foi provado no limite de tempo${gap}; o custo é um limite superior`
        : alt.balance && alt.balance.note) || "o motor não informou o motivo";
    const tips = [];
    if (status === "infeasible" || !known) {
      if (!penalty) tips.push("Use a penalidade de déficit em vez da entrega obrigatória (igualdade): a rede pode entregar menos que a oferta.");
      if (scope !== "all_routes") tips.push("Use todas as rotas (Escopo da rede = todas as rotas): mais lenta, mas considera as rotas alternativas.");
      tips.push("Tente outro preset espacial (grafo).");
    } else if (status === "no_solution_in_time") {
      tips.push("Aumente o limite de tempo (resolvedor).");
      if (scope === "all_routes") tips.push("Volte às rotas de referência: reduz a rede e costuma resolver em segundos.");
      tips.push("Tente outro preset espacial (grafo).");
    } else if (status === "feasible_not_proven") {
      tips.push("Aumente o limite de tempo ou a folga aceita (mip_rel_gap) para provar o ótimo.");
    }
    return { status, known, label, reason, tips };
  }

  /* Alternatives that solved come first, ordered by the objective (or cost per t). */
  function rank(result, sortBy) {
    const key = sortBy === "cost_per_t" ? perTOf : objectiveOf;
    const solved = (a) => hasSolution(a);
    return [...(result.alternatives || [])].sort((a, b) => (solved(b) - solved(a)) || key(a) - key(b));
  }

  function paramValue(controls, values, id) {
    const c = controls.find((x) => x.id === `override:${id}`);
    return c ? Number(values[c.id]) : null;
  }

  /* Annualised CAPEX and OPEX, derived from the objective with the effective CRF and O&M
   * fractions (cost = capex x (CRF + OM)). Direct legs (truck, rail) are OPEX (unit rates).
   * A derivation from the parameters, not a separate engine output. */
  function decompose(alt, controls, values) {
    const o = alt.level1 && alt.level1.objective;
    if (!o || !hasSolution(alt)) return null;
    const crf = paramValue(controls, values, "PIPE-CRF");
    const om = paramValue(controls, values, "PIPE-OM");
    const network = o.network_cost || 0;
    const legs = o.direct_leg_cost || 0;
    const penalty = o.shortfall_penalty_cost || 0;
    if (!(crf >= 0) || !(om >= 0) || crf + om <= 0) {
      return { capex_annualized: null, opex: null, penalty, network, legs, derived: false };
    }
    return {
      capex_annualized: (network * crf) / (crf + om),
      opex: (network * om) / (crf + om) + legs,
      penalty, network, legs, derived: true,
    };
  }

  /* Alternatives may share a map colour scale only when they answer the same question. */
  function comparable(alts) {
    if (alts.length < 2) return { ok: true, reason: "" };
    const first = alts[0];
    if (alts.some((a) => !hasSolution(a))) return { ok: false, reason: "alguma alternativa não tem solução" };
    const o = first.level1.objective;
    for (const a of alts.slice(1)) {
      const p = a.level1.objective;
      if (a.status !== "optimal" || first.status !== "optimal") return { ok: false, reason: "alguma alternativa não é ótima" };
      if (p.currency !== o.currency || p.base_year !== o.base_year) return { ok: false, reason: "moeda ou ano-base diferentes" };
      const d1 = first.level1.delivered_kt_per_year;
      const d2 = a.level1.delivered_kt_per_year;
      if (Math.abs(d1 - d2) > 1e-6 * Math.max(1, d1)) return { ok: false, reason: "volumes entregues diferentes" };
      if (first.level1.delivery_rule !== a.level1.delivery_rule) return { ok: false, reason: "regras de entrega diferentes" };
    }
    return { ok: true, reason: "" };
  }

  const RAMP = ["#d9f0f3", "#8fd0da", "#3aa6bd", "#1c6f9a", "#0b3a66"]; // light cyan to navy

  function colorScale(values) {
    const finite = values.filter(Number.isFinite);
    const lo = Math.min(...finite);
    const hi = Math.max(...finite);
    const color = (v) => {
      if (!Number.isFinite(v) || !(hi > lo)) return RAMP[RAMP.length >> 1];
      const t = Math.min(1, Math.max(0, (v - lo) / (hi - lo)));
      return RAMP[Math.min(RAMP.length - 1, Math.floor(t * RAMP.length))];
    };
    return { lo, hi, color, ramp: RAMP };
  }

  const startsWithText = (text, prefix) => String(text).toLowerCase().startsWith(prefix);

  function outOfDomain(alt) {
    return (alt.warnings || []).filter((w) => startsWithText(w, "fora do domínio"));
  }

  function notIncluded(result) {
    return (result.warnings || []).filter((w) => startsWithText(w, "não incluído"));
  }

  function sourcesOfLevel2(alt, limit) {
    const rows = [...((alt.level2 && alt.level2.sources) || [])];
    rows.sort((a, b) => (b.total_cost || 0) - (a.total_cost || 0));
    return rows.slice(0, Math.max(1, limit | 0));
  }

  /* ---- export and comparison ---- */

  const csvCell = (v) => {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };

  /* What the table shows besides the amount: trunk and branch km, currency and base year, and
   * whether the cost is the annualised total of the system (never per tonne) and partial. */
  function costFacts(alt) {
    const l1 = alt.level1 || {};
    const o = l1.objective || {};
    const solved = hasSolution(alt);
    const kind = o.kind === "annualized" ? "anualizado (por ano)" : o.per === "year" ? "anualizado (por ano)" : "total";
    return {
      trunkKm: solved && Number.isFinite(l1.pipeline_km_trunk) ? l1.pipeline_km_trunk : null,
      branchKm: solved && Number.isFinite(l1.pipeline_km_branch) ? l1.pipeline_km_branch : null,
      currencyYear: o.currency ? `${o.currency} · ${o.base_year ?? "ano não informado"}` : "—",
      kind: `${kind}${o.partial ? ", parcial" : ""}`,
    };
  }

  /* Modal of an alternative: the transport modes of its source decisions (level 1 "decisions"),
   * never inferred from the map. Pipeline is the engine's own network; "excluded" is not a mode.
   * An alternative with no decisions (no solution) gets the modal its configuration declares. */
  const MODAL_LABELS = { pipeline: "duto", road: "rodoviário (caminhão)", truck: "rodoviário (caminhão)", rail: "ferroviário", waterway: "hidroviário" };
  const modalLabel = (mode) => MODAL_LABELS[mode] || String(mode);
  /* Declared scope of an alternative (level1.scope, ADR-0038): what each compared mode's cost
   * includes and lacks. A mixed alternative presents its chosen modal only when every compared
   * mode has a declared scope. */
  const SCOPE_NAMES = { pipeline: "duto", road: "caminhão", rail: "ferrovia" };
  const scopeOf = (alt) => (alt && alt.level1 && alt.level1.scope) || null;
  const scopeDeclared = (alt) => Boolean(scopeOf(alt) && scopeOf(alt).declared);
  function scopeLines(alt) {
    const scope = scopeOf(alt);
    if (!scope) return [];
    return scope.compared.map((m) => {
      const s = scope.modes[m];
      if (!s) return `${SCOPE_NAMES[m] || m}: escopo não declarado`;
      return `${SCOPE_NAMES[m] || m}: inclui ${s.included.join(", ")}; falta ${s.missing.join(", ")}`;
    });
  }
  /* Items missing in one mode and not in all of them, over every mode of the given alternatives
   * (mirror of geoinfra.netopt.scope_comparison). Empty when only one modal is involved. */
  function scopeMismatch(alts) {
    const modes = {};
    (alts || []).forEach((a) => Object.assign(modes, (scopeOf(a) || {}).modes || {}));
    const names = Object.keys(modes).sort();
    if (names.length < 2) return [];
    const items = [...new Set(names.flatMap((m) => modes[m].missing))].sort();
    return items
      .filter((i) => names.some((m) => !modes[m].missing.includes(i)))
      .map((i) => `${i} (falta em: ${names.filter((m) => modes[m].missing.includes(i)).map((m) => SCOPE_NAMES[m] || m).join(", ")})`);
  }
  const roadHasLiquefaction = (alt) => {
    const road = scopeOf(alt) && scopeOf(alt).modes.road;
    return Boolean(road && road.included.includes("liquefação"));
  };

  function modalsOf(alt) {
    const decisions = alt && alt.level1 && alt.level1.decisions;
    const modes = decisions ? Object.keys(decisions).filter((k) => k !== "excluded" && decisions[k] > 0) : [];
    if (modes.length) return modes.map(modalLabel);
    if (alt && alt.id === "e") return [modalLabel("road")];
    return [modalLabel("pipeline")];
  }
  /* Per modal of an alternative's sources (level 2): plants, kt/year, cost and kt-weighted mean km.
   * Only sources the engine served; "excluded" is not a modal. */
  function modalSummary(alt) {
    const rows = ((alt && alt.level2 && alt.level2.sources) || []).filter((r) => r.decision && r.decision !== "excluded");
    const by = new Map();
    rows.forEach((r) => {
      const km = Number.isFinite(r.km) ? r.km : Number.isFinite(r.mean_haul_km) ? r.mean_haul_km : null;
      const e = by.get(r.decision) || { mode: r.decision, label: modalLabel(r.decision), plants: 0, kt: 0, cost: 0, ktKm: 0, ktWithKm: 0 };
      e.plants += 1;
      e.kt += r.supply_kt || 0;
      e.cost += r.total_cost || 0;
      if (km !== null && r.supply_kt) { e.ktKm += km * r.supply_kt; e.ktWithKm += r.supply_kt; }
      by.set(r.decision, e);
    });
    return [...by.values()].map((e) => ({
      mode: e.mode, label: e.label, plants: e.plants, kt: e.kt, cost: e.cost,
      meanKm: e.ktWithKm ? e.ktKm / e.ktWithKm : null,
      lcot: e.kt ? e.cost / (e.kt * 1000) : null,
    }));
  }

  /* Why a mixed alternative (d) shows one modal only: said from the numbers of the same run, never
   * assumed. Null when the alternative has two or more modals, or is not d. */
  const number = (value, digits = 0) =>
    Number.isFinite(value) ? value.toLocaleString("pt-BR", { maximumFractionDigits: digits, minimumFractionDigits: digits }) : "—";
  function singleModalNote(alt, result) {
    if (!alt || alt.id !== "d" || !hasSolution(alt) || !scopeDeclared(alt)) return null;
    const summary = modalSummary(alt);
    if (summary.length !== 1) return null;
    const only = summary[0];
    const o = alt.level1.objective;
    const others = ((result && result.alternatives) || [])
      .filter((a) => ["b", "c", "e"].includes(a.id) && hasSolution(a) && a.level1.objective.currency === o.currency && a.level1.objective.base_year === o.base_year && lcotOf(a) !== null)
      .map((a) => `${a.id} ${number(lcotOf(a), 2)}`);
    return `d usou um só modal (${only.label}, ${only.plants} de ${only.plants} usinas atendidas). O MILP escolhe por usina o menor custo entre a rede compartilhada e o caminhão, e o caminhão saiu mais barato em todas: LCOT de d ${number(lcotOf(alt), 2)} ${o.currency}/t`
      + (others.length ? `; nas demais alternativas deste cálculo (${others.join("; ")})` : "")
      + `. Isto não prova que o caminhão é melhor: ${roadHasLiquefaction(alt) ? "a liquefação do caminhão é transferência de contexto (ZEP, 2011, navio, Europa)" : "o custo do caminhão exclui a liquefação"}. Escopo não equivalente: ${scopeMismatch([alt]).join("; ")}.`;
  }

  /* Points of the LCOT x distance chart: one per served source, x = km of the leg (truck) or of the
   * mean haul (pipeline), y = engine cost per tonne. */
  function lcotDistancePoints(alts) {
    const points = [];
    (alts || []).filter(hasSolution).forEach((alt) => {
      ((alt.level2 && alt.level2.sources) || []).forEach((r) => {
        if (!r.decision || r.decision === "excluded" || !Number.isFinite(r.cost_per_t)) return;
        const km = Number.isFinite(r.km) ? r.km : Number.isFinite(r.mean_haul_km) ? r.mean_haul_km : null;
        if (km === null) return;
        points.push({ alt: alt.id, mode: r.decision, source: r.source, km, lcot: r.cost_per_t, total: r.total_cost, kt: r.supply_kt });
      });
    });
    return points;
  }

  /* One palette per modal, shared by the charts. */
  const MODE_COLORS = { pipeline: "#0b3a66", road: "#c0561b", truck: "#c0561b", rail: "#5b7f2b", waterway: "#8a3f9a" };
  const modeColor = (mode) => MODE_COLORS[mode] || "#8a96a3";

  /* The value a chart plots for a point or a step: LCOT (money per t) or annual cost (money). */
  const metricValue = (item, metric) => (metric === "annual" ? item.total : item.lcot);

  /* Transport cost curve of one alternative: one step per served source, cheapest first. The width
   * of a step is the supply of the source, so the widths add up to the delivered kt per year. */
  function supplyCurve(alt, metric) {
    const rows = hasSolution(alt) ? (alt.level2 && alt.level2.sources) || [] : [];
    const steps = rows
      .filter((r) => r.decision && r.decision !== "excluded" && r.supply_kt > 0)
      .map((r) => ({ source: r.source, mode: r.decision, kt: r.supply_kt, lcot: r.cost_per_t, total: r.total_cost }))
      .filter((s) => Number.isFinite(metricValue(s, metric)))
      .sort((a, b) => metricValue(a, metric) - metricValue(b, metric) || String(a.source).localeCompare(String(b.source)));
    let x = 0;
    steps.forEach((s) => { s.value = metricValue(s, metric); s.x0 = x; x += s.kt; s.x1 = x; });
    return { steps, totalKt: x };
  }

  /* Source node -> the plants mapped to it (a node may hold more than one), with their positions.
   * `nodeMap` is plant id -> node, as published with the context layer. */
  function plantsByNode(features, nodeMap, idField, labelField) {
    const out = new Map();
    (features || []).forEach((f) => {
      const node = nodeMap && nodeMap[f.properties[idField]];
      if (!node) return;
      const entry = out.get(node) || { names: [], points: [] };
      entry.names.push(String(f.properties[labelField]));
      const [lon, lat] = f.geometry.coordinates;
      entry.points.push([lat, lon]);
      out.set(node, entry);
    });
    return out;
  }

  /* LCOT: annualised transport cost per tonne of CO2 delivered (engine "cost_per_t"). */
  const lcotOf = (alt) => (hasSolution(alt) && alt.level1 && Number.isFinite(alt.level1.cost_per_t) ? alt.level1.cost_per_t : null);

  /* One row per alternative (level 1) with the parameters and the origin seal. */
  function toCsv(record) {
    const header = [
      "pilot_id", "preset", "alternative", "name", "status", "objective_total", "currency", "base_year",
      "cost_per_t", "delivered_kt_per_year", "pipeline_km", "pipeline_km_trunk", "pipeline_km_branch",
      "cost_kind", "cost_partial", "status_reason", "out_of_domain_warnings", "seal", "params",
    ];
    const seal = ((record.result.seal && record.result.seal.selo) || []).join("|");
    const params = JSON.stringify(record.request.params);
    const rows = rank(record.result, "objective").map((a) => {
      const l1 = a.level1 || {};
      const o = l1.objective || {};
      return [
        record.pilot_id, record.request.preset, a.id, a.name, a.status, o.total, o.currency, o.base_year,
        l1.cost_per_t, l1.delivered_kt_per_year, l1.pipeline_km, l1.pipeline_km_trunk, l1.pipeline_km_branch,
        o.kind, o.partial, l1.status_reason, outOfDomain(a).length, seal, params,
      ];
    });
    return [header, ...rows].map((r) => r.map(csvCell).join(",")).join("\n") + "\n";
  }

  /* JSON: the request, the edited values with origin, the seal and the full result. */
  function toExportJson(record, controls) {
    const fields = controls.filter((c) => c.cls !== "instant").map((c) => ({
      id: c.id, value: record.values[c.id], unit: c.unit, origin: originOf(c, record.values[c.id]),
    }));
    return JSON.stringify({
      schema: "geoinfra.modelar-run/1",
      name: record.name, created: record.created, pilot_id: record.pilot_id,
      request: record.request, fields, seal: record.result.seal, notice: record.result.portal_notice || null,
      result: record.result,
    }, null, 1);
  }

  /* Alternatives of two runs side by side (matched by id), with absolute and relative deltas. */
  function compareRuns(a, b) {
    const index = (r) => Object.fromEntries((r.result.alternatives || []).map((x) => [x.id, x]));
    const ia = index(a);
    const ib = index(b);
    const ids = [...new Set([...Object.keys(ia), ...Object.keys(ib)])].sort();
    const same_basis = (() => {
      const oa = Object.values(ia)[0]?.level1?.objective;
      const ob = Object.values(ib)[0]?.level1?.objective;
      return Boolean(oa && ob && oa.currency === ob.currency && oa.base_year === ob.base_year);
    })();
    return {
      comparable_basis: same_basis,
      rows: ids.map((id) => {
        const x = hasSolution(ia[id]) ? ia[id].level1.objective.total : null;
        const y = hasSolution(ib[id]) ? ib[id].level1.objective.total : null;
        return {
          id, a: x, b: y,
          delta: x !== null && y !== null && same_basis ? y - x : null,
          delta_pct: x !== null && y !== null && same_basis && x !== 0 ? (100 * (y - x)) / x : null,
        };
      }),
    };
  }

  /* The criteria preset the page opens on: the one without rules ("all SP-1c sources"). The
   * Petrobras preset stays in the list but is never the default (it selects zero plants on SP-1c). */
  function defaultCriteriaPreset(presets) {
    const list = presets || [];
    return list.find((p) => !Object.keys(p.rules || {}).length) || list[0] || null;
  }

  /* Source-selection criteria (ADR-0025/0032). Mirror of geoinfra.criteria.select_sources:
   * strict comparisons, an absent rule is off, a missing distance excludes the row (never zero).
   * It filters a published table; it computes no route, cost or feasibility. */
  function selectByCriteria(rows, rules, supplyCase) {
    const key = `supply_${supplyCase || "central"}_kt`;
    const trunks = rules.trunks || [];
    const minKt = rules.min_supply_kt_per_year ?? null;
    const maxRow = rules.max_distance_to_right_of_way_km ?? null;
    const maxDest = rules.max_distance_to_destination_km ?? null;
    const selected = [];
    const nearest = {};
    let withoutDistance = 0;
    let lineKm = 0;
    rows.forEach((row) => {
      const supply = row[key];
      if (supply === null || supply === undefined) { withoutDistance += 1; return; }
      if (minKt !== null && !(supply > minKt)) return;
      let best = null;
      if (maxRow !== null) {
        trunks.forEach((trunk) => {
          const d = row[`dist_${trunk.toLowerCase()}_km`];
          if (d !== null && d !== undefined && (best === null || d < best[0])) best = [d, trunk];
        });
        if (best === null) { withoutDistance += 1; return; }
        if (!(best[0] < maxRow)) return;
      }
      if (maxDest !== null) {
        const d = row.dist_destination_km;
        if (d === null || d === undefined) { withoutDistance += 1; return; }
        if (!(d < maxDest)) return;
      }
      selected.push(row);
      if (best) { nearest[row.facility_id] = best[1]; lineKm += best[0]; }
    });
    return {
      selected, considered: rows.length, withoutDistance, nearest,
      totalKt: selected.reduce((s, r) => s + r[key], 0), lineKm,
    };
  }

  const api = {
    COST_OPTIONS, MODEL_OPTIONS, VIEW_KEYS, CONFIG_NAMES, configLabels, referenceIds, referenceLabel, DEFAULT_CONFIGS, canCalculate, GROUPS, USER, ENGINE_DEFAULT,
    buildControls, groupTitle, defaultValues, isEdited, originOf, toRunRequest, requestKeys, fingerprint,
    isStale, rank, decompose, comparable, colorScale, outOfDomain, notIncluded, sourcesOfLevel2, costFacts,
    hasSolution, statusInfo, STATUS_LABELS, modalsOf, modalLabel, modalSummary, singleModalNote, scopeDeclared, scopeLines, scopeMismatch, roadHasLiquefaction, lcotDistancePoints, supplyCurve, plantsByNode, metricValue, modeColor, lcotOf, defaultCriteriaPreset, DEFAULT_SHORTFALL_PENALTY,
    toCsv, toExportJson, compareRuns, selectByCriteria,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarDynamicCore = api;
})(typeof self !== "undefined" ? self : globalThis);
