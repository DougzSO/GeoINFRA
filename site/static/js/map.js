(() => {
  const mapElement = document.getElementById("geoinfra-map");
  if (!mapElement || !window.L) return;

  const map = L.map(mapElement, {
    scrollWheelZoom: false,
    minZoom: 3,
    maxZoom: 18
  }).setView([-14.2, -51.9], 4);

  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    minZoom: 3,
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);

  L.control.scale({ imperial: false }).addTo(map);

  const status = document.getElementById("map-status");
  if (status) {
    status.textContent = "Base cartográfica ativa. Camadas de infraestrutura ainda não foram conectadas ou validadas.";
  }

  window.setTimeout(() => map.invalidateSize(), 150);
})();