// Prices the legs of every OD case under Pyodide (Node) and writes <outfile> (JSON by case id).
// usage: node run_price_pyodide.mjs <od_price_cases.json> <engine dir> <outfile>
import { loadPyodide } from "pyodide";
import { createRequire } from "node:module";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, "..", "..");
const [casesFile, engineDir, outFile] = process.argv.slice(2);
const core = createRequire(import.meta.url)(path.join(repo, "site/static/js/modelar-engine-core.js"));
const cases = JSON.parse(fs.readFileSync(casesFile, "utf8")).cases;
const read = (p) => fs.readFileSync(path.join(engineDir, p));
const engine = core.createEngine({
  loadPyodide,
  pyodideOptions: {},
  text: async (p) => read(p).toString("utf8"),
  bytes: async (p) => new Uint8Array(read(p)),
  optionalText: async () => null,
  sha256: async (b) => crypto.createHash("sha256").update(b).digest("hex"),
});
await engine.init();
const out = {};
for (const c of cases) {
  const r = await engine.price({ annual_t: c.annual_t, alternatives: c.alternatives, options: c.options });
  out[c.id] = r.result;
}
fs.writeFileSync(outFile, JSON.stringify(out));
