(() => {
  const form = document.getElementById("scenario-form");
  if (!form || form.dataset.initialized === "true") return;
  form.dataset.initialized = "true";
  const preview = document.getElementById("scenario-json-preview");
  const feedback = document.getElementById("scenario-feedback");
  const download = document.getElementById("scenario-download");
  let currentPayload = null;

  const slugify = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "scenario-draft";

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    const flowText = String(data.get("flow_rate") || "").trim();
    const yearText = String(data.get("reference_year") || "").trim();
    const payload = {
      schema_version: "1.0",
      scenario_id: slugify(String(data.get("title"))),
      title: String(data.get("title")).trim(),
      status: "draft",
      description: "Rascunho criado no portal GeoINFRA. Não representa cenário validado.",
      study_area: String(data.get("study_area") || "").trim() || null,
      reference_year: yearText ? Number(yearText) : null,
      fluid: {
        name: "Corrente de CO2 a caracterizar",
        phase: String(data.get("phase")),
        composition_basis: "unspecified",
        composition_note: String(data.get("composition_note") || "").trim(),
        components: [],
        flow_rate: { value: flowText ? Number(flowText) : null, unit: String(data.get("flow_unit")) }
      },
      origin: { label: String(data.get("origin")).trim(), node_id: null },
      destination: { label: String(data.get("destination")).trim(), node_id: null },
      candidate_modes: data.getAll("mode"),
      constraints: String(data.get("constraints") || "").split(/\r?\n/).map((item) => item.trim()).filter(Boolean),
      assumptions: [],
      evidence: [],
      metadata: { created_at: new Date().toISOString(), created_with: "GeoINFRA static scenario builder" }
    };
    if (payload.fluid.flow_rate.value !== null && payload.fluid.flow_rate.value <= 0) {
      feedback.textContent = "A vazão deve ser positiva ou ficar em branco enquanto não for conhecida.";
      return;
    }
    currentPayload = payload;
    preview.textContent = JSON.stringify(payload, null, 2);
    download.disabled = false;
    feedback.textContent = "Rascunho estruturado. Ainda não há validação técnica, roteamento ou cálculo econômico.";
  });

  download.addEventListener("click", () => {
    if (!currentPayload) return;
    const blob = new Blob([JSON.stringify(currentPayload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${currentPayload.scenario_id}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  });

  form.addEventListener("reset", () => {
    currentPayload = null;
    preview.textContent = "O rascunho será exibido aqui.";
    download.disabled = true;
    feedback.textContent = "Preencha os campos conhecidos. Campos ainda não pesquisados podem permanecer vazios.";
  });
})();
