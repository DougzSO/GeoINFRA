/* fetch with retries, shared by the page and by the engine worker.
 *
 * A network error, a timeout-like status (408, 429) or a server error (5xx) is retried up to
 * `tries` times in total, waiting longer each time. Any other answer (200, 404, ...) is returned
 * as it is, so a caller that treats 404 as "absent" keeps working. When every try fails the error
 * says what was being fetched, what went wrong and how many times it was tried.
 */
(function (root) {
  "use strict";
  const DEFAULT_WAITS_MS = [500, 1500]; // before the 2nd and the 3rd try

  const retryable = (status) => status === 408 || status === 429 || status >= 500;
  const sleepMs = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const nameOf = (url) => String(url).split("?")[0].split("/").pop() || String(url);

  async function fetchRetry(fetchImpl, url, options = {}) {
    const waits = options.waits ?? DEFAULT_WAITS_MS;
    const sleep = options.sleep ?? sleepMs;
    const tries = waits.length + 1;
    let reason = "";
    for (let attempt = 0; attempt < tries; attempt += 1) {
      if (attempt > 0) await sleep(waits[attempt - 1]);
      try {
        const response = await fetchImpl(url);
        if (!retryable(response.status)) return response;
        reason = `HTTP ${response.status}`;
      } catch (error) {
        reason = error && error.message ? error.message : "sem conexão";
      }
    }
    const error = new Error(`${nameOf(url)}: ${reason} (${tries} tentativas); verifique a conexão e tente de novo`);
    error.retried = true;
    throw error;
  }

  const api = { fetchRetry, DEFAULT_WAITS_MS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.GeoInfraFetch = api;
})(typeof self !== "undefined" ? self : globalThis);
