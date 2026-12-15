/* Web Worker of the Modelar engine. Pyodide comes from jsDelivr (pinned version).
 * Messages in:  { id, type: "init" } | { id, type: "run", pilot_id, preset, params }
 * Messages out: { id, ok: true, ...} | { id, ok: false, error }
 */
"use strict";
importScripts("modelar-engine-core.js");

const here = new URL(".", self.location.href); // .../js/
const engineBase = new URL("../modelar/engine/", here);
const dataBase = new URL("../data/modelar/", here);

function urlFor(path) {
  return path.startsWith("data:")
    ? new URL(path.slice(5), dataBase)
    : new URL(path, engineBase);
}

async function fetchOk(path) {
  const response = await fetch(urlFor(path));
  if (!response.ok) throw new Error(path + ": HTTP " + response.status);
  return response;
}

const core = self.ModelarEngineCore;
importScripts(core.PYODIDE_INDEX + "pyodide.js"); // defines loadPyodide

const engine = core.createEngine({
  loadPyodide: (options) => self.loadPyodide(options),
  text: async (path) => (await fetchOk(path)).text(),
  bytes: async (path) => new Uint8Array(await (await fetchOk(path)).arrayBuffer()),
  optionalText: async (path) => {
    const response = await fetch(urlFor(path));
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
    } else {
      throw new Error("unknown message type: " + type);
    }
  } catch (error) {
    self.postMessage({ id, ok: false, error: String((error && error.message) || error) });
  }
};
