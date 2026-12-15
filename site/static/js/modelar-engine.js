/* Page-side client of the engine worker: run(pilot_id, preset, params) -> Promise.
 * The worker starts on the first call and keeps Pyodide loaded afterwards.
 */
(function (root) {
  "use strict";
  const here = document.currentScript ? document.currentScript.src : location.href;
  let worker = null;
  let counter = 0;
  const pending = new Map();

  function start(workerUrl) {
    if (worker) return worker;
    worker = new Worker(workerUrl, { type: "module" });
    worker.onmessage = (event) => {
      const { id } = event.data;
      const slot = pending.get(id);
      if (!slot) return;
      pending.delete(id);
      if (event.data.ok) slot.resolve(event.data);
      else slot.reject(new Error(event.data.error));
    };
    worker.onerror = (event) => {
      for (const slot of pending.values()) slot.reject(new Error(event.message || "worker error"));
      pending.clear();
      worker = null;
    };
    return worker;
  }

  // The worker URL keeps the ?v= of this script, so a new version is never served stale.
  function versioned(name) {
    const url = new URL(name, here);
    url.search = new URL(here, location.href).search;
    return url;
  }

  function call(message, workerUrl) {
    const w = start(workerUrl || versioned("modelar-engine-worker.js"));
    const id = ++counter;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      w.postMessage({ id, ...message });
    });
  }

  root.ModelarEngine = {
    init: (workerUrl) => call({ type: "init" }, workerUrl),
    run: (pilotId, preset, params, workerUrl) =>
      call({ type: "run", pilot_id: pilotId, preset, params: params || {} }, workerUrl),
  };
})(window);
