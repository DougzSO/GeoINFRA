// Runs the real modelar-shell.js against a minimal DOM: no browser is needed.
// It checks the order of the blocks in the stage, the seven explainer sections
// and that switching pilot leaves nothing of the previous one behind.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SITE = path.join(__dirname, "../../site");
const registry = JSON.parse(fs.readFileSync(path.join(SITE, "static/data/modelar/pilots.json"), "utf8"));

class Node {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.dataset = {};
    this.attrs = {};
    this.listeners = {};
    this._text = "";
    this.hidden = false;
  }
  set textContent(value) {
    this._text = value;
    this.children = [];
  }
  get textContent() {
    return this._text + this.children.map((c) => c.textContent).join("");
  }
  append(...nodes) {
    this.children.push(...nodes.flat());
  }
  replaceChildren(...nodes) {
    this.children = [];
    this.append(...nodes);
  }
  setAttribute(name, value) {
    this.attrs[name] = value;
  }
  addEventListener(name, fn) {
    this.listeners[name] = fn;
  }
  find(predicate, out = []) {
    this.children.forEach((c) => {
      if (predicate(c)) out.push(c);
      c.find(predicate, out);
    });
    return out;
  }
}

const boot = async () => {
  const stage = new Node("div");
  const chooser = new Node("select");
  const info = new Node("header");
  const badge = new Node("span");
  const loading = new Node("p");
  const templates = {};
  const makeTemplate = (key, label) => {
    const template = new Node("template");
    template.content = { cloneNode: () => Object.assign(new Node("fragment"), { children: [Object.assign(new Node("div"), { marker: label })] }) };
    templates[key] = template;
  };
  [
    ["[data-pilot-intro=\"sp\"]", "intro-sp"], ["[data-pilot-intro=\"es\"]", "intro-es"],
    ["[data-view=\"inventory\"]", "view-inventory"], ["[data-view=\"corridors\"]", "view-corridors"],
    ["[data-pilot-notes=\"sp\"]", "notes-sp"], ["[data-pilot-notes=\"es\"]", "notes-es"],
  ].forEach(([selector, label]) => makeTemplate(`template${selector}`, label));

  const root = {
    dataset: { root: "/d/" },
    querySelector(selector) {
      return { "#modelar-pilot-select": chooser, ".modelar-pilot-status": badge, ".modelar-pilot-info": info, ".modelar-stage": stage, ".modelar-loading": loading }[selector] ?? templates[selector] ?? null;
    },
  };
  chooser.append = function (...options) { this.options = options; };
  const views = [];
  const sandbox = {
    window: {
      L: {},
      location: { search: "" },
      history: { replaceState() {} },
      GeoInfraPilots: { createLoader: () => ({ select: () => ({}) }) },
      GeoInfraViews: {
        inventory: () => ({ state: () => ({}), destroy: () => views.push("destroy-inventory") }),
        corridors: () => ({ state: () => ({}), destroy: () => views.push("destroy-corridors") }),
      },
    },
    document: {
      getElementById: () => root,
      createElement: (tag) => new Node(tag),
    },
    URLSearchParams,
    Option: function (text, value) { return { text, value }; },
    fetch: async () => ({ ok: true, status: 200, json: async () => registry }),
  };
  sandbox.window.document = sandbox.document;
  sandbox.window.URLSearchParams = URLSearchParams;
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(SITE, "static/js/modelar-shell.js"), "utf8"), sandbox);
  await new Promise((resolve) => setTimeout(resolve, 20));
  return { stage, chooser, views };
};

const summaries = (stage) =>
  stage.find((n) => n.tag === "details").map((d) => d.children[0].textContent);

test("the explainer sits between the warning and the view, with seven sections", async () => {
  const { stage } = await boot();
  const markers = stage.children.map((c) => c.children[0]?.marker ?? c.tag);
  assert.deepStrictEqual(markers, ["intro-sp", "section", "view-inventory", "notes-sp"]);
  assert.strictEqual(summaries(stage).length, 7);
  assert.deepStrictEqual(summaries(stage)[0], "Identificação");
});

test("switching to ES shows the ES text only and destroys the SP view", async () => {
  const { stage, chooser, views } = await boot();
  chooser.value = "es";
  await chooser.listeners.change();
  const markers = stage.children.map((c) => c.children[0]?.marker ?? c.tag);
  assert.deepStrictEqual(markers, ["intro-es", "section", "view-corridors", "notes-es"]);
  assert.deepStrictEqual(views, ["destroy-inventory"]);
  const text = stage.textContent;
  assert.match(text, /ArcelorMittal Tubar/);
  assert.doesNotMatch(text, /OSBRA|GASBOL|1,87/);
  assert.strictEqual(summaries(stage).length, 7);
});
