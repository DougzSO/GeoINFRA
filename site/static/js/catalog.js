(() => {
  const input = document.querySelector("#source-search");
  const cards = Array.from(document.querySelectorAll("[data-source-card]"));
  const emptyMessage = document.querySelector("#no-results");
  if (!input || cards.length === 0) return;

  input.addEventListener("input", () => {
    const query = input.value.trim().toLocaleLowerCase("pt-BR");
    let visible = 0;
    for (const card of cards) {
      const text = (card.dataset.search || "").toLocaleLowerCase("pt-BR");
      const matches = text.includes(query);
      card.hidden = !matches;
      if (matches) visible += 1;
    }
    if (emptyMessage) emptyMessage.hidden = visible !== 0;
  });
})();