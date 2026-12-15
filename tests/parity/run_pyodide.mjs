// Runs every parity case under Pyodide (Node) and writes <outdir>/<case id>.json.
// usage: node run_pyodide.mjs <cases.json> <engine dir> <outdir>
// <engine dir> holds engine.json, the wheel and pilots/<id>.json (built by the test).
import { loadPyodide } from "pyodide";
import { createRequire } from "node:module";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, "..", "..");
const [casesFile, engineDir, outDir] = process.argv.slice(2);
const core = createRequire(import.meta.url)(path.join(repo, "site/static/js/modelar-engine-core.js"));
const cases = JSON.parse(fs.readFileSync(casesFile, "utf8")).cases;

const resolve = (p) =>
  p.startsWith("data:")
    ? path.join(repo, "site/static/data/modelar", p.slice(5))
    : path.join(engineDir, p);
const read = (p) => fs.readFileSync(resolve(p));
const exists = (p) => fs.existsSync(resolve(p));

// requirePortal:false only here: the parity test also covers the ES contract that
// ADR-0010 keeps out of the portal. The worker never sets it.
const engine = core.createEngine({
  loadPyodide,
  pyodideOptions: {},
  requirePortal: false,
  text: async (p) => read(p).toString("utf8"),
  bytes: async (p) => new Uint8Array(read(p)),
  optionalText: async (p) => (exists(p) ? read(p).toString("utf8") : null),
  sha256: async (b) => crypto.createHash("sha256").update(b).digest("hex"),
});

fs.mkdirSync(outDir, { recursive: true });
const load = await engine.init();
const summary = { load: load.timings, cases: {} };
for (const c of cases) {
  const r = await engine.run(c.pilot, c.preset, { options: c.options, configs: c.configs });
  fs.writeFileSync(path.join(outDir, c.id + ".json"), JSON.stringify(r.result));
  summary.cases[c.id] = r.timings;
}
fs.writeFileSync(path.join(outDir, "_timings.json"), JSON.stringify(summary, null, 1));
