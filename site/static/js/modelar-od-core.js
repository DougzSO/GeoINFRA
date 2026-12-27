/* Modelar "origem e destino livres": search core, no DOM (ADR-0040).
 *
 * Finds legs, never prices them: the cost of every leg comes from geoinfra.costs through the
 * engine worker (geoinfra.od_pricing). Everything here is screening on national 1 km data
 * (ADR-0039): no route is validated, no connection is proven (a terminal "near" a point is a
 * filter, not a link), and the surface is the HYPOTHESIS preset W1.
 *
 * io = { json(path) -> object, bytes(path) -> Uint8Array (already gunzipped) }; paths are
 * relative to site/static/data/od/.
 */
(function (root) {
  "use strict";

  /* ---------- geodesy ---------- */
  const RAD = Math.PI / 180;
  const KM_PER_DEG = 111.19493; // 2 pi 6371 / 360, for ranking and snapping only

  function haversineKm(lon1, lat1, lon2, lat2) {
    const dLat = (lat2 - lat1) * RAD;
    const dLon = (lon2 - lon1) * RAD;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * RAD) * Math.cos(lat2 * RAD) * Math.sin(dLon / 2) ** 2;
    return 2 * 6371.0088 * Math.asin(Math.min(1, Math.sqrt(a)));
  }

  /* Albers equal-area conic, ellipsoidal (Snyder 1987, eq. 14-x), parameters of the grid
   * (surface_index.json grid.crs_proj4): GRS80, parallels -2 and -22, origin -12, -54. */
  function makeAlbers(p = {}) {
    const a = p.a || 6378137;
    const f = p.f || 1 / 298.257222101;
    const lat1 = (p.lat1 === undefined ? -2 : p.lat1) * RAD;
    const lat2 = (p.lat2 === undefined ? -22 : p.lat2) * RAD;
    const lat0 = (p.lat0 === undefined ? -12 : p.lat0) * RAD;
    const lon0 = (p.lon0 === undefined ? -54 : p.lon0) * RAD;
    const e2 = 2 * f - f * f;
    const e = Math.sqrt(e2);
    const m = (phi) => Math.cos(phi) / Math.sqrt(1 - e2 * Math.sin(phi) ** 2);
    const q = (phi) => {
      const s = Math.sin(phi);
      return (1 - e2) * (s / (1 - e2 * s * s) - (1 / (2 * e)) * Math.log((1 - e * s) / (1 + e * s)));
    };
    const m1 = m(lat1);
    const m2 = m(lat2);
    const q0 = q(lat0);
    const n = (m1 * m1 - m2 * m2) / (q(lat2) - q(lat1));
    const C = m1 * m1 + n * q(lat1);
    const rho0 = (a * Math.sqrt(C - n * q0)) / n;
    return {
      forward(lon, lat) {
        const rho = (a * Math.sqrt(C - n * q(lat * RAD))) / n;
        const theta = n * (lon * RAD - lon0);
        return [rho * Math.sin(theta), rho0 - rho * Math.cos(theta)];
      },
      inverse(x, y) {
        const dy = rho0 - y;
        const sign = n < 0 ? -1 : 1;
        const rho = sign * Math.hypot(x, dy);
        const theta = Math.atan2(sign * x, sign * dy);
        const qv = (C - (rho * n / a) ** 2) / n;
        let phi = Math.asin(Math.max(-1, Math.min(1, qv / 2)));
        for (let i = 0; i < 12; i += 1) {
          const s = Math.sin(phi);
          const d = ((1 - e2 * s * s) ** 2) / (2 * Math.cos(phi))
            * (qv / (1 - e2) - s / (1 - e2 * s * s) + (1 / (2 * e)) * Math.log((1 - e * s) / (1 + e * s)));
          phi += d;
          if (Math.abs(d) < 1e-12) break;
        }
        return [(lon0 + theta / n) / RAD, phi / RAD];
      },
    };
  }

  /* ---------- binary min-heap on typed arrays ---------- */
  class MinHeap {
    constructor(capacity = 1024) {
      this.k = new Float64Array(capacity);
      this.v = new Int32Array(capacity);
      this.n = 0;
      this.topKey = 0;
    }
    push(key, val) {
      if (this.n === this.k.length) {
        const k = new Float64Array(this.n * 2);
        const v = new Int32Array(this.n * 2);
        k.set(this.k);
        v.set(this.v);
        this.k = k;
        this.v = v;
      }
      let i = this.n++;
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (this.k[p] <= key) break;
        this.k[i] = this.k[p];
        this.v[i] = this.v[p];
        i = p;
      }
      this.k[i] = key;
      this.v[i] = val;
    }
    pop() {
      const val = this.v[0];
      this.topKey = this.k[0];
      const n = --this.n;
      if (n > 0) {
        const key = this.k[n];
        const v = this.v[n];
        let i = 0;
        for (;;) {
          let c = 2 * i + 1;
          if (c >= n) break;
          if (c + 1 < n && this.k[c + 1] < this.k[c]) c += 1;
          if (this.k[c] >= key) break;
          this.k[i] = this.k[c];
          this.v[i] = this.v[c];
          i = c;
        }
        this.k[i] = key;
        this.v[i] = v;
      }
      return val;
    }
  }

  /* ---------- the surface: window, blocks, least cost ---------- */
  const MULT = new Float64Array(256);
  MULT[0] = Infinity; // q = 0 is NoData (outside Brazil)
  // 1..127: multiplier 1..5; 128..254: restricted cell (ADR-0042), the same plus W_RESTRICTED
  const RESTRICTED_FLAG = 127, W_RESTRICTED = 30;
  for (let q = 1; q < 256; q += 1) {
    MULT[q] = q <= RESTRICTED_FLAG ? 1 + ((q - 1) * 4) / 126 : 1 + ((q - 1 - RESTRICTED_FLAG) * 4) / 126 + W_RESTRICTED;
  }

  const cellOf = (grid, x, y) => [Math.floor((grid.y0 - y) / grid.cell_m), Math.floor((x - grid.x0) / grid.cell_m)];
  const cellCenter = (grid, row, col) => [grid.x0 + (col + 0.5) * grid.cell_m, grid.y0 - (row + 0.5) * grid.cell_m];

  /* Window = bounding box of the points plus a margin, in cells, inside the grid. */
  function windowFor(grid, albers, points, marginKm) {
    let r0 = Infinity, r1 = -Infinity, c0 = Infinity, c1 = -Infinity;
    for (const [lon, lat] of points) {
      const [x, y] = albers.forward(lon, lat);
      const [r, c] = cellOf(grid, x, y);
      r0 = Math.min(r0, r); r1 = Math.max(r1, r); c0 = Math.min(c0, c); c1 = Math.max(c1, c);
    }
    const m = Math.ceil((marginKm * 1000) / grid.cell_m);
    r0 = Math.max(0, r0 - m); c0 = Math.max(0, c0 - m);
    r1 = Math.min(grid.rows - 1, r1 + m); c1 = Math.min(grid.cols - 1, c1 + m);
    const blocks = [];
    for (let br = Math.floor(r0 / grid.block); br <= Math.floor(r1 / grid.block); br += 1) {
      for (let bc = Math.floor(c0 / grid.block); bc <= Math.floor(c1 / grid.block); bc += 1) blocks.push([br, bc]);
    }
    return { r0, r1, c0, c1, rows: r1 - r0 + 1, cols: c1 - c0 + 1, cells: (r1 - r0 + 1) * (c1 - c0 + 1), blocks };
  }

  /* Loads only the blocks the window touches; a block absent from the index has no land (q = 0). */
  async function loadWindow(io, index, win, cache) {
    const grid = index.grid;
    const byKey = new Map(index.blocks.map((b) => [`${b.row},${b.col}`, b]));
    const q = new Uint8Array(win.rows * win.cols);
    let bytes = 0;
    let loaded = 0;
    for (const [br, bc] of win.blocks) {
      const entry = byKey.get(`${br},${bc}`);
      if (!entry) continue;
      let data = cache && cache.get(entry.file);
      if (!data) {
        data = await io.bytes(`surface/${entry.file}`);
        if (cache) cache.set(entry.file, data);
      }
      loaded += 1;
      bytes += entry.bytes_gz;
      const B = grid.block;
      for (let r = 0; r < B; r += 1) {
        const gr = br * B + r;
        if (gr < win.r0 || gr > win.r1) continue;
        for (let c = 0; c < B; c += 1) {
          const gc = bc * B + c;
          if (gc < win.c0 || gc > win.c1) continue;
          q[(gr - win.r0) * win.cols + (gc - win.c0)] = data[r * B + c];
        }
      }
    }
    return { q, blocks_loaded: loaded, blocks_needed: win.blocks.length, bytes_gz: bytes };
  }

  /* Cheapest steps from one cell to the whole window (or until the targets are settled).
   * 8 neighbours; step = length x mean of both multipliers; a diagonal cannot squeeze between
   * two NoData cells (the rule of geoinfra.least_cost). No charge per crossing (ADR-0039). */
  function gridDijkstra(q, rows, cols, cellKm, source, targets) {
    const N = rows * cols;
    const dist = new Float64Array(N).fill(Infinity);
    const prev = new Int32Array(N).fill(-1);
    const want = new Uint8Array(N);
    let remaining = 0;
    for (const t of targets || []) if (!want[t]) { want[t] = 1; remaining += 1; }
    if (q[source] === 0) return { dist, prev, settled: 0 };
    const heap = new MinHeap(1 << 16);
    dist[source] = 0;
    heap.push(0, source);
    const diag = Math.SQRT2 * cellKm;
    let settled = 0;
    while (heap.n) {
      const node = heap.pop();
      const total = heap.topKey;
      if (total > dist[node]) continue;
      settled += 1;
      if (want[node] && --remaining === 0 && targets.length) break;
      const r = (node / cols) | 0;
      const c = node - r * cols;
      const mu = MULT[q[node]];
      for (let dr = -1; dr <= 1; dr += 1) {
        const nr = r + dr;
        if (nr < 0 || nr >= rows) continue;
        for (let dc = -1; dc <= 1; dc += 1) {
          if (!dr && !dc) continue;
          const nc = c + dc;
          if (nc < 0 || nc >= cols) continue;
          const other = nr * cols + nc;
          const qo = q[other];
          if (qo === 0) continue;
          if (dr && dc && q[r * cols + nc] === 0 && q[nr * cols + c] === 0) continue;
          const cand = total + (dr && dc ? diag : cellKm) * (mu + MULT[qo]) / 2;
          if (cand < dist[other]) {
            dist[other] = cand;
            prev[other] = node;
            heap.push(cand, other);
          }
        }
      }
    }
    return { dist, prev, settled };
  }

  function tracePath(prev, target) {
    const out = [target];
    while (prev[out[out.length - 1]] >= 0) out.push(prev[out[out.length - 1]]);
    return out.reverse();
  }

  /* Nearest land cell (q > 0) within `maxCells` of (row, col) in window coordinates, or null. */
  function nearestLand(q, rows, cols, row, col, maxCells) {
    let best = null;
    for (let d = 0; d <= maxCells; d += 1) {
      for (let r = row - d; r <= row + d; r += 1) {
        if (r < 0 || r >= rows) continue;
        for (let c = col - d; c <= col + d; c += 1) {
          if (c < 0 || c >= cols) continue;
          if (Math.max(Math.abs(r - row), Math.abs(c - col)) !== d || q[r * cols + c] === 0) continue;
          const dd = Math.hypot(r - row, c - col);
          if (!best || dd < best.d) best = { r, c, d: dd };
        }
      }
      if (best) return best;
    }
    return null;
  }

  /* ---------- graphs ---------- */
  const typed = (u8, Type) => new Type(u8.buffer.slice(u8.byteOffset, u8.byteOffset + u8.byteLength));

  async function loadGraph(io, entry, withGeometry = true) {
    const f = entry.files;
    const get = async (k, T) => typed(await io.bytes(`graphs/${f[k].file}`), T);
    const nodes = await get("nodes", Int32Array);
    const g = {
      name: entry.name,
      n: entry.n_nodes,
      m: entry.n_edges,
      lon: new Float64Array(entry.n_nodes),
      lat: new Float64Array(entry.n_nodes),
      u: await get("u", Uint32Array),
      v: await get("v", Uint32Array),
      km: await get("km", Float32Array),
      cls: await get("cls", Uint8Array),
    };
    for (let i = 0; i < g.n; i += 1) { g.lon[i] = nodes[2 * i] * 1e-5; g.lat[i] = nodes[2 * i + 1] * 1e-5; }
    if (withGeometry) {
      g.geomOffsets = await get("geom_offsets", Uint32Array);
      const delta = await get("geom_xy_delta", Int32Array);
      for (let i = 2; i < delta.length; i += 1) delta[i] += delta[i - 2]; // undo the delta coding
      g.geom = delta;
    }
    // CSR adjacency
    const deg = new Int32Array(g.n + 1);
    for (let e = 0; e < g.m; e += 1) { deg[g.u[e] + 1] += 1; deg[g.v[e] + 1] += 1; }
    for (let i = 0; i < g.n; i += 1) deg[i + 1] += deg[i];
    g.adjStart = deg;
    g.adjTo = new Int32Array(2 * g.m);
    g.adjEdge = new Int32Array(2 * g.m);
    const fill = deg.slice(0, g.n);
    for (let e = 0; e < g.m; e += 1) {
      const a = g.u[e], b = g.v[e];
      g.adjTo[fill[a]] = b; g.adjEdge[fill[a]++] = e;
      g.adjTo[fill[b]] = a; g.adjEdge[fill[b]++] = e;
    }
    return g;
  }

  /* Shortest paths on a graph from seeds [[node, km]]; stops when `targets` (nodes) are settled. */
  function graphDijkstra(g, seeds, targets) {
    const dist = new Float64Array(g.n).fill(Infinity);
    const prevEdge = new Int32Array(g.n).fill(-1);
    const prevNode = new Int32Array(g.n).fill(-1);
    const want = new Uint8Array(g.n);
    let remaining = 0;
    for (const t of targets || []) if (!want[t]) { want[t] = 1; remaining += 1; }
    const heap = new MinHeap(4096);
    for (const [node, d] of seeds) if (d < dist[node]) { dist[node] = d; heap.push(d, node); }
    while (heap.n) {
      const node = heap.pop();
      const total = heap.topKey;
      if (total > dist[node]) continue;
      if (want[node] && --remaining === 0 && targets.length) break;
      for (let k = g.adjStart[node]; k < g.adjStart[node + 1]; k += 1) {
        const cand = total + g.km[g.adjEdge[k]];
        const other = g.adjTo[k];
        if (cand < dist[other]) {
          dist[other] = cand;
          prevEdge[other] = g.adjEdge[k];
          prevNode[other] = node;
          heap.push(cand, other);
        }
      }
    }
    return { dist, prevEdge, prevNode };
  }

  /* Snap of a point to the nearest vertex of an edge geometry, with the position along the edge. */
  class Snapper {
    constructor(g, cellDeg = 0.25) {
      this.g = g;
      this.cellDeg = cellDeg;
      this.W = Math.ceil(50 / cellDeg);
      this.H = Math.ceil(50 / cellDeg);
      const total = g.geom.length / 2;
      this.owner = new Int32Array(total);
      for (let e = 0; e < g.m; e += 1) for (let k = g.geomOffsets[e]; k < g.geomOffsets[e + 1]; k += 1) this.owner[k] = e;
      const head = new Int32Array(this.W * this.H + 1);
      const key = new Int32Array(total);
      for (let k = 0; k < total; k += 1) { key[k] = this.bucket(g.geom[2 * k] * 1e-5, g.geom[2 * k + 1] * 1e-5); head[key[k] + 1] += 1; }
      for (let i = 0; i < head.length - 1; i += 1) head[i + 1] += head[i];
      this.head = head;
      this.items = new Int32Array(total);
      const fill = head.slice(0, head.length - 1);
      for (let k = 0; k < total; k += 1) this.items[fill[key[k]]++] = k;
    }
    ix(lon) { return Math.max(0, Math.min(this.W - 1, Math.floor((lon + 80) / this.cellDeg))); }
    iy(lat) { return Math.max(0, Math.min(this.H - 1, Math.floor((lat + 40) / this.cellDeg))); }
    bucket(lon, lat) { return this.iy(lat) * this.W + this.ix(lon); }
    // along-edge fraction of vertex k of edge e, by polyline length
    fraction(e, k) {
      const { g } = this;
      const a = g.geomOffsets[e], b = g.geomOffsets[e + 1];
      let before = 0, total = 0;
      for (let i = a; i < b - 1; i += 1) {
        const d = haversineKm(g.geom[2 * i] * 1e-5, g.geom[2 * i + 1] * 1e-5, g.geom[2 * i + 2] * 1e-5, g.geom[2 * i + 3] * 1e-5);
        total += d;
        if (i < k) before += d;
      }
      return total > 0 ? before / total : 0;
    }
    query(lon, lat, maxKm) {
      const { g } = this;
      const cx = this.ix(lon), cy = this.iy(lat);
      const cosLat = Math.max(0.2, Math.cos(lat * RAD));
      const cellKm = this.cellDeg * KM_PER_DEG * cosLat;
      const maxRing = Math.ceil(maxKm / cellKm) + 1;
      let best = null;
      for (let ring = 0; ring <= maxRing; ring += 1) {
        if (best && (ring - 1) * cellKm > best.d) break;
        for (let y = cy - ring; y <= cy + ring; y += 1) {
          if (y < 0 || y >= this.H) continue;
          for (let x = cx - ring; x <= cx + ring; x += 1) {
            if (x < 0 || x >= this.W || Math.max(Math.abs(x - cx), Math.abs(y - cy)) !== ring) continue;
            const b = y * this.W + x;
            for (let s = this.head[b]; s < this.head[b + 1]; s += 1) {
              const k = this.items[s];
              const vlon = g.geom[2 * k] * 1e-5, vlat = g.geom[2 * k + 1] * 1e-5;
              const d = Math.hypot((vlon - lon) * cosLat, vlat - lat) * KM_PER_DEG;
              if (!best || d < best.d) best = { d, k };
            }
          }
        }
      }
      if (!best) return null;
      const km = haversineKm(lon, lat, g.geom[2 * best.k] * 1e-5, g.geom[2 * best.k + 1] * 1e-5);
      if (km > maxKm) return null;
      const e = this.owner[best.k];
      return {
        edge: e, vertex: best.k, km,
        lon: g.geom[2 * best.k] * 1e-5, lat: g.geom[2 * best.k + 1] * 1e-5,
        frac: this.fraction(e, best.k), // 0 = at node u, 1 = at node v
      };
    }
  }

  const seedsOf = (g, snap) => [[g.u[snap.edge], snap.frac * g.km[snap.edge]], [g.v[snap.edge], (1 - snap.frac) * g.km[snap.edge]]];

  /* Network km between a search started at snapA (result `res`) and snapB. */
  function routeKm(g, res, snapA, snapB) {
    const cands = [
      { km: res.dist[g.u[snapB.edge]] + snapB.frac * g.km[snapB.edge], node: g.u[snapB.edge] },
      { km: res.dist[g.v[snapB.edge]] + (1 - snapB.frac) * g.km[snapB.edge], node: g.v[snapB.edge] },
    ];
    if (snapA.edge === snapB.edge) cands.push({ km: Math.abs(snapA.frac - snapB.frac) * g.km[snapA.edge], node: -1 });
    const best = cands.reduce((a, b) => (b.km < a.km ? b : a));
    return Number.isFinite(best.km) ? best : null;
  }

  /* Display geometry [[lat, lon], ...] of the path ending at `node` (schematic: whole edges). */
  function pathCoords(g, res, node) {
    const edges = [];
    const nodes = [node];
    for (let n = node; res.prevEdge[n] >= 0; n = res.prevNode[n]) { edges.push([res.prevEdge[n], res.prevNode[n], n]); nodes.push(res.prevNode[n]); }
    const out = [];
    for (let i = edges.length - 1; i >= 0; i -= 1) {
      const [e, from] = edges[i];
      const pts = [];
      for (let k = g.geomOffsets[e]; k < g.geomOffsets[e + 1]; k += 1) pts.push([g.geom[2 * k + 1] * 1e-5, g.geom[2 * k] * 1e-5]);
      if (g.u[e] !== from) pts.reverse();
      out.push(...pts);
    }
    return out;
  }

  /* ---------- terminals, ports, sea ---------- */
  const isRailTerminal = (t) => t.kind === "rail_terminal" || t.kind === "rail_container_terminal";
  const isSeaPort = (t) => t.kind === "port_installation" && Number.isInteger(t.maritime_index);

  function near(items, lon, lat, maxKm, accept) {
    const out = [];
    for (const t of items) {
      if (!accept(t)) continue;
      const km = haversineKm(lon, lat, t.lon, t.lat);
      if (km <= maxKm) out.push({ t, km });
    }
    return out.sort((a, b) => a.km - b.km);
  }

  /* ---------- the engine: load once, plan many times ---------- */
  const DEFAULTS = Object.freeze({
    marginKm: 100, // window margin around origin and destination (HIPÓTESE, editable)
    maxTerminalKm: 100, // straight-line filter to a terminal or port (HIPÓTESE, ADR-0039 decision 2)
    maxAccessKm: 50, // snap to a road or rail line (HIPÓTESE, editable)
    maxCells: 8e6, // window size limit
    candidates: 5, // terminals tried at each end
    keep: 3, // candidates per combination priced by the engine
  });

  const COMBOS = Object.freeze({
    pipeline: "Duto",
    road: "Caminhão",
    rail: "Caminhão + ferrovia + caminhão",
    ship: "Caminhão + navio + caminhão",
    pipeline_ship: "Duto + navio + caminhão",
  });

  function createOdEngine(io) {
    let index = null, graphsIndex = null, albers = null, terminals = null, sea = null;
    let road = null, rail = null, roadSnap = null, railSnap = null;
    const cache = new Map();
    const timings = {};
    const tick = () => performance.now();

    async function init() {
      if (index) return;
      const t = tick();
      index = await io.json("surface_index.json");
      graphsIndex = await io.json("graphs_index.json");
      albers = makeAlbers();
      timings.index_ms = tick() - t;
    }
    async function ensureTerminals() {
      if (terminals) return;
      const t = tick();
      // The published file holds bare NaN (invalid JSON, written by Python's default dumps): read as null.
      const text = new TextDecoder().decode(await io.bytes("graphs/terminals.json.gz"));
      terminals = JSON.parse(text.replace(/([:\[,]\s*)-?NaN\b/g, "$1null")).items;
      const entry = graphsIndex.sea.matrix;
      sea = { n: entry.shape[0], km: typed(await io.bytes(`graphs/${entry.file}`), Uint16Array) };
      timings.terminals_ms = tick() - t;
    }
    async function ensureRoad() {
      if (road) return;
      const t = tick();
      road = await loadGraph(io, graphsIndex.graphs.find((g) => g.name === "road"));
      roadSnap = new Snapper(road);
      timings.road_load_ms = tick() - t;
    }
    async function ensureRail() {
      if (rail) return;
      const t = tick();
      rail = await loadGraph(io, graphsIndex.graphs.find((g) => g.name === "rail_ibge"));
      railSnap = new Snapper(rail, 1);
      timings.rail_load_ms = tick() - t;
    }

    /* Road side of a point: snap to a road, search from it. */
    function roadFrom(lon, lat, maxAccessKm) {
      const snap = roadSnap.query(lon, lat, maxAccessKm);
      if (!snap) return { snap: null };
      return { snap, res: graphDijkstra(road, seedsOf(road, snap)), point: [lon, lat] };
    }

    /* A road leg set (access off-road + along-road) between a searched point and a snapped target. */
    function roadLegs(from, targetSnap, targetPoint, labels) {
      const r = routeKm(road, from.res, from.snap, targetSnap);
      if (!r) return null;
      const coords = r.node >= 0 ? pathCoords(road, from.res, r.node) : [];
      return {
        km: r.km,
        offroad_km: from.snap.km + targetSnap.km,
        coords: [[from.point[1], from.point[0]], [from.snap.lat, from.snap.lon], ...coords, [targetSnap.lat, targetSnap.lon], [targetPoint[1], targetPoint[0]]],
        labels,
      };
    }
    const asLegs = (rl, role) => [
      { mode: "road", km: rl.offroad_km, role: "acesso fora da rodovia (linha reta)", coords: null },
      { mode: "road", km: rl.km, role, coords: rl.coords },
    ];

    const proxy = (kmByMode, transfers, rates) =>
      Object.entries(kmByMode).reduce((s, [m, km]) => s + km * (rates[m] || 0), 0) + transfers * (rates.transfer || 0);

    /* plan(): request = { origin: [lon, lat], dest: [lon, lat], modes: {pipeline,road,rail,ship}, ...DEFAULTS, rates } */
    async function plan(request) {
      await init();
      const o = { ...DEFAULTS, ...request };
      const modes = o.modes || { pipeline: true, road: true, rail: true, ship: true };
      const T = { ...timings };
      const t0 = tick();
      const alternatives = [];
      const reasons = [];
      const why = (combo, text) => reasons.push({ combo, reason: text });
      const [O, D] = [o.origin, o.dest];
      const straight = haversineKm(O[0], O[1], D[0], D[1]);
      const rates = o.rates || { pipeline: 0.05, road: 0.111, rail: 0.03, ship: 0.006, transfer: 2 };
      const needRoad = modes.road;
      if (straight < 1) return { alternatives, reasons: [{ combo: "all", reason: "origem e destino coincidem (menos de 1 km)" }], timings: T, straight_km: straight };

      await ensureTerminals();
      if (modes.road || modes.rail || modes.ship) await ensureRoad();
      if (modes.rail) await ensureRail();

      /* ---- road: O -> D ---- */
      let fromO = null, fromD = null;
      if (needRoad) {
        const t = tick();
        fromO = roadFrom(O[0], O[1], o.maxAccessKm);
        fromD = roadFrom(D[0], D[1], o.maxAccessKm);
        if (!fromO.snap) why("road", `nenhuma rodovia do grafo a menos de ${o.maxAccessKm} km da origem`);
        if (!fromD.snap) why("road", `nenhuma rodovia do grafo a menos de ${o.maxAccessKm} km do destino`);
        T.road_search_ms = tick() - t;
        if (fromO.snap && fromD.snap) {
          const rl = roadLegs(fromO, fromD.snap, D, {});
          if (rl) alternatives.push({ combo: "road", legs: asLegs(rl, "caminhão (rede rodoviária)"), transfers: 0, notes: [] });
          else why("road", "origem e destino ficam em partes desconexas do grafo rodoviário publicado");
        }
      } else {
        why("road", "caminhão não permitido");
      }

      /* ---- rail and ship through terminals ---- */
      const viaTerminals = (combo, accept, label) => {
        if (!modes[combo]) { why(combo, `${label} não permitido`); return null; }
        if (!needRoad) { why(combo, "o acesso aos terminais é por caminhão, que não está permitido"); return null; }
        if (!fromO.snap || !fromD.snap) { why(combo, "sem acesso rodoviário à origem ou ao destino"); return null; }
        const a = near(terminals, O[0], O[1], o.maxTerminalKm, accept).slice(0, o.candidates * 3);
        const b = near(terminals, D[0], D[1], o.maxTerminalKm, accept).slice(0, o.candidates * 3);
        const what = combo === "rail" ? "terminal ferroviário" : "porto marítimo";
        if (!a.length) why(combo, `nenhum ${what} a menos de ${o.maxTerminalKm} km da origem`);
        if (!b.length) why(combo, `nenhum ${what} a menos de ${o.maxTerminalKm} km do destino`);
        return a.length && b.length ? { a, b } : null;
      };
      const snapTerminals = (list, from) => {
        const out = [];
        for (const { t, km } of list) {
          const snap = roadSnap.query(t.lon, t.lat, o.maxAccessKm);
          if (!snap) continue;
          const r = routeKm(road, from.res, from.snap, snap);
          if (!r) continue;
          out.push({ t, straight_km: km, snap, road_km: r.km, node: r.node });
        }
        return out.sort((x, y) => x.road_km + x.snap.km - (y.road_km + y.snap.km)).slice(0, o.candidates);
      };

      // rail
      {
        const ends = viaTerminals("rail", isRailTerminal, "ferrovia");
        if (ends) {
          const t = tick();
          const A = snapTerminals(ends.a, fromO), B = snapTerminals(ends.b, fromD);
          if (!A.length || !B.length) why("rail", `nenhum terminal ferroviário a menos de ${o.maxAccessKm} km de uma rodovia do grafo`);
          const railA = A.map((x) => ({ x, snap: railSnap.query(x.t.lon, x.t.lat, o.maxAccessKm) })).filter((x) => x.snap);
          const railB = B.map((x) => ({ x, snap: railSnap.query(x.t.lon, x.t.lat, o.maxAccessKm) })).filter((x) => x.snap);
          if (A.length && B.length && (!railA.length || !railB.length)) why("rail", `terminais ferroviários a mais de ${o.maxAccessKm} km da malha ferroviária IBGE publicada (a proximidade não prova ligação)`);
          const found = [];
          for (const ra of railA) {
            const res = graphDijkstra(rail, seedsOf(rail, ra.snap));
            for (const rb of railB) {
              const rr = routeKm(rail, res, ra.snap, rb.snap);
              if (!rr) continue;
              const roadO = ra.x.road_km, roadD = rb.x.road_km;
              const kmBy = { road: roadO + roadD + ra.x.snap.km + rb.x.snap.km, rail: rr.km + ra.snap.km + rb.snap.km };
              found.push({ ra, rb, rr, res, kmBy, score: proxy(kmBy, 2, rates) });
            }
          }
          if (railA.length && railB.length && !found.length) why("rail", "terminais de origem e destino ficam em partes desconexas da malha ferroviária publicada");
          found.sort((x, y) => x.score - y.score);
          for (const f of found.slice(0, o.keep)) {
            const { ra, rb, rr } = f;
            const toA = roadLegs(fromO, ra.x.snap, [ra.x.t.lon, ra.x.t.lat], {});
            const toB = roadLegs(fromD, rb.x.snap, [rb.x.t.lon, rb.x.t.lat], {});
            if (!toA || !toB) continue;
            alternatives.push({
              combo: "rail", transfers: 2, terminals: { origin: ra.x.t.name, dest: rb.x.t.name },
              legs: [
                ...asLegs(toA, `caminhão até o terminal “${ra.x.t.name}”`),
                { mode: "rail", km: ra.snap.km, role: "ramal terminal–malha (linha reta; ligação não verificada)", coords: null },
                { mode: "rail", km: rr.km, role: "ferrovia (malha IBGE BC250)", coords: rr.node >= 0 ? pathCoords(rail, f.res, rr.node) : [] },
                { mode: "rail", km: rb.snap.km, role: "ramal terminal–malha (linha reta; ligação não verificada)", coords: null },
                ...asLegs(toB, `caminhão do terminal “${rb.x.t.name}”`).reverse(),
              ],
              notes: ["terminal a menos da distância máxima em linha reta é filtro, não prova de ligação nem de manuseio de CO₂"],
            });
          }
          T.rail_ms = tick() - t;
        }
      }

      // ship
      {
        const ends = viaTerminals("ship", isSeaPort, "navio");
        if (ends) {
          const t = tick();
          const A = snapTerminals(ends.a, fromO), B = snapTerminals(ends.b, fromD);
          if (!A.length || !B.length) why("ship", `nenhum porto marítimo a menos de ${o.maxAccessKm} km de uma rodovia do grafo`);
          const found = [];
          for (const a of A) for (const b of B) {
            if (a.t.id === b.t.id) continue;
            const m = sea.km[a.t.maritime_index * sea.n + b.t.maritime_index];
            if (m === 65535) continue;
            const seaKm = m + a.t.sea_access_km + b.t.sea_access_km;
            const kmBy = { road: a.road_km + b.road_km + a.snap.km + b.snap.km, ship: seaKm };
            found.push({ a, b, seaKm, kmBy, score: proxy(kmBy, 2, rates) });
          }
          if (A.length && B.length && !found.length) why("ship", "portos de origem e destino sem rota na matriz marítima publicada");
          found.sort((x, y) => x.score - y.score);
          for (const f of found.slice(0, o.keep)) {
            const toA = roadLegs(fromO, f.a.snap, [f.a.t.lon, f.a.t.lat], {});
            const toB = roadLegs(fromD, f.b.snap, [f.b.t.lon, f.b.t.lat], {});
            if (!toA || !toB) continue;
            alternatives.push({
              combo: "ship", transfers: 2, terminals: { origin: f.a.t.name, dest: f.b.t.name },
              legs: [
                ...asLegs(toA, `caminhão até o porto “${f.a.t.name}”`),
                { mode: "ship", km: f.seaKm, role: "navio (distância na rede marítima de 5 km, sem calado nem rota)", coords: [[f.a.t.lat, f.a.t.lon], [f.b.t.lat, f.b.t.lon]], schematic: true },
                ...asLegs(toB, `caminhão do porto “${f.b.t.name}”`).reverse(),
              ],
              notes: ["porto a menos da distância máxima em linha reta é filtro, não prova de ligação; calado e capacidade não verificados"],
            });
          }
          T.ship_ms = tick() - t;
        }
      }

      /* ---- pipeline (and pipeline + ship): one search on the surface window ---- */
      let pipeStats = null;
      if (modes.pipeline) {
        const t = tick();
        const wantShip = modes.ship && needRoad && fromD && fromD.snap;
        const nearO = wantShip ? near(terminals, O[0], O[1], o.maxTerminalKm, isSeaPort).slice(0, o.candidates) : [];
        const points = [O, D, ...nearO.map((p) => [p.t.lon, p.t.lat])];
        const win = windowFor(index.grid, albers, points, o.marginKm);
        if (win.cells > o.maxCells) {
          why("pipeline", `janela de ${Math.round(win.cells / 1e6 * 10) / 10} milhões de células excede o limite de ${o.maxCells / 1e6} milhões; reduza a margem`);
        } else {
          const surf = await loadWindow(io, index, win, cache);
          T.surface_load_ms = tick() - t;
          const cellKm = index.grid.cell_m / 1000;
          const place = (lon, lat) => {
            const [x, y] = albers.forward(lon, lat);
            const [r, c] = cellOf(index.grid, x, y);
            const lr = r - win.r0, lc = c - win.c0;
            if (lr < 0 || lc < 0 || lr >= win.rows || lc >= win.cols) return null;
            const land = nearestLand(surf.q, win.rows, win.cols, lr, lc, 3);
            return land ? { idx: land.r * win.cols + land.c, snap_km: land.d * cellKm } : null;
          };
          const so = place(O[0], O[1]), sd = place(D[0], D[1]);
          if (!so) why("pipeline", "origem fora do domínio terrestre do Brasil na superfície (a mais de 3 km de terra)");
          if (!sd) why("pipeline", "destino fora do domínio terrestre do Brasil na superfície (a mais de 3 km de terra)");
          if (so && sd) {
            const ports = nearO.map((p) => ({ ...p, cell: place(p.t.lon, p.t.lat) })).filter((p) => p.cell);
            const targets = [sd.idx, ...ports.map((p) => p.cell.idx)];
            const tt = tick();
            const search = gridDijkstra(surf.q, win.rows, win.cols, cellKm, so.idx, targets);
            T.pipeline_search_ms = tick() - tt;
            pipeStats = { cells: win.cells, settled: search.settled, blocks_loaded: surf.blocks_loaded, blocks_needed: surf.blocks_needed, bytes_gz: surf.bytes_gz };
            const toPath = (idx) => {
              const cells = tracePath(search.prev, idx);
              let km = 0;
              for (let i = 1; i < cells.length; i += 1) {
                const r0 = (cells[i - 1] / win.cols) | 0, c0 = cells[i - 1] - r0 * win.cols;
                const r1 = (cells[i] / win.cols) | 0, c1 = cells[i] - r1 * win.cols;
                km += cellKm * Math.hypot(r1 - r0, c1 - c0);
              }
              const step = Math.max(1, Math.floor(cells.length / 500));
              const coords = [];
              for (let i = 0; i < cells.length; i += step) {
                const r = (cells[i] / win.cols) | 0, c = cells[i] - r * win.cols;
                const [x, y] = cellCenter(index.grid, r + win.r0, c + win.c0);
                const [lon, lat] = albers.inverse(x, y);
                coords.push([lat, lon]);
              }
              return { km, coords };
            };
            if (Number.isFinite(search.dist[sd.idx])) {
              const p = toPath(sd.idx);
              alternatives.push({
                combo: "pipeline", transfers: 0,
                legs: [{ mode: "pipeline", km: p.km, role: "duto (menor custo na superfície 1 km, preset W1)", coords: p.coords }],
                surface_cost_km_eq: search.dist[sd.idx],
                notes: ["traçado de triagem em grade de 1 km; não é rota de engenharia; sem cobrança por travessia"],
              });
            } else why("pipeline", "sem caminho na superfície dentro da janela (use margem maior)");
            // pipeline to a port, ship, truck from the port near D
            if (modes.ship && needRoad) {
              if (!ports.length) why("pipeline_ship", `nenhum porto marítimo a menos de ${o.maxTerminalKm} km da origem`);
              const Bd = fromD.snap ? snapTerminals(near(terminals, D[0], D[1], o.maxTerminalKm, isSeaPort).slice(0, o.candidates * 3), fromD) : [];
              if (ports.length && !Bd.length) why("pipeline_ship", `nenhum porto marítimo a menos de ${o.maxTerminalKm} km do destino com acesso rodoviário`);
              const found = [];
              for (const pa of ports) {
                if (!Number.isFinite(search.dist[pa.cell.idx])) continue;
                for (const b of Bd) {
                  if (pa.t.id === b.t.id) continue;
                  const m = sea.km[pa.t.maritime_index * sea.n + b.t.maritime_index];
                  if (m === 65535) continue;
                  const seaKm = m + pa.t.sea_access_km + b.t.sea_access_km;
                  const pk = haversineKm(O[0], O[1], pa.t.lon, pa.t.lat) * 1.2;
                  found.push({ pa, b, seaKm, score: proxy({ pipeline: pk, ship: seaKm, road: b.road_km + b.snap.km }, 2, rates) });
                }
              }
              if (ports.length && Bd.length && !found.length) why("pipeline_ship", "sem rota marítima publicada entre o porto de origem e os de destino");
              found.sort((x, y) => x.score - y.score);
              let degenerate = false;
              let added = 0;
              for (const f of found.slice(0, o.keep)) {
                const pp = toPath(f.pa.cell.idx);
                if (pp.km < 1) { degenerate = true; continue; } // the origin is at the port: it is the ship combination
                const toB = roadLegs(fromD, f.b.snap, [f.b.t.lon, f.b.t.lat], {});
                if (!toB) continue;
                alternatives.push({
                  combo: "pipeline_ship", transfers: 2, terminals: { origin: f.pa.t.name, dest: f.b.t.name },
                  legs: [
                    { mode: "pipeline", km: pp.km, role: `duto até o porto “${f.pa.t.name}”`, coords: pp.coords },
                    { mode: "ship", km: f.seaKm, role: "navio (distância na rede marítima de 5 km, sem calado nem rota)", coords: [[f.pa.t.lat, f.pa.t.lon], [f.b.t.lat, f.b.t.lon]], schematic: true },
                    ...asLegs(toB, `caminhão do porto “${f.b.t.name}”`).reverse(),
                  ],
                  notes: ["porto a menos da distância máxima em linha reta é filtro, não prova de ligação; calado e capacidade não verificados"],
                });
                added += 1;
              }
              if (degenerate && !added) why("pipeline_ship", "o porto está a menos de 1 km da origem: o duto não existe e a cadeia equivale a caminhão + navio + caminhão");
            } else if (modes.ship) why("pipeline_ship", "o trecho final do porto ao destino é por caminhão, que não está permitido");
          }
        }
        T.pipeline_total_ms = tick() - t;
      } else {
        why("pipeline", "duto não permitido");
        if (modes.ship) why("pipeline_ship", "duto não permitido");
      }

      T.plan_ms = tick() - t0;
      return { alternatives, reasons, timings: T, straight_km: straight, pipeline: pipeStats, options: { ...o, rates: undefined } };
    }

    return { init, plan, albers: () => albers, loaded: () => ({ road: Boolean(road), rail: Boolean(rail) }), internals: { ensureRoad, ensureRail, ensureTerminals, get road() { return road; }, get rail() { return rail; }, get roadSnap() { return roadSnap; } } };
  }

  /* ---------- results: pricing request, best per combination, exports (no DOM) ---------- */
  const MODE_LABEL = { pipeline: "Duto", road: "Caminhão", rail: "Ferrovia", ship: "Navio" };
  const MODE_COLOR = { pipeline: "#0b3a66", road: "#c2410c", rail: "#3aa6bd", ship: "#1d4ed8" };
  const FLOW_FACTORS = [0.25, 0.5, 1, 2, 4];

  /* One entry per candidate; ids carry the position so the answer maps back. */
  function pricingRequest(candidates, annualT, options) {
    return {
      annual_t: annualT,
      alternatives: candidates.map((c, i) => ({
        id: String(i),
        legs: c.legs.map((l) => ({ mode: l.mode, km: l.km, role: l.role })),
        transfers: c.transfers || 0,
      })),
      options: options || {},
    };
  }

  /* The cheapest candidate of each combination by LCOT (the engine's number), cheapest first.
   * `priced` is the engine answer for pricingRequest(candidates, ...). */
  function bestPerCombo(candidates, priced) {
    const byId = new Map(priced.alternatives.map((a) => [a.id, a]));
    const best = new Map();
    candidates.forEach((c, i) => {
      const p = byId.get(String(i));
      if (!p || !Number.isFinite(p.lcot)) return;
      const cur = best.get(c.combo);
      if (!cur || p.lcot < cur.price.lcot) best.set(c.combo, { ...c, price: p, candidates_priced: 0 });
    });
    const counts = {};
    for (const c of candidates) counts[c.combo] = (counts[c.combo] || 0) + 1;
    const out = [...best.values()].sort((a, b) => a.price.lcot - b.price.lcot);
    out.forEach((a, k) => { a.id = `OD-${k + 1}`; a.name = COMBOS[a.combo]; a.candidates_priced = counts[a.combo]; });
    return out;
  }

  const kmByMode = (alt) => alt.price.km_by_mode;

  const csvCell = (v) => {
    if (v === null || v === undefined) return "";
    const t = typeof v === "object" ? JSON.stringify(v) : String(v);
    return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
  };

  function toCsv(record) {
    const header = ["alternative", "combination", "km_total", "km_pipeline", "km_road", "km_rail", "km_ship", "capex", "capex_annualized", "opex", "annual_total", "lcot", "currency", "year", "flows_kt_per_year", "seal", "out_of_domain", "not_included", "origin", "destination"];
    const o = record.request.origin.join(" "), d = record.request.dest.join(" ");
    const rows = record.result.alternatives.map((a) => {
      const k = a.price.km_by_mode;
      const p = a.price;
      return [a.id, a.name, p.km_total, k.pipeline || 0, k.road || 0, k.rail || 0, k.ship || 0, p.capex, p.capex_annualized, p.opex, p.annual_total, p.lcot, p.currency, p.year, record.request.annual_kt, p.seal.join("|"), p.out_of_domain, p.not_included.join(" | "), o, d];
    });
    return [header, ...rows].map((r) => r.map(csvCell).join(",")).join("\n") + "\n";
  }

  function toExportJson(record) {
    return JSON.stringify({
      schema: "geoinfra.modelar-od-run/1",
      name: record.name, created: record.created, pilot_id: record.pilot_id,
      request: record.request,
      status: "TRIAGEM: superfície W1 (HIPÓTESE), grafos IBGE/ANTAQ e terminais em linha reta; sem rota validada, sem prova de ligação ou de manuseio de CO₂",
      reasons: record.result.reasons, timings: record.timings, basis: record.result.basis,
      alternatives: record.result.alternatives,
    }, null, 1);
  }

  /* Alternatives of two runs matched by combination, with absolute and relative LCOT deltas. */
  function compareRuns(a, b) {
    const index = (r) => Object.fromEntries(r.result.alternatives.map((x) => [x.combo, x]));
    const ia = index(a), ib = index(b);
    const same = (() => {
      const x = a.result.alternatives[0]?.price, y = b.result.alternatives[0]?.price;
      return Boolean(x && y && x.currency === y.currency && x.year === y.year);
    })();
    const rows = [...new Set([...Object.keys(ia), ...Object.keys(ib)])].map((combo) => {
      const x = ia[combo]?.price.lcot ?? null, y = ib[combo]?.price.lcot ?? null;
      return {
        combo, name: COMBOS[combo], a: x, b: y,
        delta: x !== null && y !== null && same ? y - x : null,
        delta_pct: x !== null && y !== null && same && x !== 0 ? (100 * (y - x)) / x : null,
      };
    });
    return { comparable_basis: same, rows };
  }

  /* Whether anything the result depends on changed since it was calculated. */
  const fingerprint = (request) => JSON.stringify(request);

  const api = { makeAlbers, haversineKm, MinHeap, MULT, windowFor, loadWindow, gridDijkstra, tracePath, nearestLand, loadGraph, graphDijkstra, Snapper, seedsOf, routeKm, near, createOdEngine, DEFAULTS, COMBOS, cellOf, cellCenter, MODE_LABEL, MODE_COLOR, FLOW_FACTORS, pricingRequest, bestPerCombo, kmByMode, toCsv, toExportJson, compareRuns, fingerprint };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ModelarOdCore = api;
})(typeof self !== "undefined" ? self : globalThis);
