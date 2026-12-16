// Every script of the portal must at least compile: a SyntaxError in one file blanks its view,
// and the unit tests of the pure helpers would not notice.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

// The engine worker is an ES module (import), which vm.Script cannot compile.
const MODULES = new Set(["modelar-engine-worker.js"]);
const FOLDER = path.join(__dirname, "../../site/static/js");
for (const name of fs.readdirSync(FOLDER).filter((f) => f.endsWith(".js") && !MODULES.has(f))) {
  test(`${name} compiles`, () => {
    assert.doesNotThrow(() => new vm.Script(fs.readFileSync(path.join(FOLDER, name), "utf8"), { filename: name }));
  });
}
