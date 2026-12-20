/* Modelar engine core: runs costs + netopt under Pyodide (numpy, scipy).
 * Shared by the Web Worker (browser) and the parity test (Node). It knows nothing
 * about the page. Result = screening alternatives, never an approved route (ADR-0028).
 */
(function (root) {
  "use strict";
  const PYODIDE_VERSION = "314.0.8"; // pinned: the packages below are built for it
  const PYODIDE_INDEX = "https://cdn.jsdelivr.net/pyodide/v" + PYODIDE_VERSION + "/full/";
  const PACKAGES = ["numpy", "scipy"]; // networkx is not needed by the engine

  function hex(buffer) {
    return Array.from(new Uint8Array(buffer), (b) => b.toString(16).padStart(2, "0")).join("");
  }

  /* io = { loadPyodide, pyodideOptions? (default: the jsDelivr index), text(path) -> string, bytes(path) -> Uint8Array,
   *        optionalText(path) -> string|null, sha256(Uint8Array) -> hex string }
   * Paths are relative to the engine folder (engine/) for the wheel and pilots, and
   * "data:<pilot>/<file>" for the pilot data under data/modelar/. */
  function createEngine(io) {
    let py = null;
    let ready = null;
    const timings = {};

    async function init() {
      if (ready) return ready;
      ready = (async () => {
        let t = performance.now();
        py = await io.loadPyodide(io.pyodideOptions || { indexURL: PYODIDE_INDEX });
        timings.pyodide_ms = performance.now() - t;
        t = performance.now();
        await py.loadPackage(PACKAGES);
        timings.packages_ms = performance.now() - t;
        t = performance.now();
        const manifest = JSON.parse(await io.text("engine.json"));
        const wheel = await io.bytes(manifest.wheel);
        if ((await io.sha256(wheel)) !== manifest.sha256) {
          throw new Error("engine wheel does not match engine.json (sha256)");
        }
        py.unpackArchive(wheel, "wheel");
        py.runPython("import geoinfra.engine as _engine");
        timings.wheel_ms = performance.now() - t;
        timings.wheel_bytes = wheel.byteLength;
        return { manifest, timings: { ...timings } };
      })();
      ready.catch(() => { ready = null; });
      return ready;
    }

    /* run(pilot_id, preset, params): params = { options, configs } (both optional).
     * options: see geoinfra.engine.COST_OPTIONS / MODEL_OPTIONS. */
    async function run(pilotId, preset, params) {
      if (!/^[a-z][a-z0-9_]*$/.test(pilotId)) throw new Error("invalid pilot_id");
      if (!/^[A-Za-z0-9_.-]+$/.test(preset)) throw new Error("invalid preset");
      await init();
      let t = performance.now();
      const pilot = await io.optionalText("pilots/" + pilotId + ".json");
      if (pilot === null) {
        throw new Error(pilotId + ": no compiled contract; the pilot does not run in the portal");
      }
      const graph = await io.text("data:" + pilotId + "/graph_" + preset + ".json");
      const matrix = await io.optionalText("data:" + pilotId + "/road_matrix_" + preset + ".json");
      const fetchMs = performance.now() - t;
      const p = params || {};
      t = performance.now();
      py.globals.set("_in", py.toPy({
        pilot, graph, matrix,
        options: p.options ? JSON.stringify(p.options) : null,
        configs: p.configs ? JSON.stringify(p.configs) : null,
        require_portal: io.requirePortal !== false, // only a test harness sets false
      }));
      const out = py.runPython(
        "_o = _in; _engine.run_json(_o['pilot'], _o['graph'], _o['matrix'], _o['options'], _o['configs'], _o['require_portal'])"
      );
      const solveMs = performance.now() - t;
      return { result: JSON.parse(out), timings: { fetch_ms: fetchMs, solve_ms: solveMs } };
    }

    /* price(request): request = { annual_t, alternatives: [{id, legs: [{mode, km, role}], transfers}],
     * options } -> { result, timings }. One Python call (geoinfra.od_pricing); no file is read. */
    async function price(request) {
      await init();
      const t = performance.now();
      py.globals.set("_req", JSON.stringify(request));
      const out = py.runPython("import geoinfra.od_pricing as _od; _od.price_json(_req)");
      return { result: JSON.parse(out), timings: { solve_ms: performance.now() - t } };
    }

    return { init, run, price };
  }

  const api = { createEngine, hex, PYODIDE_VERSION, PYODIDE_INDEX, PACKAGES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarEngineCore = api;
})(typeof self !== "undefined" ? self : globalThis);
