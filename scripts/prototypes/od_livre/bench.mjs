// Timing prototype: pipeline-only least cost on a test window, JS vs Pyodide.
// usage: node bench.mjs <surface.f32> <rows> <cols>   (uses tests/parity/node_modules/pyodide)
// Surface comes from make_surface.py. Nothing is written; results go to stdout as JSON.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { pathToFileURL } from "node:url";

const [file, R, C] = [process.argv[2], +process.argv[3], +process.argv[4]];
const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, "..", "..", "..");
const { loadPyodide } = await import(pathToFileURL(path.join(repo, "tests/parity/node_modules/pyodide/pyodide.mjs")).href);
const buf = fs.readFileSync(file);
const cost = new Float32Array(buf.buffer, buf.byteOffset, R * C);

// Binary heap on (key Float64, node Int32), lazy deletion.
function dijkstra(cost, R, C, src, dst) {
  const N = R * C, best = new Float64Array(N).fill(Infinity);
  const hk = new Float64Array(N * 4), hn = new Int32Array(N * 4); let hs = 0;
  const push = (k, n) => { let i = hs++; while (i > 0) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hn[i] = hn[p]; i = p; } hk[i] = k; hn[i] = n; };
  const pop = () => { const k = hk[0], n = hn[0]; const lk = hk[--hs], ln = hn[hs]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= hs) break; if (c + 1 < hs && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hn[i] = hn[c]; i = c; } hk[i] = lk; hn[i] = ln; return [k, n]; };
  const DR = [-1, -1, -1, 0, 0, 1, 1, 1], DC = [-1, 0, 1, -1, 1, -1, 0, 1], L = DR.map((r, i) => Math.hypot(r, DC[i]));
  best[src] = 0; push(0, src); let settled = 0;
  while (hs) {
    const [t, n] = pop(); if (t > best[n]) continue; settled++;
    if (n === dst) return { total: t, settled };
    const r = (n / C) | 0, c = n - r * C, cn = cost[n];
    for (let d = 0; d < 8; d++) {
      const nr = r + DR[d], nc = c + DC[d]; if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
      const m = nr * C + nc, cm = cost[m]; if (!isFinite(cm)) continue;
      if (DR[d] && DC[d] && (!isFinite(cost[r * C + nc]) && !isFinite(cost[nr * C + c]))) continue; // no squeeze
      const w = t + L[d] * 0.5 * (cn + cm); if (w < best[m]) { best[m] = w; push(w, m); }
    }
  }
  return { total: Infinity, settled };
}

const finiteNear = (r, c) => { for (let k = 0; k < 50; k++) for (let dr = -k; dr <= k; dr++) for (let dc = -k; dc <= k; dc++) { const rr = r + dr, cc = c + dc; if (rr >= 0 && rr < R && cc >= 0 && cc < C && isFinite(cost[rr * C + cc])) return [rr, cc]; } throw new Error("no finite cell"); };
const mid = [R >> 1, C >> 1];
const pairs = { diagonal: [[0, 0], [R - 1, C - 1]], horizontal: [[R >> 1, 0], [R >> 1, C - 1]], short: [finiteNear(...mid), finiteNear(mid[0] + (R >> 4), mid[1] + (C >> 4))] };
const med = (a) => a.sort((x, y) => x - y)[a.length >> 1];
const out = { rows: R, cols: C, cells: R * C, js: {}, node: process.version };
for (const [name, [[r1, c1], [r2, c2]]] of Object.entries(pairs)) {
  const ts = []; let res;
  for (let i = 0; i < 5; i++) { const t0 = performance.now(); res = dijkstra(cost, R, C, r1 * C + c1, r2 * C + c2); ts.push(performance.now() - t0); }
  out.js[name] = { ms_median: +med(ts).toFixed(1), total: +res.total.toFixed(3), settled: res.settled };
}

if (process.env.NO_PYODIDE !== "1") {
  const t0 = performance.now();
  const py = await loadPyodide();
  await py.loadPackage(["numpy", "scipy"]);
  out.pyodide_load_ms = +(performance.now() - t0).toFixed(0);
  py.FS.writeFile("/surface.f32", new Uint8Array(buf));
  py.FS.writeFile("/least_cost.py", fs.readFileSync(path.join(repo, "src/geoinfra/least_cost.py")));
  py.globals.set("R", R); py.globals.set("C", C); py.globals.set("PAIRS", py.toPy(Object.fromEntries(Object.entries(pairs))));
  await py.runPythonAsync(`
import sys, time, json, statistics
sys.path.insert(0, "/")
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from least_cost import least_cost_paths
cost = np.fromfile("/surface.f32", dtype="<f4").reshape(R, C).astype("float64")
def build(cost):
    rows, cols = cost.shape
    idx = np.arange(rows*cols).reshape(rows, cols)
    fin = np.isfinite(cost)
    S, T, W = [], [], []
    for dr, dc in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
        r0, r1 = max(0,-dr), rows-max(0,dr); c0, c1 = max(0,-dc), cols-max(0,dc)
        a = (slice(r0,r1), slice(c0,c1)); b = (slice(r0+dr,r1+dr), slice(c0+dc,c1+dc))
        ok = fin[a] & fin[b]
        if dr and dc:
            ok &= fin[r0:r1, c0+dc:c1+dc] | fin[r0+dr:r1+dr, c0:c1]
        w = np.hypot(dr,dc) * 0.5 * (cost[a] + cost[b])
        S.append(idx[a][ok]); T.append(idx[b][ok]); W.append(w[ok])
    S, T, W = map(np.concatenate, (S, T, W))
    return csr_matrix((W, (S, T)), shape=(rows*cols, rows*cols))
res = {"heapq": {}, "csgraph": {}}
t0 = time.perf_counter(); g = build(cost); res["csgraph_build_ms"] = round((time.perf_counter()-t0)*1000, 1); res["edges"] = int(g.nnz)
for name, ((r1,c1),(r2,c2)) in PAIRS.items():
    ts = []
    for _ in range(3):
        t0 = time.perf_counter(); out = least_cost_paths(cost, (r1,c1), {"g": [(r2,c2)]}); ts.append((time.perf_counter()-t0)*1000)
    res["heapq"][name] = {"ms_median": round(statistics.median(ts),1), "total": round(out["g"][0],3) if out["g"] else None}
    ts = []
    for _ in range(3):
        t0 = time.perf_counter(); d = dijkstra(g, directed=True, indices=r1*C+c1, limit=np.inf); ts.append((time.perf_counter()-t0)*1000)
    res["csgraph"][name] = {"ms_median": round(statistics.median(ts),1), "total": round(float(d[r2*C+c2]),3)}
RESULT = json.dumps(res, allow_nan=False)
`);
  out.pyodide = JSON.parse(py.globals.get("RESULT"));
}
console.log(JSON.stringify(out, null, 1));
