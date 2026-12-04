(() => {
  "use strict";

  const sections = {
    dutoviario: ["layer-epe-pipelines", "layer-anp-wells"],
    terrestre: ["layer-dnit-roads", "layer-dnit-rail", "layer-dnit-terminals"],
    aquaviario: ["layer-dnit-waterways", "layer-dnit-locks", "layer-dnit-ports"],
    cenarios: ["layer-local-scenarios"]
  };

  const legendForToggle = {
    "layer-epe-pipelines": ["epe"],
    "layer-anp-wells": ["anp"],
    "layer-dnit-roads": ["networks"],
    "layer-dnit-rail": ["networks"],
    "layer-dnit-waterways": ["networks"],
    "layer-dnit-locks": ["nodes"],
    "layer-dnit-terminals": ["nodes"],
    "layer-dnit-ports": ["nodes"]
  };

  const networkLegends = {
    "layer-dnit-roads": "roads",
    "layer-dnit-rail": "rail",
    "layer-dnit-waterways": "waterways"
  };
  const nodeLegends = {
    "layer-dnit-locks": "locks",
    "layer-dnit-terminals": "terminals",
    "layer-dnit-ports": "ports"
  };

  const setLegendVisibility = (legendId, visible) => {
    const group = document.querySelector(`[data-legend-id="${legendId}"]`);
    if (group) group.hidden = !visible;
  };

  const refresh = () => {
    for (const [sectionId, toggleIds] of Object.entries(sections)) {
      const count = toggleIds.reduce((total, id) => {
        const toggle = document.getElementById(id);
        return total + (toggle?.checked ? 1 : 0);
      }, 0);
      const badge = document.querySelector(`[data-count-for="${sectionId}"]`);
      if (badge) badge.textContent = `${count} ${count === 1 ? "ativada" : "ativadas"}`;
    }

    setLegendVisibility(
      "epe",
      document.getElementById("layer-epe-pipelines")?.checked
    );
    setLegendVisibility(
      "anp",
      document.getElementById("layer-anp-wells")?.checked
    );

    for (const [toggleId, itemId] of Object.entries(networkLegends)) {
      const item = document.querySelector(`[data-network-legend="${itemId}"]`);
      if (item) item.hidden = !document.getElementById(toggleId)?.checked;
    }
    for (const [toggleId, itemId] of Object.entries(nodeLegends)) {
      const item = document.querySelector(`[data-node-legend="${itemId}"]`);
      if (item) item.hidden = !document.getElementById(toggleId)?.checked;
    }

    const networkActive = ["layer-dnit-roads", "layer-dnit-rail", "layer-dnit-waterways"]
      .some((id) => document.getElementById(id)?.checked);
    setLegendVisibility("networks", networkActive);

    const nodesActive = ["layer-dnit-locks", "layer-dnit-terminals", "layer-dnit-ports"]
      .some((id) => document.getElementById(id)?.checked);
    setLegendVisibility("nodes", nodesActive);
    setLegendVisibility(
      "scenarios",
      document.getElementById("layer-local-scenarios")?.checked
    );
  };

  document.querySelectorAll(".map-sidebar input[type='checkbox']").forEach((toggle) => {
    toggle.addEventListener("change", refresh);
  });
  refresh();
})();
