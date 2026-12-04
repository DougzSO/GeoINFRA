(() => {
  "use strict";

  const mapElement = document.getElementById("geoinfra-map");
  if (!mapElement || mapElement.dataset.initialized === "true") return;

  const statusElement = document.getElementById("map-status");
  const layerToggle = document.getElementById("layer-epe-pipelines");
  const categoryFilter = document.getElementById("pipeline-category");
  const fitBrazilButton = document.getElementById("map-fit-brazil");
  const fitPipelinesButton = document.getElementById("map-fit-pipelines");
  const fullscreenButton = document.getElementById("map-fullscreen");
  const anpWellsToggle = document.getElementById("layer-anp-wells");
  const anpWellsStatus = document.getElementById("anp-wells-status");

  const setStatus = (message) => {
    if (statusElement) statusElement.textContent = message;
  };

  if (!window.L || typeof window.L.map !== "function") {
    setStatus("A biblioteca Leaflet não foi carregada. Verifique a conexão com o CDN e recarregue a página.");
    mapElement.innerHTML = '<div class="map-load-error">Não foi possível carregar a biblioteca cartográfica. Atualize a página ou verifique a conexão.</div>';
    return;
  }

  mapElement.dataset.initialized = "true";

  const MAPSERVER_URL = "https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer";
  const EPE_LAYER_URL = `${MAPSERVER_URL}/55`;
  const EPE_QUERY_URL = `${EPE_LAYER_URL}/query`;
  const BRAZIL_BOUNDS = L.latLngBounds([[-33.9, -74.2], [5.4, -34.6]]);
  const EPE_BOUNDS = L.latLngBounds([[-30.03, -65.31], [-1.33, -34.93]]);
  const OUT_FIELDS = [
    "OBJECTID", "Nome_Dut_1", "Categoria", "Diam_Pol_x", "COMPRIM_KM",
    "MUNIC_ORIG", "MUNIC_DEST", "Fontes", "P_Max_Op", "Transporta"
  ];

  const escapeHTML = (value) => String(value ?? "—").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);

  const categoryStyle = (category) => {
    const styles = {
      "Existente": { color: "#159b91", weight: 4, opacity: 0.98 },
      "Previsto": { color: "#e3a33f", weight: 3.5, opacity: 0.98, dashArray: "8 6" },
      "Indicativo": { color: "#8297a7", weight: 3, opacity: 0.96, dashArray: "3 7" },
      "Autorizado": { color: "#9274d6", weight: 3.5, opacity: 0.98 }
    };
    return styles[category] || { color: "#159b91", weight: 3.5, opacity: 0.95 };
  };

  const popupContent = (properties = {}) => {
    const rows = [
      ["Categoria", properties.Categoria],
      ["Diâmetro (pol.)", properties.Diam_Pol_x],
      ["Extensão (km)", properties.COMPRIM_KM],
      ["Município de origem", properties.MUNIC_ORIG],
      ["Município de destino", properties.MUNIC_DEST],
      ["Pressão máxima (kgf/cm²)", properties.P_Max_Op],
      ["Transportadora", properties.Transporta],
      ["Fonte declarada", properties.Fontes]
    ];
    const tableRows = rows.map(([label, value]) =>
      `<div class="pipeline-popup-row"><dt>${escapeHTML(label)}</dt><dd>${escapeHTML(value)}</dd></div>`
    ).join("");
    const title = properties.Nome_Dut_1 || `Gasoduto · registro ${properties.OBJECTID ?? "sem ID"}`;
    return `<div class="pipeline-popup"><strong>${escapeHTML(title)}</strong><dl>${tableRows}</dl><small>Fonte: EPE · WEBMAP · camada 55. Esta camada representa gasodutos de transporte de gás natural; seus atributos não comprovam aptidão para transporte de CO₂.</small></div>`;
  };

  const map = L.map(mapElement, {
    center: [-14.2, -51.9],
    zoom: 4,
    minZoom: 3,
    maxZoom: 18,
    scrollWheelZoom: true,
    dragging: true,
    doubleClickZoom: true,
    touchZoom: true,
    zoomControl: true,
    preferCanvas: true,
    wheelDebounceTime: 40,
    wheelPxPerZoomLevel: 80
  });

  // Explicitly enable wheel zoom; the mouse wheel must work over the map.
  map.scrollWheelZoom.enable();
  map.dragging.enable();
  map.getContainer().addEventListener("mouseenter", () => map.scrollWheelZoom.enable());

  // Expose the existing Leaflet map to the local-scenario overlay.
  window.GeoInfraMap = map;
  window.dispatchEvent(new CustomEvent("geoinfra:map-ready", { detail: { map } }));
  const baseTiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    minZoom: 3,
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  baseTiles.on("tileerror", () => {
    setStatus("O mapa foi iniciado, mas algumas imagens da base cartográfica não carregaram. Verifique a conexão.");
  });
  L.control.scale({ imperial: false, metric: true }).addTo(map);

  // Image-based ArcGIS export is a no-CORS visual fallback. It keeps the EPE
  // lines visible even if the browser blocks cross-origin GeoJSON queries.
  const EpeExportLayer = L.GridLayer.extend({
    createTile(coords, done) {
      const tile = document.createElement("img");
      const tileSize = this.getTileSize();
      const nwLatLng = map.unproject(L.point(coords.x * tileSize.x, coords.y * tileSize.y), coords.z);
      const seLatLng = map.unproject(L.point((coords.x + 1) * tileSize.x, (coords.y + 1) * tileSize.y), coords.z);
      const nw = L.CRS.EPSG3857.project(nwLatLng);
      const se = L.CRS.EPSG3857.project(seLatLng);
      const params = new URLSearchParams({
        bbox: [nw.x, se.y, se.x, nw.y].join(","),
        bboxSR: "3857",
        imageSR: "3857",
        size: `${tileSize.x},${tileSize.y}`,
        format: "png32",
        transparent: "true",
        layers: "show:55",
        f: "image"
      });
      tile.alt = "";
      tile.setAttribute("role", "presentation");
      tile.onload = () => done(null, tile);
      tile.onerror = (event) => done(event, tile);
      tile.src = `${MAPSERVER_URL}/export?${params.toString()}`;
      return tile;
    }
  });

  const epeExportLayer = new EpeExportLayer({
    tileSize: 256,
    opacity: 0.92,
    minZoom: 3,
    maxZoom: 18,
    updateWhenIdle: true,
    keepBuffer: 2
  });
  let exportTileErrors = 0;
  epeExportLayer.on("tileerror", () => {
    exportTileErrors += 1;
    if (exportTileErrors >= 2 && !allFeatures.length) {
      setStatus("A base cartográfica está ativa, mas o serviço de mapas da EPE não respondeu. Verifique a conexão e a disponibilidade do serviço.");
    }
  });

  let allFeatures = [];
  let geojsonLayer = L.geoJSON(null, {
    style: (feature) => categoryStyle(feature?.properties?.Categoria),
    onEachFeature: (feature, layer) => layer.bindPopup(popupContent(feature.properties), { maxWidth: 360 })
  });

  const renderFeatures = () => {
    const selectedCategory = categoryFilter?.value || "";
    const features = selectedCategory
      ? allFeatures.filter((feature) => feature.properties?.Categoria === selectedCategory)
      : allFeatures;
    geojsonLayer.clearLayers();
    geojsonLayer.addData({ type: "FeatureCollection", features });
    setStatus(`${features.length} de ${allFeatures.length} feições da EPE exibidas. Use o scroll para aproximar, arraste para mover e selecione uma linha para consultar os atributos.`);
  };

  const loadEpeFeatures = async () => {
    setStatus("Carregando a representação cartográfica da EPE e consultando os atributos dos gasodutos...");
    const params = new URLSearchParams({
      where: "1=1",
      outFields: OUT_FIELDS.join(","),
      returnGeometry: "true",
      outSR: "4326",
      resultRecordCount: "2000",
      f: "geojson"
    });
    const url = `${EPE_QUERY_URL}?${params.toString()}`;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45000);

    try {
      const response = await fetch(url, {
        method: "GET",
        mode: "cors",
        credentials: "omit",
        headers: { Accept: "application/geo+json, application/json" },
        signal: controller.signal
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const payload = await response.json();
      if (payload.error) throw new Error(payload.error.message || "Erro informado pelo serviço ArcGIS");
      if (!Array.isArray(payload.features)) throw new Error("A resposta não contém uma coleção GeoJSON de feições.");
      allFeatures = payload.features.filter((feature) => feature && feature.geometry && feature.properties);
      if (!allFeatures.length) throw new Error("O serviço respondeu, mas não retornou geometrias válidas.");

      geojsonLayer.addData({ type: "FeatureCollection", features: allFeatures });
      geojsonLayer.addTo(map);
      if (map.hasLayer(epeExportLayer)) map.removeLayer(epeExportLayer);
      renderFeatures();
      const bounds = geojsonLayer.getBounds();
      if (bounds.isValid()) map.fitBounds(bounds, { padding: [28, 28], maxZoom: 7 });
    } catch (error) {
      const detail = error.name === "AbortError" ? "tempo limite excedido" : error.message;
      if (!map.hasLayer(epeExportLayer)) epeExportLayer.addTo(map);
      setStatus(`Camada EPE em modo cartográfico. A consulta de atributos falhou (${detail}); as linhas são solicitadas como imagens ao serviço ArcGIS. Pop-ups e filtros detalhados dependem da consulta GeoJSON.`);
      console.warn("GeoINFRA · consulta GeoJSON EPE indisponível:", error);
    } finally {
      window.clearTimeout(timeout);
    }
  };

  // Display the EPE map-service rendering immediately; upgrade to styled,
  // queryable GeoJSON if the browser is allowed to read the REST response.
  if (!layerToggle || layerToggle.checked) epeExportLayer.addTo(map);
  map.fitBounds(EPE_BOUNDS, { padding: [20, 20], maxZoom: 5 });

  if (layerToggle) {
    layerToggle.addEventListener("change", () => {
      if (layerToggle.checked) {
        if (allFeatures.length) {
          if (!map.hasLayer(geojsonLayer)) geojsonLayer.addTo(map);
          renderFeatures();
        } else {
          if (!map.hasLayer(epeExportLayer)) epeExportLayer.addTo(map);
          loadEpeFeatures();
        }
      } else {
        if (map.hasLayer(geojsonLayer)) map.removeLayer(geojsonLayer);
        if (map.hasLayer(epeExportLayer)) map.removeLayer(epeExportLayer);
        setStatus("Camada de gasodutos desativada. A base cartográfica permanece ativa.");
      }
    });
  }

  if (categoryFilter) categoryFilter.addEventListener("change", () => {
    if (!allFeatures.length) {
      setStatus("O filtro por categoria ficará disponível quando a consulta GeoJSON da EPE estiver acessível no navegador.");
      return;
    }
    renderFeatures();
  });

  if (fitBrazilButton) fitBrazilButton.addEventListener("click", () => map.fitBounds(BRAZIL_BOUNDS, { padding: [20, 20] }));
  if (fitPipelinesButton) fitPipelinesButton.addEventListener("click", () => {
    const bounds = geojsonLayer.getBounds();
    map.fitBounds(bounds.isValid() ? bounds : EPE_BOUNDS, { padding: [28, 28] });
  });

  if (fullscreenButton) {
    fullscreenButton.addEventListener("click", async () => {
      const stage = document.querySelector(".map-stage");
      if (!stage) return;
      try {
        if (!document.fullscreenElement) await stage.requestFullscreen();
        else await document.exitFullscreen();
      } catch (error) {
        setStatus("O modo de tela cheia não foi permitido pelo navegador.");
      }
      window.setTimeout(() => map.invalidateSize(true), 250);
    });
  }

  document.addEventListener("fullscreenchange", () => window.setTimeout(() => map.invalidateSize(true), 250));
  window.addEventListener("resize", () => map.invalidateSize(true));
  if (window.ResizeObserver) {
    const observer = new ResizeObserver(() => map.invalidateSize(false));
    observer.observe(mapElement);
  }
  window.setTimeout(() => map.invalidateSize(true), 300);
  // Use only ANP's public WMS layer; the generic WFS returned HTTP 403 and is not queried.
  const initializeAnpWells = () => {
    if (!anpWellsToggle) return;

    const WMS_ENDPOINT = "https://gishub.anp.gov.br/geoserver/ows";
    const statusSelect = document.getElementById("anp-status-select");
    const quoteCql = (value) => `'${String(value).replace(/'/g, "''")}'`;
    const statusCql = () => {
      const value = statusSelect?.value || "";
      return value ? `SITUACAO = ${quoteCql(value)}` : "";
    };

    // The dedicated public layer is visual-only; no generic WFS features enter the browser.
    const wmsOptions = {
      layers: "BD_ANP:Pocos_Publicos",
      styles: "",
      format: "image/png",
      transparent: true,
      version: "1.1.1",
      opacity: 0.86,
      attribution: 'Poços de E&amp;P: <a href="https://geomaps.anp.gov.br/" target="_blank" rel="noopener">ANP</a>'
    };
    if (statusCql()) wmsOptions.CQL_FILTER = statusCql();
    const wellWms = L.tileLayer.wms(WMS_ENDPOINT, wmsOptions);
    const refreshWms = () => {
      const filter = statusCql();
      if (filter) {
        wellWms.setParams({ CQL_FILTER: filter });
      } else if (wellWms.wmsParams.CQL_FILTER) {
        delete wellWms.wmsParams.CQL_FILTER;
        wellWms.redraw();
      }
    };

    statusSelect?.addEventListener("change", () => {
      refreshWms();
      if (anpWellsStatus) {
        anpWellsStatus.textContent = "WMS público filtrado no serviço; feições vetoriais WFS não são consultadas.";
      }
    });

    anpWellsToggle.addEventListener("change", () => {
      if (anpWellsToggle.checked) {
        wellWms.addTo(map);
        if (anpWellsStatus) {
          anpWellsStatus.textContent = "WMS público ativo; feições vetoriais WFS não são consultadas.";
        }
      } else {
        if (map.hasLayer(wellWms)) map.removeLayer(wellWms);
        if (anpWellsStatus) anpWellsStatus.textContent = "Camada WMS pública desativada.";
      }
    });

    if (anpWellsToggle.checked) wellWms.addTo(map);
    if (anpWellsStatus) {
      anpWellsStatus.textContent = "WMS público; consulta vetorial WFS desativada após HTTP 403.";
    }
    wellWms.on("tileerror", () => {
      if (anpWellsStatus) {
        anpWellsStatus.textContent = "Falha ao carregar o WMS público da ANP nesta área.";
      }
      console.warn("GeoINFRA · erro ao carregar tiles WMS ANP.");
    });
  };

  loadEpeFeatures();
  initializeAnpWells();
})();

