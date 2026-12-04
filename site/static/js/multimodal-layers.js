(() => {
  "use strict";

  const escapeHtml = (value) => String(value ?? "—").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);

  const displaySettings = {
    roads: {
      toggleId: "layer-dnit-roads",
      geometryKind: "line",
      minZoomForWfs: 5,
      maxFeaturesPerRequest: 1200,
      style: { color: "#DC6B6B", weight: 2.2, opacity: 0.9 }
    },
    rail: {
      toggleId: "layer-dnit-rail",
      geometryKind: "line",
      minZoomForWfs: 5,
      maxFeaturesPerRequest: 800,
      style: { color: "#8B72D9", weight: 2.5, opacity: 0.92 }
    },
    waterways: {
      toggleId: "layer-dnit-waterways",
      geometryKind: "line",
      minZoomForWfs: 5,
      maxFeaturesPerRequest: 500,
      style: { color: "#3A86C8", weight: 2.8, opacity: 0.92 }
    },
    locks: {
      toggleId: "layer-dnit-locks",
      geometryKind: "point",
      minZoomForWfs: 4,
      maxFeaturesPerRequest: 100,
      style: { color: "#176FA6", fillColor: "#79C3ED", radius: 6 }
    },
    terminals: {
      toggleId: "layer-dnit-terminals",
      geometryKind: "point",
      minZoomForWfs: 4,
      maxFeaturesPerRequest: 500,
      style: { color: "#5D4A9A", fillColor: "#A78BEA", radius: 6 }
    },
    ports: {
      toggleId: "layer-dnit-ports",
      geometryKind: "point",
      minZoomForWfs: 4,
      maxFeaturesPerRequest: 600,
      style: { color: "#326B88", fillColor: "#66AFC7", radius: 6 }
    }
  };

  const catalogElement = document.getElementById("geoinfra-map-layer-catalog");
  if (!catalogElement) {
    throw new Error("GeoINFRA map layer catalog is missing from the page.");
  }
  const catalogLayers = JSON.parse(catalogElement.textContent || "[]");
  if (!Array.isArray(catalogLayers)) {
    throw new Error("GeoINFRA map layer catalog must be a JSON array.");
  }
  const registry = catalogLayers.map((record) => {
    const display = displaySettings[record.id];
    if (!display) {
      throw new Error(`No map display settings for catalog layer ${record.id}.`);
    }
    if (!record.endpoint || !record.layerName || !record.sourceId) {
      throw new Error(`Catalog layer ${record.id} is missing source metadata.`);
    }
    const provider = [record.producer, record.publisher]
      .filter((value, index, values) => value && values.indexOf(value) === index)
      .join(" → ");
    return {
      ...record,
      ...display,
      typeName: record.layerName,
      displayMode: record.serviceType,
      provider: provider || "Proveniência não informada",
      attribution: escapeHtml(record.publisher || record.producer || "GeoINFRA")
    };
  });

  const connect = (map) => {
    if (!map || !window.L) return;

    const layers = {};
    const controllers = {};
    const timers = {};
    const sequences = {};

    registry.forEach((item) => {
      const toggle = document.getElementById(item.toggleId);
      const status = document.getElementById(`dnit-${item.id}-status`);
      if (!toggle || !status) return;

      const setStatus = (message) => { status.textContent = message; };
      let wms = null;
      let wfs = L.geoJSON(null, {
        style: (feature) => item.geometryKind === "line"
          ? item.style
          : { color: item.style.color, weight: 1, fillOpacity: 0.9 },
        pointToLayer: (feature, latlng) => {
          if (item.geometryKind === "line") return null;
          return L.circleMarker(latlng, {
            radius: item.style.radius,
            color: item.style.color,
            weight: 1.5,
            fillColor: item.style.fillColor,
            fillOpacity: 0.95
          });
        },
        onEachFeature: (feature, leafLayer) => {
          leafLayer.bindPopup(popupFor(item, feature.properties || {}), { maxWidth: 360 });
        }
      });

      if (item.displayMode.includes("WMS")) {
        wms = L.tileLayer.wms(item.endpoint, {
          layers: item.typeName,
          styles: "",
          format: "image/png",
          transparent: true,
          version: "1.3.0",
          opacity: 0.92,
          attribution: item.attribution
        });
        wms.on("tileerror", () => setStatus("WMS indisponível no momento. Tente novamente ou aproxime o mapa."));
        wms.on("load", () => {
          if (toggle.checked) setStatus("WMS ativo. Detalhes vetoriais carregados somente na área visível.");
        });
      }

      const clearWfs = () => {
        if (map.hasLayer(wfs)) map.removeLayer(wfs);
        wfs.clearLayers();
      };

      const scheduleWfs = () => {
        if (!toggle.checked) return;
        window.clearTimeout(timers[item.id]);
        timers[item.id] = window.setTimeout(loadWfs, 400);
      };

      const loadWfs = async () => {
        if (!toggle.checked) return;
        if (map.getZoom() < item.minZoomForWfs) {
          clearWfs();
          setStatus("Aproximar o mapa para consultar detalhes por área (WFS).");
          return;
        }

        const bounds = map.getBounds();
        const bbox = [
          bounds.getWest(), bounds.getSouth(),
          bounds.getEast(), bounds.getNorth(), "EPSG:4326"
        ].join(",");
        const params = new URLSearchParams({
          service: "WFS",
          version: "1.1.0",
          request: "GetFeature",
          typeName: item.typeName,
          maxFeatures: String(item.maxFeaturesPerRequest),
          outputFormat: "application/json",
          srsName: "EPSG:4326",
          bbox
        });

        if (controllers[item.id]) controllers[item.id].abort();
        controllers[item.id] = new AbortController();
        const sequence = (sequences[item.id] || 0) + 1;
        sequences[item.id] = sequence;
        setStatus("Consultando feições na área visível...");

        try {
          const response = await fetch(`${item.endpoint}?${params.toString()}`, {
            mode: "cors",
            credentials: "omit",
            headers: { Accept: "application/json" },
            signal: controllers[item.id].signal
          });
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const payload = await response.json();
          if (sequence !== sequences[item.id]) return;
          if (payload.ExceptionReport || payload.exceptions || !Array.isArray(payload.features)) {
            throw new Error("Resposta WFS sem coleção GeoJSON válida.");
          }

          clearWfs();
          wfs.addData({ type: "FeatureCollection", features: payload.features });
          if (toggle.checked && payload.features.length) wfs.addTo(map);

          const matched = Number(payload.numberMatched);
          const capped = Number.isFinite(matched)
            ? matched > payload.features.length
            : payload.features.length >= item.maxFeaturesPerRequest;
          if (!payload.features.length) {
            setStatus("Nenhuma feição encontrada nesta área.");
          } else if (capped) {
            setStatus(`${payload.features.length} feições carregadas; limite da consulta atingido. Aproximar ou ampliar a área.`);
          } else {
            setStatus(`${payload.features.length} feições carregadas na área visível.`);
          }
        } catch (error) {
          if (error.name === "AbortError") return;
          clearWfs();
          setStatus(`Falha desta fonte: ${error.message}`);
          console.warn(`GeoINFRA · ${item.title}:`, error);
        }
      };

      toggle.addEventListener("change", () => {
        if (toggle.checked) {
          if (wms) wms.addTo(map);
          scheduleWfs();
          setStatus(wms ? "WMS ativo; preparando detalhes por área." : "Preparando consulta por área.");
        } else {
          if (wms && map.hasLayer(wms)) map.removeLayer(wms);
          clearWfs();
          if (controllers[item.id]) controllers[item.id].abort();
          sequences[item.id] = (sequences[item.id] || 0) + 1;
          window.clearTimeout(timers[item.id]);
          setStatus("Camada desativada.");
        }
      });

      map.on("moveend", scheduleWfs);
      map.on("zoomend", scheduleWfs);
      layers[item.id] = { wms, wfs };
    });

    window.GeoInfraMultimodalLayers = { registry, layers };
  };

  const popupFor = (item, properties) => {
    let fields;
    if (item.id === "roads") {
      fields = [
        ["BR", properties.Codigo_BR],
        ["UF", properties.Unidade_Federacao],
        ["Código SNV", properties.Codigo_SNV],
        ["Tipo", properties.Nome_Tipo_Trecho],
        ["Início", properties.Local_Inicio],
        ["Fim", properties.Local_Fim],
        ["Extensão (km)", properties.Extensao],
        ["Superfície", properties.Superficie_Federal],
        ["Versão SNV", properties.Versao_SNV]
      ];
    } else if (item.id === "rail") {
      fields = [
        ["UF", properties.Unidade_Federacao],
        ["Concessionária", properties.Concessionaria],
        ["Linha", properties.Linha],
        ["Sentido", properties.Sentido],
        ["Bitola", properties.Bitola],
        ["Fonte", properties.Fonte]
      ];
    } else if (item.id === "waterways") {
      fields = [
        ["Nome", properties.Nome],
        ["Código", properties.Codigo],
        ["Trecho", properties.Trecho],
        ["Extensão (km)", properties.Extensao_km],
        ["Administração", properties.Administracao],
        ["Região hidrográfica", properties.Regiao_Hidrografica]
      ];
    } else if (item.id === "locks") {
      fields = [
        ["Eclusa", properties.eclusa],
        ["Rio", properties.rio],
        ["UF", properties.uf],
        ["Tipo", properties.tipo],
        ["Supervisor", properties.supervisor]
      ];
    } else if (item.id === "terminals") {
      fields = [
        ["UF", properties.Unidade_Federacao],
        ["Concessionária", properties.Concessionaria],
        ["Pátio", properties.Patio],
        ["Terminal", properties.Terminal],
        ["Tipo", properties.Tipo]
      ];
    } else {
      fields = [
        ["Código IP", properties.Codigo_IP],
        ["Nome", properties.Nome],
        ["Tipo", properties.Tipo],
        ["Situação", properties.Situacao],
        ["Gestão", properties.Gestao],
        ["Companhia", properties.Companhia],
        ["Profundidade", properties.Profundidade],
        ["Município", properties["Município"]]
      ];
    }

    const rows = fields.map(([label, value]) =>
      `<div class="pipeline-popup-row"><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`
    ).join("");
    return `<div class="pipeline-popup"><strong>${escapeHtml(item.title)}</strong><dl>${rows}</dl><small>Fonte: ${escapeHtml(item.provider)} · referência: ${escapeHtml(item.referenceDate)}.<br>${escapeHtml(item.limitations)}</small></div>`;
  };

  if (window.GeoInfraMap) connect(window.GeoInfraMap);
  else window.addEventListener("geoinfra:map-ready", (event) => connect(event.detail.map), { once: true });
})();
