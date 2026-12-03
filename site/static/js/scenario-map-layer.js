(() => {
  "use strict";
  const mapToggle = document.getElementById("layer-local-scenarios");
  const scenarioSelect = document.getElementById("local-scenario-select");
  if (!mapToggle || !scenarioSelect) return;
  const status = document.getElementById("map-scenario-status");
  const setStatus = (message) => { if (status) status.textContent = message; };
  const map = window.GeoInfraMap;
  if (!map || !window.L || !window.indexedDB) {
    setStatus("Biblioteca local indisponível nesta sessão. Salve cenários na página Construtor para visualizá-los aqui.");
    mapToggle.disabled = true;
    scenarioSelect.disabled = true;
    return;
  }
  const layer = L.featureGroup();
  const request = indexedDB.open("geoinfra-workspace", 1);
  request.onupgradeneeded = () => {
    const database = request.result;
    if (!database.objectStoreNames.contains("scenarios")) database.createObjectStore("scenarios", { keyPath: "scenario_id" });
    if (!database.objectStoreNames.contains("runs")) {
      const store = database.createObjectStore("runs", { keyPath: "run_id" });
      store.createIndex("scenario_id", "scenario_id", { unique: false });
    }
  };
  request.onerror = () => setStatus("Não foi possível consultar a biblioteca local de cenários.");
  request.onsuccess = () => {
    const database = request.result;
    const readScenarios = () => new Promise((resolve, reject) => {
      const transaction = database.transaction("scenarios", "readonly");
      const getAll = transaction.objectStore("scenarios").getAll();
      getAll.onsuccess = () => resolve(getAll.result || []);
      getAll.onerror = () => reject(getAll.error);
    });
    let available = [];
    const populate = (scenarios) => {
      const previous = scenarioSelect.value;
      scenarioSelect.replaceChildren();
      const prompt = document.createElement("option");
      prompt.value = "";
      prompt.textContent = "Selecione um cenário local";
      scenarioSelect.appendChild(prompt);
      available = scenarios.filter((item) => item.status !== "archived");
      available.sort((a, b) => String(b.metadata?.updated_at || "").localeCompare(String(a.metadata?.updated_at || "")));
      for (const item of available) {
        const option = document.createElement("option");
        option.value = item.scenario_id;
        option.textContent = item.title || item.scenario_id;
        scenarioSelect.appendChild(option);
      }
      if (available.some((item) => item.scenario_id === previous)) scenarioSelect.value = previous;
      else scenarioSelect.value = "";
    };
    const render = async () => {
      layer.clearLayers();
      try {
        const scenarios = await readScenarios();
        populate(scenarios);
        const selected = available.find((item) => item.scenario_id === scenarioSelect.value);
        if (!selected) {
          setStatus(`${available.length} cenários ativos na biblioteca local. Selecione um para mostrar apenas seus pontos de origem e destino.`);
          return;
        }
        let pointCount = 0;
        for (const endpointName of ["origin", "destination"]) {
          const endpoint = selected[endpointName];
          const coordinate = endpoint?.coordinates;
          if (!coordinate || !Number.isFinite(Number(coordinate.latitude)) || !Number.isFinite(Number(coordinate.longitude))) continue;
          const isOrigin = endpointName === "origin";
          const marker = L.circleMarker([Number(coordinate.latitude), Number(coordinate.longitude)], {
            radius: 9, color: "#ffffff", weight: 2,
            fillColor: isOrigin ? "#159b91" : "#4778c7", fillOpacity: 1
          });
          const popup = document.createElement("div");
          const heading = document.createElement("strong");
          heading.textContent = selected.title || selected.scenario_id;
          const detail = document.createElement("div");
          detail.textContent = `${isOrigin ? "Origem" : "Destino"}: ${endpoint.label || "não informado"}`;
          const coords = document.createElement("small");
          coords.textContent = `${Number(coordinate.latitude).toFixed(6)}, ${Number(coordinate.longitude).toFixed(6)} · EPSG:4326`;
          popup.append(heading, detail, coords);
          marker.bindPopup(popup).addTo(layer);
          pointCount += 1;
        }
        if (mapToggle.checked) layer.addTo(map);
        if (pointCount && mapToggle.checked) map.fitBounds(layer.getBounds(), { padding: [40, 40], maxZoom: 8 });
        setStatus(`${selected.title}: ${pointCount} ponto(s) com coordenadas. Nenhuma rota foi calculada.`);
      } catch (error) {
        setStatus(`Falha ao ler cenários locais: ${error.message}`);
      }
    };
    mapToggle.addEventListener("change", () => {
      if (mapToggle.checked) layer.addTo(map);
      else map.removeLayer(layer);
      render();
    });
    scenarioSelect.addEventListener("change", render);
    window.addEventListener("focus", render);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) render(); });
    render();
  };
})();
