# Corredores HYPOTHETICAL — piloto Espírito Santo

**Nada aqui está construído, autorizado, em operação ou validado.** São
alternativas espaciais de triagem, sem custo, capacidade ou viabilidade, com
pesos que são hipóteses de cenário.

Gerado por `scripts/build_hypothetical_corridors.py`,
`scripts/fetch_app_along_corridors.py` e `scripts/export_modelar_data.py`
(derivados do portal em `site/static/data/modelar/pilot-es/`). Fontes: PUCRS.
Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto
Alegre: IPR, 2024; MMA/CNUC; IBGE; camadas do GeoBases-ES; CAR; Terrain Tiles.
Método: [ADR-0007](../../../docs/decisions/ADR-0007-restriction-groups-and-modelar.md).

| Arquivo | Conteúdo |
|---|---|
| `parameters.json` | Origens, destinos, grupos A–D, penalidades e cenários |
| `corridors.csv`, `corridors.geojson` | Resultados e classificação de triagem |
| `original_evaluation.csv` | Traçados do Lote 8B avaliados pelos critérios atuais |
| `app_intersections.csv` | APP do CAR ao longo de cada traçado |
| `constraint_classes.csv` | Área terrestre por classe |
| `layers_inventory.csv` | Camadas, datas, licenças, limitações, lacunas e hashes |
| `documents_manifest.csv` | Documentos legais consultados |
| `baseline_8B/` | Resultados do Lote 8B, congelados para comparação |
