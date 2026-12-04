(() => {
  const input = document.querySelector("#source-search");
  const modalityFilter = document.querySelector("#source-modality");
  const agencyFilter = document.querySelector("#source-agency");
  const typeFilter = document.querySelector("#source-type");
  const cards = Array.from(document.querySelectorAll("[data-source-card]"));
  const emptyMessage = document.querySelector("#no-results");
  const count = document.querySelector("#catalog-count");
  if (cards.length === 0) return;

  const applyFilters = () => {
    const query = input?.value.trim().toLocaleLowerCase("pt-BR") || "";
    const modality = modalityFilter?.value || "";
    const agency = agencyFilter?.value || "";
    const type = typeFilter?.value || "";
    let visible = 0;
    for (const card of cards) {
      const text = (card.dataset.search || "").toLocaleLowerCase("pt-BR");
      const matches = text.includes(query)
        && (!modality || card.dataset.modality === modality)
        && (!agency || card.dataset.agency === agency)
        && (!type || card.dataset.type === type);
      card.hidden = !matches;
      if (matches) visible += 1;
    }
    if (emptyMessage) emptyMessage.hidden = visible !== 0;
    if (count) {
      count.textContent = visible === 1 ? "1 registro encontrado" : `${visible} registros encontrados`;
    }
  };

  input?.addEventListener("input", applyFilters);
  modalityFilter?.addEventListener("change", applyFilters);
  agencyFilter?.addEventListener("change", applyFilters);
  typeFilter?.addEventListener("change", applyFilters);
})();