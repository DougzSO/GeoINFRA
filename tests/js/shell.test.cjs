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
    return this._text + this.children.map((c) => (typeof c === "string" ? c : c.textContent)).join("");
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
      if (typeof c === "string") return;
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
    ["[data-view=\"dynamic\"]", "view-dynamic"], ["[data-view=\"corridors\"]", "view-corridors"],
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
      GeoInfraFetch: require("../../site/static/js/fetch-retry.js"),
      GeoInfraViews: {
        dynamic: () => ({ state: () => ({}), destroy: () => views.push("destroy-dynamic") }),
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
  return { stage, chooser, views, info };
};

const summaries = (stage) =>
  stage.find((n) => n.tag === "details" && n.dataset.section).map((d) => d.children[0].textContent);

test("the seven sections sit in the pilot header, not in the stage", async () => {
  const { stage, info } = await boot();
  const markers = stage.children.map((c) => c.children[0]?.marker ?? c.tag);
  // SP offers two tabs (dynamic view and the national free origin-destination view, ADR-0040)
  assert.deepStrictEqual(markers, ["div", "intro-sp", "view-dynamic", "section"]);
  assert.strictEqual(summaries(info).length, 7);
  assert.strictEqual(summaries(info)[0], "Identificação");
});

test("switching to ES shows the ES text only and destroys the SP view", async () => {
  const { stage, chooser, views, info } = await boot();
  chooser.value = "es";
  await chooser.listeners.change();
  // ES opens on the dynamic view (ADR-0036) under a bar of two tabs; the corridors view
  // (and its summary cards) is one click away and replaces the dynamic one.
  let markers = stage.children.map((c) => c.children[0]?.marker ?? c.tag);
  assert.deepStrictEqual(markers, ["div", "intro-es", "view-dynamic", "section"]);
  assert.deepStrictEqual(views, ["destroy-dynamic"]);
  assert.strictEqual(stage.find((n) => n.tag === "div" && n.children.length === 8).length, 0);
  const tabs = stage.find((n) => n.tag === "button");
  assert.deepStrictEqual(tabs.map((b) => b.dataset.view), ["dynamic", "corridors", "od"]);
  assert.deepStrictEqual(tabs.map((b) => b.attrs["aria-pressed"]), ["true", "false", "false"]);
  tabs[1].listeners.click();
  markers = stage.children.map((c) => c.children[0]?.marker ?? c.tag);
  assert.deepStrictEqual(markers, ["div", "intro-es", "div", "view-corridors", "section"]);
  assert.deepStrictEqual(views, ["destroy-dynamic", "destroy-dynamic"]);
  const cards = stage.find((n) => n.tag === "div" && n.children.length === 8);
  assert.strictEqual(cards.length, 1);
  assert.match(cards[0].textContent, /66 de 66/);
  const text = info.textContent;
  assert.match(text, /ArcelorMittal Tubar/);
  assert.doesNotMatch(text, /OSBRA|GASBOL|1,87/);
  assert.strictEqual(summaries(info).length, 7);
});
