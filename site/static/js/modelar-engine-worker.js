/* Web Worker of the Modelar engine (a MODULE worker: Pyodide 314 refuses classic workers).
 * Pyodide comes from jsDelivr (pinned version).
 * Messages in:  { id, type: "init" } | { id, type: "run", pilot_id, preset, params } | { id, type: "price", request }
 * Messages out: { id, ok: true, ...} | { id, ok: false, error }
 */
import "./fetch-retry.js?v=20261216-4"; // sets self.GeoInfraFetch; bump with baseof.html
import "./modelar-engine-core.js?v=20261220-1"; // sets self.ModelarEngineCore; bump with baseof.html

const here = new URL(".", self.location.href); // .../js/
const engineBase = new URL("../modelar/engine/", here);
const dataBase = new URL("../data/modelar/", here);

function urlFor(path) {
  return path.startsWith("data:")
    ? new URL(path.slice(5), dataBase)
    : new URL(path, engineBase);
}

// engine.json, the wheel, the graphs and the matrices: 3 tries, growing waits, readable failure.
const fetchRetry = (path) => self.GeoInfraFetch.fetchRetry((url) => fetch(url), urlFor(path));

async function fetchOk(path) {
  const response = await fetchRetry(path);
  if (!response.ok) throw new Error(path + ": HTTP " + response.status);
  return response;
}

const core = self.ModelarEngineCore;

/* onmessage is set synchronously below. A module worker that awaits at the top level and sets
 * onmessage afterwards DROPS the messages that arrive meanwhile: the first run was lost and the
 * page stayed on "Calculando" forever. Pyodide is therefore imported lazily, on first use. */
let pyodideModule = null;
async function loadPyodideLazily(options) {
  if (!pyodideModule) pyodideModule = await import(core.PYODIDE_INDEX + "pyodide.mjs");
  return pyodideModule.loadPyodide(options);
}

const engine = core.createEngine({
  loadPyodide: (options) => loadPyodideLazily(options),
  text: async (path) => (await fetchOk(path)).text(),
  bytes: async (path) => new Uint8Array(await (await fetchOk(path)).arrayBuffer()),
  optionalText: async (path) => {
    const response = await fetchRetry(path);
    if (response.status === 404) return null;
    if (!response.ok) throw new Error(path + ": HTTP " + response.status);
    return response.text();
  },
  sha256: async (bytes) => core.hex(await crypto.subtle.digest("SHA-256", bytes)),
});

self.onmessage = async (event) => {
  const { id, type } = event.data || {};
  try {
    if (type === "init") {
      const info = await engine.init();
      self.postMessage({ id, ok: true, timings: info.timings, wheel: info.manifest.wheel });
    } else if (type === "run") {
      const { pilot_id: pilotId, preset, params } = event.data;
      self.postMessage({ id, ok: true, ...(await engine.run(pilotId, preset, params)) });
    } else if (type === "price") {
      self.postMessage({ id, ok: true, ...(await engine.price(event.data.request)) });
    } else {
      throw new Error("unknown message type: " + type);
    }
  } catch (error) {
    self.postMessage({ id, ok: false, error: String((error && error.message) || error) });
  }
};
