/* Saved runs of the Modelar "dynamic" view, in the browser's IndexedDB.
 * Own database "geoinfra-modelar": it never opens the scenario builder database.
 */
(function (root) {
  "use strict";
  const DB_NAME = "geoinfra-modelar";
  const DB_VERSION = 1;
  const STORE = "runs";

  const wrap = (request) =>
    new Promise((resolve, reject) => {
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });

  function createStore(indexedDBImpl) {
    let opened = null;
    const open = () => {
      if (!opened) {
        opened = new Promise((resolve, reject) => {
          const request = indexedDBImpl.open(DB_NAME, DB_VERSION);
          request.onupgradeneeded = () => {
            const db = request.result;
            if (!db.objectStoreNames.contains(STORE)) {
              db.createObjectStore(STORE, { keyPath: "id" }).createIndex("pilot_id", "pilot_id");
            }
          };
          request.onsuccess = () => resolve(request.result);
          request.onerror = () => reject(request.error);
        });
        opened.catch(() => { opened = null; });
      }
      return opened;
    };
    const tx = async (mode) => (await open()).transaction(STORE, mode).objectStore(STORE);
    return {
      put: async (record) => wrap((await tx("readwrite")).put(record)),
      get: async (id) => wrap((await tx("readonly")).get(id)),
      remove: async (id) => wrap((await tx("readwrite")).delete(id)),
      list: async (pilotId) => {
        const all = await wrap((await tx("readonly")).getAll());
        return all.filter((r) => r.pilot_id === pilotId).sort((a, b) => b.created.localeCompare(a.created));
      },
    };
  }

  const newId = () =>
    (root.crypto && root.crypto.randomUUID ? root.crypto.randomUUID() : `run-${Date.now()}-${Math.random().toString(16).slice(2)}`);

  const api = { DB_NAME, DB_VERSION, STORE, createStore, newId };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarStore = api;
})(typeof self !== "undefined" ? self : globalThis);
