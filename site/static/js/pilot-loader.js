// Per-pilot data loading: on demand, cached by pilot and data version, and safe
// against answers that arrive after the user has moved to another pilot.
(() => {
  class StaleSelection extends Error {}

  // fetch-retry.js: 3 tries with growing waits; window.GeoInfraFetch in the page, require in Node.
  const retry = typeof module !== "undefined" ? require("./fetch-retry.js") : window.GeoInfraFetch;

  const createLoader = (fetchImpl, root, options = {}) => {
    const cache = new Map();
    let generation = 0;

    const request = async (url) => {
      const response = await retry.fetchRetry(fetchImpl, url, options);
      if (!response.ok) throw new Error(`${url.split("/").pop()}: HTTP ${response.status}`);
      return response.json();
    };

    // Each selection supersedes every earlier one.
    const select = (pilot) => {
      const mine = ++generation;
      const isCurrent = () => mine === generation;
      const load = async (path) => {
        const key = `${pilot.id}@${pilot.data_version}:${path}`;
        if (!cache.has(key)) {
          cache.set(key, request(root + path).catch((error) => {
            cache.delete(key); // a failure is retried on the next request
            throw error;
          }));
        }
        try {
          const value = await cache.get(key);
          if (!isCurrent()) throw new StaleSelection(path);
          return value;
        } catch (error) {
          throw isCurrent() ? error : new StaleSelection(path);
        }
      };
      return { pilot, root, isCurrent, load };
    };

    return { select, cached: () => [...cache.keys()] };
  };

  const api = { createLoader, StaleSelection };
  if (typeof module !== "undefined") module.exports = api;
  else window.GeoInfraPilots = api;
})();
