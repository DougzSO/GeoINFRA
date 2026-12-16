/* Mount and unmount of a Leaflet map inside a view of the Modelar page.
 *
 * observe(): the map is measured again whenever its container changes size, so a map shown after
 * being hidden (tab, collapsed panel) is never grey. dispose(): stops animations and removes the
 * map, so nothing of a view stays alive under the next one; see guardCanvas for one Leaflet quirk.
 */
(function (root) {
  "use strict";

  // Leaflet 1.9 can run a queued canvas redraw after its renderer was removed with the map
  // (ctx is gone) and throws inside requestAnimationFrame. A removed renderer has nothing to draw.
  function guardCanvas() {
    const Canvas = root.L && root.L.Canvas;
    if (!Canvas || Canvas.prototype._geoinfraGuarded) return;
    const redraw = Canvas.prototype._redraw;
    Canvas.prototype._redraw = function () { return this._ctx ? redraw.call(this) : undefined; };
    Canvas.prototype._geoinfraGuarded = true;
  }

  function observe(map, container, isAlive) {
    guardCanvas();
    let watcher = null;
    if (root.ResizeObserver) {
      watcher = new root.ResizeObserver(() => { if (isAlive()) map.invalidateSize(); });
      watcher.observe(container);
    }
    root.requestAnimationFrame(() => { if (isAlive()) map.invalidateSize(); });
    return () => { if (watcher) watcher.disconnect(); };
  }

  function dispose(map) {
    map.stop();
    map.remove();
  }

  root.GeoInfraMap = { observe, dispose };
})(typeof self !== "undefined" ? self : globalThis);
