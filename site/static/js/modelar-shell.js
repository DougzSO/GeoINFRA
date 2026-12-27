// Pilot selector of the Modelar page. Each selection discards the previous view
// and mounts a new one, so nothing of one pilot can remain under another.
(() => {
  const root = document.getElementById("modelar");
  if (!root || !window.L) return;

  const loader = window.GeoInfraPilots.createLoader((url) => fetch(url), root.dataset.root);
  const retry = window.GeoInfraFetch;
  const chooser = root.querySelector("#modelar-pilot-select");
  const badge = root.querySelector(".modelar-pilot-status");
  const info = root.querySelector(".modelar-pilot-info");
  const stage = root.querySelector(".modelar-stage");
  const loading = root.querySelector(".modelar-loading");
  const saved = {}; // view state of each pilot, kept while the page is open
  let pilots = [];
  let sections = [];
  let current = null;
  let currentView = null; // name of the mounted view; the pilot may offer others (view_tabs)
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
  // Summary cards for pilots whose view does not draw its own.
  const indicators = (pilot) => {
    if (!pilot.indicators?.length) return [];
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

  // Long texts (description, seven sections, sources, protected content, methodological notes)
  // live in one collapsed block; above the map there is a single warning line.
  const MODAL_NAMES = { pipeline: "Duto", road: "Rodoviário", rail: "Ferroviário", waterway: "Hidroviário" };
  const about = (pilot, notes) => {
    const block = element("details");
    block.className = "modelar-about";
    block.dataset.about = pilot.id;
    const document_ = pilot.case_document && root.dataset.repo
      ? (() => {
        const link = element("a", "Documento do caso (repositório)");
        link.href = `${root.dataset.repo}/blob/main/${pilot.case_document}`;
        const p = element("p");
        p.append(link);
        return [p];
      })()
      : [];
    block.append(
      element("summary", "Sobre este caso de estudo"),
      element("p", pilot.description),
      element("p", pilot.view === "dynamic"
        ? "Esta visão executa o motor de triagem no seu navegador (Pyodide): alternativas exploratórias a partir de grafos pré-calculados; não são rotas aprovadas."
        : "Portal estático: a troca de piloto carrega dados já gravados e não recalcula rotas nem redes."),
      ...explainer(pilot),
      ...list("Fontes do piloto", pilot.sources),
      ...list("Conteúdo protegido", [pilot.protected_content]),
      ...notes,
      ...document_
    );
    return block;
  };

  // Analysed modes and the ones not enabled (with the reason), from the pilot contract.
  const modesBlock = (pilot) => {
    const entries = Object.entries(pilot.modes ?? {});
    if (!entries.length) return [];
    const on = entries.filter(([, m]) => m.enabled);
    const off = entries.filter(([, m]) => !m.enabled);
    const block = element("section");
    block.className = "modelar-modes";
    const analysed = element("p");
    analysed.append(element("strong", "Modais analisados: "));
    analysed.append(on.length
      ? on.map(([k, m]) => `${MODAL_NAMES[k] ?? k}${m.nodes?.length ? ` (nós: ${m.nodes.join(", ")})` : ""}: ${m.note}`).join("; ")
      : "nenhum");
    const blocked = element("p");
    blocked.append(element("strong", "Modais não habilitados: "));
    blocked.append(off.length ? off.map(([k, m]) => `${MODAL_NAMES[k] ?? k}, porque ${m.note}`).join("; ") : "nenhum");
    block.append(analysed, blocked);
    return [block];
  };

  const clone = (selector) => {
    const template = root.querySelector(`template${selector}`);
    return template ? [template.content.cloneNode(true)] : [];
  };

  const describe = (pilot) => {
    badge.textContent = pilot.status;
    info.replaceChildren(element("h2", `Piloto ${pilot.name}`), about(pilot, clone(`[data-pilot-notes="${pilot.id}"]`)));
  };

  // A pilot may offer more than one view of the same data (view_tabs in pilots.json).
  const tabs = (pilot, name) => {
    if ((pilot.view_tabs?.length ?? 0) < 2) return [];
    const bar = element("div");
    bar.className = "modelar-view-tabs";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Visão do piloto");
    bar.append(...pilot.view_tabs.map((tab) => {
      const button = element("button", tab.label);
      button.type = "button";
      button.dataset.view = tab.view;
      button.setAttribute("aria-pressed", String(tab.view === name));
      button.addEventListener("click", () => tab.view !== currentView && show(pilot, tab.view));
      return button;
    }));
    return [bar];
  };

  // Unmounts the mounted view: its map, listeners and pending engine call go away. A view that
  // fails to unmount never blocks the next one.
  const unmount = () => {
    if (!view) return;
    const old = view;
    view = null;
    try { saved[`${current.id}:${currentView}`] = old.state(); } catch (error) { console.warn("view state not saved:", error); }
    try { old.destroy(); } catch (error) { console.warn("view not unmounted cleanly:", error); }
  };

  const show = (pilot, name = pilot.view) => {
    unmount();
    current = pilot;
    currentView = name;
    chooser.value = pilot.id;
    root.dataset.pilot = pilot.id;
    root.dataset.activeView = name;
    stage.replaceChildren();
    const context = loader.select(pilot);
    describe(pilot);
    const factory = window.GeoInfraViews?.[name];
    if (!ready(pilot) || !factory) {
      stage.append(element("p", `Piloto em preparação: ainda não há dados publicados de ${pilot.name}.`));
      return;
    }
    stage.append(...tabs(pilot, name), ...clone(`[data-pilot-intro="${pilot.id}"]`), ...((pilot.indicators_view ?? pilot.view) === name ? indicators(pilot) : []), ...clone(`[data-view="${name}"]`), ...(name === "od" ? [] : modesBlock(pilot)));
    try {
      view = factory(stage, context, saved[`${pilot.id}:${name}`]);
    } catch (error) {
      // the selector and the tabs keep working; the failure is a readable warning
      view = null;
      stage.append(element("p", `Aviso: a visão “${name}” não pôde ser montada (${error.message}). Troque de piloto ou de aba para tentar de novo.`));
    }
  };

  const start = async () => {
    const response = await retry.fetchRetry((url) => fetch(url), `${root.dataset.root}pilots.json`);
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
      // Parameters of a shared link belong to the corridors view when the pilot offers it.
      const linked = pilot.view_tabs?.some((tab) => tab.view === "corridors") ? "corridors" : pilot.view;
      if (params.has("pilot") ? [...params.keys()].length > 1 : legacy) saved[`${pilot.id}:${linked}`] = params;
      // The home page opens on the view it names (two free points), unless the link asks for something else.
      const preferred = !params.toString() && pilot.view_tabs?.some((tab) => tab.view === root.dataset.defaultView)
        ? root.dataset.defaultView
        : pilot.view;
      show(pilot, legacy || [...params.keys()].length > 1 ? linked : preferred);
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
