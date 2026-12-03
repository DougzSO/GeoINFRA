(() => {
  "use strict";

  const form = document.getElementById("scenario-form");
  if (!form || form.dataset.initialized === "true") return;
  form.dataset.initialized = "true";

  const DB_NAME = "geoinfra-workspace";
  const DB_VERSION = 1;
  const SCENARIOS = "scenarios";
  const RUNS = "runs";
  const byId = (id) => document.getElementById(id);
  const preview = byId("scenario-json-preview");
  const feedback = byId("scenario-feedback");
  const downloadButton = byId("scenario-download");
  const saveButton = byId("scenario-save");
  const runButton = byId("scenario-create-run");
  let currentPayload = null;
  let currentSaved = false;
  let dbPromise;
  let pickerMap = null;
  const coordinateMarkers = { origin: null, destination: null };
  const coordinates = { origin: null, destination: null };

  const now = () => new Date().toISOString();
  const makeId = (prefix) => {
    const token = window.crypto?.randomUUID
      ? window.crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
    return `${prefix}-${token}`;
  };
  const clone = (value) => JSON.parse(JSON.stringify(value));
  const escapeText = (value) => String(value ?? "");

  function openDatabase() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error("Este navegador não disponibiliza IndexedDB. O download JSON continua disponível, mas a biblioteca local não poderá ser usada."));
        return;
      }
      const request = indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = () => {
        const database = request.result;
        if (!database.objectStoreNames.contains(SCENARIOS)) {
          const store = database.createObjectStore(SCENARIOS, { keyPath: "scenario_id" });
          store.createIndex("updated_at", "metadata.updated_at", { unique: false });
        }
        if (!database.objectStoreNames.contains(RUNS)) {
          const store = database.createObjectStore(RUNS, { keyPath: "run_id" });
          store.createIndex("scenario_id", "scenario_id", { unique: false });
        }
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error || new Error("Não foi possível abrir a biblioteca local."));
      request.onblocked = () => reject(new Error("A biblioteca está aberta em outra versão da página. Feche outras abas do GeoINFRA e tente novamente."));
    });
    return dbPromise;
  }

  async function storeRequest(storeName, mode, operation) {
    const database = await openDatabase();
    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, mode);
      const store = transaction.objectStore(storeName);
      let result;
      try {
        result = operation(store);
      } catch (error) {
        reject(error);
        return;
      }
      transaction.oncomplete = () => resolve(result?.result);
      transaction.onerror = () => reject(transaction.error || new Error("Falha na operação da biblioteca local."));
      transaction.onabort = () => reject(transaction.error || new Error("Operação cancelada."));
    });
  }

  async function getAll(storeName) {
    const database = await openDatabase();
    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const request = transaction.objectStore(storeName).getAll();
      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => reject(request.error || new Error("Falha ao ler a biblioteca."));
    });
  }

  async function getById(storeName, key) {
    const database = await openDatabase();
    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readonly");
      const request = transaction.objectStore(storeName).get(key);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error || new Error("Falha ao consultar registro."));
    });
  }

  async function putRecord(storeName, record) {
    const database = await openDatabase();
    return new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, "readwrite");
      transaction.objectStore(storeName).put(record);
      transaction.oncomplete = () => resolve(record);
      transaction.onerror = () => reject(transaction.error || new Error("Falha ao salvar registro."));
    });
  }

  async function deleteScenarioAndRuns(scenarioId) {
    const database = await openDatabase();
    const records = await getAll(RUNS);
    return new Promise((resolve, reject) => {
      const transaction = database.transaction([SCENARIOS, RUNS], "readwrite");
      transaction.objectStore(SCENARIOS).delete(scenarioId);
      records.filter((item) => item.scenario_id === scenarioId).forEach((item) => {
        transaction.objectStore(RUNS).delete(item.run_id);
      });
      transaction.oncomplete = resolve;
      transaction.onerror = () => reject(transaction.error || new Error("Falha ao excluir cenário e registros relacionados."));
    });
  }

  function downloadJSON(payload, filename) {
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function setFeedback(message, kind = "info") {
    feedback.textContent = message;
    feedback.dataset.kind = kind;
  }

  function setRunFeedback(message) {
    const target = byId("scenario-run-feedback");
    if (target) target.textContent = message;
  }

  function markFormDirty() {
    if (!currentPayload) return;
    currentSaved = false;
    downloadButton.disabled = true;
    saveButton.disabled = true;
    runButton.disabled = true;
    setFeedback("Há alterações no formulário. Gere/atualize o JSON antes de salvar ou preparar uma execução.", "info");
  }

  function endpointCoordinates(endpoint) {
    const item = endpoint?.coordinates;
    if (!item || !Number.isFinite(Number(item.latitude)) || !Number.isFinite(Number(item.longitude))) return null;
    return { latitude: Number(item.latitude), longitude: Number(item.longitude), crs: item.crs || "EPSG:4326" };
  }

  function updateCoordinateDisplay(target) {
    const coord = coordinates[target];
    const title = target === "origin" ? "Origem" : "Destino";
    const display = byId(`scenario-${target}-coordinate`);
    const latInput = byId(`scenario-${target}-lat`);
    const lngInput = byId(`scenario-${target}-lng`);
    if (display) display.textContent = coord
      ? `${coord.latitude.toFixed(6)}, ${coord.longitude.toFixed(6)} · EPSG:4326`
      : "Não selecionada";
    if (latInput) latInput.value = coord ? String(coord.latitude) : "";
    if (lngInput) lngInput.value = coord ? String(coord.longitude) : "";
    if (coordinateMarkers[target] && !coord) {
      pickerMap?.removeLayer(coordinateMarkers[target]);
      coordinateMarkers[target] = null;
    }
    if (pickerMap && coord) {
      const color = target === "origin" ? "#159b91" : "#4778c7";
      if (coordinateMarkers[target]) pickerMap.removeLayer(coordinateMarkers[target]);
      coordinateMarkers[target] = L.circleMarker([coord.latitude, coord.longitude], {
        radius: 8, color: "#ffffff", weight: 2, fillColor: color, fillOpacity: 1
      }).addTo(pickerMap).bindTooltip(title, { direction: "top" });
    }
  }

  function initializePickerMap() {
    const container = byId("scenario-location-map");
    if (!container) return;
    if (!window.L || typeof L.map !== "function") {
      container.textContent = "Não foi possível carregar o mapa. Use os demais campos e importe/exporte o JSON normalmente.";
      return;
    }
    pickerMap = L.map(container, { scrollWheelZoom: true, dragging: true, zoomControl: true }).setView([-14.2, -51.9], 4);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(pickerMap);
    const epeToggle = byId("scenario-picker-epe-toggle");
    const epeStatus = byId("scenario-picker-epe-status");
    let epePickerLayer = null;
    epeToggle?.addEventListener("change", async () => {
      if (!epeToggle.checked) {
        if (epePickerLayer) pickerMap.removeLayer(epePickerLayer);
        if (epeStatus) epeStatus.textContent = "Camada EPE oculta.";
        return;
      }
      if (epePickerLayer) { epePickerLayer.addTo(pickerMap); return; }
      if (epeStatus) epeStatus.textContent = "Consultando gasodutos da EPE...";
      const endpoint = "https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55/query";
      const query = new URLSearchParams({ where: "1=1", outFields: "OBJECTID,Nome_Dut_1,Categoria", returnGeometry: "true", outSR: "4326", resultRecordCount: "2000", f: "geojson" });
      try {
        const response = await fetch(`${endpoint}?${query.toString()}`, { headers: { Accept: "application/geo+json, application/json" }, mode: "cors", credentials: "omit" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const payload = await response.json();
        if (!Array.isArray(payload.features)) throw new Error(payload.error?.message || "Resposta sem feições GeoJSON.");
        epePickerLayer = L.geoJSON(payload, { style: (feature) => {
          const category = feature?.properties?.Categoria;
          const colors = { Existente: "#159b91", Previsto: "#e3a33f", Indicativo: "#8297a7", Autorizado: "#9274d6" };
          return { color: colors[category] || "#159b91", weight: 3, opacity: .9, dashArray: category === "Previsto" ? "8 6" : null };
        }, onEachFeature: (feature, layer) => {
          const name = document.createElement("span"); name.textContent = feature.properties?.Nome_Dut_1 || "Gasoduto EPE";
          layer.bindTooltip(name.textContent);
        }}).addTo(pickerMap);
        if (epeStatus) epeStatus.textContent = `${payload.features.length} feições EPE carregadas como referência visual. A seleção de pontos não faz snap à rede.`;
      } catch (error) {
        epeToggle.checked = false;
        if (epeStatus) epeStatus.textContent = `Não foi possível carregar a camada EPE neste mapa (${error.message}). A seleção por coordenadas continua disponível.`;
      }
    });
    pickerMap.on("click", (event) => {
      const selected = form.querySelector('input[name="location_target"]:checked')?.value || "origin";
      coordinates[selected] = {
        latitude: Number(event.latlng.lat.toFixed(6)),
        longitude: Number(event.latlng.lng.toFixed(6)),
        crs: "EPSG:4326"
      };
      updateCoordinateDisplay(selected);
      markFormDirty();
      setFeedback(`${selected === "origin" ? "Origem" : "Destino"} definida no mapa. A coordenada ainda não está associada a um ativo ou nó da rede.`, "info");
      if (coordinates.origin && coordinates.destination) {
        const bounds = L.latLngBounds(
          [coordinates.origin.latitude, coordinates.origin.longitude],
          [coordinates.destination.latitude, coordinates.destination.longitude]
        );
        pickerMap.fitBounds(bounds, { padding: [35, 35], maxZoom: 8 });
      }
    });
    window.setTimeout(() => pickerMap?.invalidateSize(), 150);
  }

  function setCoordinatesFromPayload(payload) {
    for (const target of ["origin", "destination"]) {
      coordinates[target] = endpointCoordinates(payload?.[target]);
      updateCoordinateDisplay(target);
    }
    if (pickerMap) {
      const points = [coordinates.origin, coordinates.destination].filter(Boolean);
      if (points.length === 1) pickerMap.setView([points[0].latitude, points[0].longitude], 8);
      if (points.length === 2) pickerMap.fitBounds(
        L.latLngBounds(points.map((item) => [item.latitude, item.longitude])),
        { padding: [35, 35], maxZoom: 8 }
      );
    }
  }

  function buildPayload() {
    const data = new FormData(form);
    const flowText = String(data.get("flow_rate") || "").trim();
    const yearText = String(data.get("reference_year") || "").trim();
    const existing = currentPayload || {};
    const endpoint = (name) => ({
      label: String(data.get(name) || "").trim(),
      node_id: existing[name]?.node_id || null,
      coordinates: coordinates[name] ? clone(coordinates[name]) : null
    });
    return {
      schema_version: "1.0",
      scenario_id: existing.scenario_id || makeId("scn"),
      title: String(data.get("title") || "").trim(),
      status: "draft",
      description: "Rascunho criado no portal GeoINFRA. Não representa cenário validado.",
      study_area: String(data.get("study_area") || "").trim() || null,
      reference_year: yearText ? Number(yearText) : null,
      fluid: {
        name: existing.fluid?.name || "Corrente de CO2 a caracterizar",
        phase: String(data.get("phase")),
        composition_basis: existing.fluid?.composition_basis || "unspecified",
        composition_note: String(data.get("composition_note") || "").trim(),
        components: Array.isArray(existing.fluid?.components) ? existing.fluid.components : [],
        flow_rate: { value: flowText ? Number(flowText) : null, unit: String(data.get("flow_unit")) }
      },
      origin: endpoint("origin"),
      destination: endpoint("destination"),
      candidate_modes: data.getAll("mode"),
      constraints: String(data.get("constraints") || "").split(/\r?\n/).map((item) => item.trim()).filter(Boolean),
      assumptions: Array.isArray(existing.assumptions) ? existing.assumptions : [],
      evidence: Array.isArray(existing.evidence) ? existing.evidence : [],
      metadata: {
        ...(existing.metadata || {}),
        created_at: existing.metadata?.created_at || now(),
        updated_at: now(),
        created_with: "GeoINFRA scenario workspace",
        storage: "browser-indexeddb-local"
      }
    };
  }

  function showPayload(payload) {
    currentPayload = clone(payload);
    preview.textContent = JSON.stringify(currentPayload, null, 2);
    downloadButton.disabled = false;
    saveButton.disabled = false;
    runButton.disabled = !currentSaved;
  }

  function loadPayloadIntoForm(payload) {
    currentPayload = clone(payload);
    const fluid = payload.fluid || {};
    form.elements.namedItem("title").value = payload.title || "";
    form.elements.namedItem("study_area").value = payload.study_area || "";
    form.elements.namedItem("origin").value = payload.origin?.label || "";
    form.elements.namedItem("destination").value = payload.destination?.label || "";
    form.elements.namedItem("phase").value = fluid.phase || "unspecified";
    form.elements.namedItem("flow_rate").value = fluid.flow_rate?.value ?? "";
    form.elements.namedItem("flow_unit").value = fluid.flow_rate?.unit || "t/year";
    form.elements.namedItem("reference_year").value = payload.reference_year ?? "";
    form.elements.namedItem("composition_note").value = fluid.composition_note || "";
    form.elements.namedItem("constraints").value = (payload.constraints || []).join("\n");
    form.querySelectorAll('input[name="mode"]').forEach((input) => {
      input.checked = (payload.candidate_modes || []).includes(input.value);
    });
    setCoordinatesFromPayload(payload);
    showPayload(payload);
    return payload;
  }

  function minimallyValidScenario(payload) {
    return Boolean(
      payload && typeof payload === "object" &&
      typeof payload.scenario_id === "string" && payload.scenario_id.trim() &&
      typeof payload.title === "string" && payload.title.trim() &&
      payload.fluid && typeof payload.fluid === "object" &&
      payload.origin && typeof payload.origin === "object" &&
      payload.destination && typeof payload.destination === "object" &&
      Array.isArray(payload.candidate_modes)
    );
  }

  function renderScenarioList(items) {
    const target = byId("scenario-library-list");
    const count = byId("scenario-library-count");
    target.replaceChildren();
    count.textContent = `${items.length} ${items.length === 1 ? "cenário" : "cenários"}`;
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "scenario-empty-state";
      empty.textContent = "Nenhum cenário salvo neste navegador. Gere um rascunho e selecione Salvar na biblioteca local.";
      target.appendChild(empty);
      return;
    }
    items.sort((a, b) => String(b.metadata?.updated_at || "").localeCompare(String(a.metadata?.updated_at || "")));
    const query = String(byId("scenario-library-search")?.value || "").trim().toLocaleLowerCase("pt-BR");
    const filtered = query ? items.filter((item) => `${item.title || ""} ${item.study_area || ""} ${item.scenario_id || ""}`.toLocaleLowerCase("pt-BR").includes(query)) : items;
    const visible = filtered.slice(0, 50);
    for (const item of visible) {
      const card = document.createElement("article");
      card.className = "scenario-library-card";
      const heading = document.createElement("div");
      heading.className = "scenario-library-card-heading";
      const title = document.createElement("strong");
      title.textContent = item.title || item.scenario_id;
      const badge = document.createElement("span");
      badge.className = "scenario-state-badge";
      badge.textContent = item.status || "draft";
      heading.append(title, badge);
      const meta = document.createElement("p");
      meta.textContent = `${item.study_area || "Área não informada"} · atualizado em ${item.metadata?.updated_at ? new Date(item.metadata.updated_at).toLocaleString("pt-BR") : "data não informada"}`;
      const actions = document.createElement("div");
      actions.className = "scenario-card-actions";
      const buttons = [
        ["load", "Abrir"], ["duplicate", "Duplicar"],
        ["export", "Exportar"],
        [item.status === "archived" ? "restore" : "archive", item.status === "archived" ? "Restaurar" : "Arquivar"],
        ["delete", "Excluir"]
      ];
      for (const [action, label] of buttons) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "scenario-mini-button";
        button.dataset.action = action;
        button.dataset.id = item.scenario_id;
        button.textContent = label;
        actions.appendChild(button);
      }
      card.append(heading, meta, actions);
      target.appendChild(card);
    }
    if (filtered.length > visible.length) {
      const summary = document.createElement("p");
      summary.className = "scenario-list-summary";
      summary.textContent = `Exibindo os ${visible.length} mais recentes de ${filtered.length} resultados. Use a busca para localizar outros cenários.`;
      target.appendChild(summary);
    }
  }

  async function refreshScenarios() {
    try {
      const items = await getAll(SCENARIOS);
      renderScenarioList(items);
    } catch (error) {
      setFeedback(error.message, "error");
    }
  }

  function renderRuns(items) {
    const target = byId("scenario-run-list");
    target.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "scenario-empty-state";
      empty.textContent = "Nenhum registro de execução neste navegador.";
      target.appendChild(empty);
      return;
    }
    items.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
    const visible = items.slice(0, 50);
    for (const run of visible) {
      const row = document.createElement("article");
      row.className = "scenario-run-card";
      const title = document.createElement("strong");
      title.textContent = run.scenario_title || run.scenario_id;
      const description = document.createElement("p");
      description.textContent = `${run.run_id} · ${run.status} · ${new Date(run.created_at).toLocaleString("pt-BR")}`;
      const note = document.createElement("small");
      note.textContent = "Nenhum algoritmo foi executado; rotas e indicadores permanecem vazios.";
      const exportButton = document.createElement("button");
      exportButton.type = "button";
      exportButton.className = "scenario-mini-button";
      exportButton.dataset.runExport = run.run_id;
      exportButton.textContent = "Exportar registro JSON";
      const deleteButton = document.createElement("button");
      deleteButton.type = "button";
      deleteButton.className = "scenario-mini-button";
      deleteButton.dataset.runDelete = run.run_id;
      deleteButton.textContent = "Excluir registro";
      row.append(title, description, note, exportButton, deleteButton);
      target.appendChild(row);
    }
    if (items.length > visible.length) {
      const summary = document.createElement("p");
      summary.className = "scenario-list-summary";
      summary.textContent = `Exibindo os ${visible.length} registros mais recentes de ${items.length}.`;
      target.appendChild(summary);
    }
  }

  async function refreshRuns() {
    try {
      const items = await getAll(RUNS);
      renderRuns(items);
    } catch (error) {
      setRunFeedback(error.message);
    }
  }

  const ignoreDirtySelectors = 'input[name="location_target"], #scenario-picker-epe-toggle';
  form.addEventListener("input", (event) => {
    if (event.target.matches(ignoreDirtySelectors)) return;
    markFormDirty();
  });
  form.addEventListener("change", (event) => {
    if (event.target.matches(ignoreDirtySelectors)) return;
    markFormDirty();
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const payload = buildPayload();
    if (payload.fluid.flow_rate.value !== null && (!Number.isFinite(payload.fluid.flow_rate.value) || payload.fluid.flow_rate.value <= 0)) {
      setFeedback("A vazão deve ser positiva ou permanecer em branco enquanto não for conhecida.", "error");
      return;
    }
    currentSaved = false;
    showPayload(payload);
    setFeedback("Rascunho gerado. Salve na biblioteca local para mantê-lo neste navegador; nenhuma rota ou indicador foi calculado.", "success");
  });

  saveButton.addEventListener("click", async () => {
    if (!currentPayload) return;
    try {
      const payload = clone(currentPayload);
      payload.metadata = { ...(payload.metadata || {}), updated_at: now(), storage: "browser-indexeddb-local" };
      await putRecord(SCENARIOS, payload);
      currentPayload = payload;
      currentSaved = true;
      showPayload(payload);
      runButton.disabled = false;
      setFeedback("Cenário salvo na biblioteca local deste navegador. Para compartilhar, exporte o JSON.", "success");
      await refreshScenarios();
    } catch (error) {
      setFeedback(`Não foi possível salvar o cenário: ${error.message}`, "error");
    }
  });

  downloadButton.addEventListener("click", () => {
    if (!currentPayload) return;
    downloadJSON(currentPayload, `${currentPayload.scenario_id}.json`);
  });

  form.addEventListener("reset", () => {
    window.setTimeout(() => {
      currentPayload = null;
      currentSaved = false;
      coordinates.origin = null;
      coordinates.destination = null;
      updateCoordinateDisplay("origin");
      updateCoordinateDisplay("destination");
      preview.textContent = "O rascunho será exibido aqui.";
      downloadButton.disabled = true;
      saveButton.disabled = true;
      runButton.disabled = true;
      setFeedback("Formulário limpo. Um novo cenário receberá um identificador próprio.");
    }, 0);
  });

  byId("scenario-refresh-library").addEventListener("click", refreshScenarios);
  byId("scenario-library-search").addEventListener("input", refreshScenarios);
  byId("scenario-import-trigger").addEventListener("click", () => byId("scenario-import-file").click());
  byId("scenario-import-file").addEventListener("change", async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const payload = JSON.parse(await file.text());
      if (!minimallyValidScenario(payload)) throw new Error("O arquivo não corresponde à estrutura mínima de um cenário GeoINFRA.");
      const existing = await getById(SCENARIOS, payload.scenario_id);
      if (existing && !window.confirm("Já existe um cenário com este identificador. Deseja importar como uma cópia com novo ID?")) return;
      if (existing) payload.scenario_id = makeId("scn");
      payload.status = payload.status === "archived" ? "archived" : "draft";
      payload.metadata = { ...(payload.metadata || {}), imported_at: now(), updated_at: now(), storage: "browser-indexeddb-local" };
      await putRecord(SCENARIOS, payload);
      setFeedback("Cenário importado para a biblioteca local. A importação não valida sua adequação técnica.", "success");
      await refreshScenarios();
      loadPayloadIntoForm(payload);
      currentSaved = true;
      runButton.disabled = false;
    } catch (error) {
      setFeedback(`Falha na importação: ${error.message}`, "error");
    } finally {
      event.target.value = "";
    }
  });

  byId("scenario-library-list").addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const { action, id } = button.dataset;
    try {
      const item = await getById(SCENARIOS, id);
      if (!item) throw new Error("Cenário não encontrado na biblioteca local.");
      if (action === "load") {
        loadPayloadIntoForm(item);
        currentSaved = true;
        runButton.disabled = false;
        setFeedback(`Cenário carregado: ${item.title}. Alterações só serão persistidas ao salvar novamente.`, "success");
      } else if (action === "export") {
        downloadJSON(item, `${item.scenario_id}.json`);
      } else if (action === "duplicate") {
        const copy = clone(item);
        copy.scenario_id = makeId("scn");
        copy.title = `${item.title} (cópia)`;
        copy.status = "draft";
        copy.metadata = { ...(copy.metadata || {}), created_at: now(), updated_at: now(), duplicated_from: item.scenario_id };
        await putRecord(SCENARIOS, copy);
        await refreshScenarios();
        setFeedback("Cópia criada na biblioteca local com identificador independente.", "success");
      } else if (action === "archive" || action === "restore") {
        item.status = action === "archive" ? "archived" : "draft";
        item.metadata = { ...(item.metadata || {}), updated_at: now() };
        await putRecord(SCENARIOS, item);
        await refreshScenarios();
        setFeedback(action === "archive" ? "Cenário arquivado. Seus registros de execução foram preservados." : "Cenário restaurado como rascunho.", "success");
      } else if (action === "delete") {
        if (!window.confirm(`Excluir “${item.title}” e todos os registros de execução locais associados? Esta ação não pode ser desfeita.`)) return;
        await deleteScenarioAndRuns(id);
        if (currentPayload?.scenario_id === id) {
          form.reset();
          currentPayload = null;
          currentSaved = false;
        }
        await refreshScenarios();
        await refreshRuns();
        setFeedback("Cenário e registros locais associados foram excluídos.", "success");
      }
    } catch (error) {
      setFeedback(error.message, "error");
    }
  });

  runButton.addEventListener("click", async () => {
    if (!currentPayload || !currentSaved) {
      setRunFeedback("Salve ou carregue um cenário antes de preparar o registro.");
      return;
    }
    const run = {
      run_schema_version: "1.0",
      run_id: makeId("run"),
      scenario_id: currentPayload.scenario_id,
      scenario_title: currentPayload.title,
      status: "not_executed",
      created_at: now(),
      inputs_snapshot: clone(currentPayload),
      execution: { engine_id: null, method_id: null, engine_version: null, started_at: null, finished_at: null },
      outputs: {
        routes: [],
        metrics: [],
        artifacts: [],
        warnings: ["Registro preparado. Nenhum algoritmo de roteamento, modelo físico ou cálculo econômico foi executado."]
      }
    };
    try {
      await putRecord(RUNS, run);
      setRunFeedback("Registro criado com status not_executed. Ele documenta a futura execução, mas ainda não contém resultados.");
      await refreshRuns();
    } catch (error) {
      setRunFeedback(`Não foi possível criar o registro: ${error.message}`);
    }
  });

  byId("scenario-run-list").addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-run-export]");
    if (!button) return;
    const run = await getById(RUNS, button.dataset.runExport);
    if (run) downloadJSON(run, `${run.run_id}.json`);
  });

  byId("scenario-run-list").addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-run-delete]");
    if (!button) return;
    await storeRequest(RUNS, "readwrite", (store) => store.delete(button.dataset.runDelete));
    await refreshRuns();
  });

  byId("scenario-location-map").addEventListener("click", () => {
    pickerMap?.invalidateSize();
  });
  document.querySelectorAll("[data-clear-coordinate]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = button.dataset.clearCoordinate;
      coordinates[target] = null;
      updateCoordinateDisplay(target);
      markFormDirty();
      setFeedback(`${target === "origin" ? "Origem" : "Destino"} removido do cenário.`);
    });
  });

  async function initialize() {
    initializePickerMap();
    await refreshScenarios();
    await refreshRuns();
  }
  initialize().catch((error) => setFeedback(error.message, "error"));
})();
