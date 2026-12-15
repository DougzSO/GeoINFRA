// Pilot selector of the Modelar page. Each selection discards the previous view
// and mounts a new one, so nothing of one pilot can remain under another.
(() => {
  const root = document.getElementById("modelar");
  if (!root || !window.L) return;

  const loader = window.GeoInfraPilots.createLoader((url) => fetch(url), root.dataset.root);
  const chooser = root.querySelector("#modelar-pilot-select");
  const badge = root.querySelector(".modelar-pilot-status");
  const info = root.querySelector(".modelar-pilot-info");
  const stage = root.querySelector(".modelar-stage");
  const loading = root.querySelector(".modelar-loading");
  const saved = {}; // view state of each pilot, kept while the page is open
  let pilots = [];
  let sections = [];
  let current = null;
  let view = null;

  const element = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const list = (title, entries) => {
    if (!entries.length) return [];
    const block = element("details");
    const items = element("ul");
    items.append(...entries.map((text) => element("li", text)));
    block.append(element("summary", title), items);
    return [block];
  };
  // Same seven sections for every pilot, inside the pilot header; each pilot
  // supplies its own text in pilots.json.
  const explainer = (pilot) =>
    sections.flatMap(({ id, title }, index) => {
      const items = pilot.explainer?.[id] ?? [];
      if (!items.length) return [];
      const block = element("details");
      block.dataset.section = id;
      block.open = index === 0 || id === "status";
      const entries = element("ul");
      entries.append(...items.map((text) => element("li", text)));
      block.append(element("summary", title), entries);
      return [block];
    });
  // Summary cards for pilots whose view does not draw its own (the inventory view does).
  const indicators = (pilot) => {
    if (!pilot.indicators?.length || pilot.view === "inventory") return [];
    const row = element("div");
    row.className = "modelar-indicators";
    row.append(...pilot.indicators.map(([label, value, unit]) => {
      const card = element("div");
      card.append(element("strong", unit ? `${value} ${unit}` : value), label);
      return card;
    }));
    return [row];
  };
  const ready = (pilot) => Boolean(pilot.view && pilot.data);

  const describe = (pilot) => {
    badge.textContent = pilot.status;
    info.replaceChildren(
      element("h2", `Piloto ${pilot.name}`),
      element("p", pilot.description),
      element("p", pilot.view === "dynamic"
        ? "Esta visão executa o motor de triagem no seu navegador (Pyodide): alternativas exploratórias a partir de grafos pré-calculados; não são rotas aprovadas."
        : "Portal estático: a troca de piloto carrega dados já gravados e não recalcula rotas nem redes."),
      ...explainer(pilot),
      ...list("Fontes do piloto", pilot.sources),
      ...list("Conteúdo protegido", [pilot.protected_content])
    );
  };

  const clone = (selector) => {
    const template = root.querySelector(`template${selector}`);
    return template ? [template.content.cloneNode(true)] : [];
  };

  const show = (pilot) => {
    if (view) {
      saved[current.id] = view.state();
      view.destroy();
      view = null;
    }
    current = pilot;
    chooser.value = pilot.id;
    root.dataset.pilot = pilot.id;
    stage.replaceChildren();
    const context = loader.select(pilot);
    describe(pilot);
    const factory = window.GeoInfraViews?.[pilot.view];
    if (!ready(pilot) || !factory) {
      stage.append(element("p", `Piloto em preparação: ainda não há dados publicados de ${pilot.name}.`));
      return;
    }
    stage.append(...clone(`[data-pilot-intro="${pilot.id}"]`), ...indicators(pilot), ...clone(`[data-view="${pilot.view}"]`), ...clone(`[data-pilot-notes="${pilot.id}"]`));
    view = factory(stage, context, saved[pilot.id]);
  };

  const start = async () => {
    const response = await fetch(`${root.dataset.root}pilots.json`);
    if (!response.ok) throw new Error(`pilots.json: HTTP ${response.status}`);
    const registry = await response.json();
    sections = registry.explainer_sections ?? [];
    pilots = [...registry.pilots].sort((a, b) => a.priority - b.priority);
    chooser.append(...pilots.map((pilot) => new Option(`${pilot.name}${ready(pilot) ? "" : " (em preparação)"}`, pilot.id)));
    chooser.disabled = false;
    loading.hidden = true;

    const params = new URLSearchParams(window.location.search);
    // Links shared before the selector existed all point to the legacy pilot.
    const legacy = ["origin_id", "destination_id", "scenario", "reason", "corridor", "layers", "view"].some((name) => params.has(name));
    const id = params.get("pilot") ?? (legacy ? registry.legacy_link_pilot : registry.default_pilot);
    const pilot = pilots.find((item) => item.id === id);
    if (!pilot) {
      loading.hidden = false;
      loading.textContent = `Piloto desconhecido: “${id}”. Escolha um piloto na lista.`;
      chooser.selectedIndex = -1;
    } else {
      if (params.has("pilot") ? [...params.keys()].length > 1 : legacy) saved[pilot.id] = params;
      show(pilot);
    }

    chooser.addEventListener("change", () => {
      loading.hidden = true;
      window.history.replaceState(null, "", `?pilot=${encodeURIComponent(chooser.value)}`);
      show(pilots.find((item) => item.id === chooser.value));
    });
  };

  start().catch((error) => {
    loading.textContent = `Não foi possível carregar o registro de pilotos (${error.message}).`;
  });
})();
