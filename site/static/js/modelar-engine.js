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

  // `signal` (AbortSignal): a view that is unmounted aborts its pending call. The slot is dropped
  // here, so a late answer is ignored; the worker itself cannot interrupt a solve in progress.
  function call(message, workerUrl, signal) {
    const w = start(workerUrl || versioned("modelar-engine-worker.js"));
    const id = ++counter;
    return new Promise((resolve, reject) => {
      if (signal && signal.aborted) { reject(new DOMException("aborted", "AbortError")); return; }
      pending.set(id, { resolve, reject });
      if (signal) {
        signal.addEventListener("abort", () => {
          if (pending.delete(id)) reject(new DOMException("aborted", "AbortError"));
        }, { once: true });
      }
      w.postMessage({ id, ...message });
    });
  }

  root.ModelarEngine = {
    init: (workerUrl, signal) => call({ type: "init" }, workerUrl, signal),
    run: (pilotId, preset, params, workerUrl, signal) =>
      call({ type: "run", pilot_id: pilotId, preset, params: params || {} }, workerUrl, signal),
    price: (request, workerUrl, signal) => call({ type: "price", request }, workerUrl, signal),
  };
})(window);
