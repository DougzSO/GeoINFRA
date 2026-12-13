# Corredores HYPOTHETICAL — piloto Espírito Santo

**Nada aqui está construído, autorizado, em operação ou validado.** São
alternativas espaciais de triagem, sem custo, capacidade ou viabilidade, com
pesos que são hipóteses de cenário.

Gerado por `scripts/build_hypothetical_corridors.py`. Fontes: PUCRS. Instituto
do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto Alegre:
IPR, 2024; MMA/CNUC (CC-BY); IBGE; Terrain Tiles. Método:
[ADR-0006](../../../docs/decisions/ADR-0006-hypothetical-corridors.md).

| Arquivo | Conteúdo |
|---|---|
| `parameters.json` | Origens, destinos, exclusões, penalidades e cenários |
| `corridors.csv`, `corridors.geojson` | Resultados (`status=HYPOTHETICAL`) |
| `constraint_classes.csv` | Área terrestre por classe de restrição |
| `layers_inventory.csv` | Camadas, datas, licenças, limitações e hashes |
