# Registro de fontes geoespaciais

**Consulta consolidada:** 2026-12-04. Este registro resume os candidatos de
infraestrutura; a evidência reproduzível, as URLs de camada, as limitações e
as aquisições controladas estão em
[Auditoria multimodal do Lote 4](./multimodal-source-audit.md).
As questões ainda abertas e os respectivos critérios de encerramento ficam no
[registro central de pendências](./pending-source-investigations.md).

A Plataforma GIS CCUS Brasil (IPR/PUCRS) foi inspecionada por metadados em
2026-12-13; veja [ipr-ccus-platform.md](./ipr-ccus-platform.md).

| Modal | Fonte prioritária | Evidência atual | Limitações principais |
|---|---|---|---|
| Dutoviário | EPE, camada WEBMAP 55 | 129 feições consultadas; amostra anterior de 25 examinada; Polyline, EPSG:4674 | Não comprova operação, capacidade, integridade ou compatibilidade com CO₂. WMS/WFS ANP retornaram 403 em 2026-12-03. |
| Rodoviário | DNIT, WFS `vgeo:vw_snv_rod` | GetCapabilities/DescribeFeatureType testados; 343.892 registros sem filtro; 7.685 para `Versao_SNV='202610A'` | O filtro não é a contagem total. `dt_ini` é `xsd:date`, sem semântica documentada; paginação WFS com `startIndex` não reproduzida. IDs, operação e restrições não validados. |
| Ferroviário | ANTT, malha ferroviária e Declaração de Rede | Página oficial lista shapefile modificado em 06/03/2026 e dicionário de dados (09/10/2026); ambos retornaram 403 no download. Planilha EFC 2025 local examinada. | `Código` de pátio e `Pátio A/B`, `Linha` e km são candidatos, não chaves confirmadas. Sem geometria acessível não há junção. Camadas Infra S.A. são espelhos/derivações, não fontes independentes. |
| Aquaviário interior | ANTAQ, VEN 2022, em conjunto com a rede SNV do DNIT | VEN local íntegra: 313 linhas, 313 `idhidrovia` distintos e nenhuma geometria inválida; DNIT SNV aquaviário: 75 feições | Unidades de `vel_cional`, `extensao` e profundidades não documentadas; navegabilidade atual não confirmada. VEN e SNV têm escopos distintos. |
| Portuário | ANTAQ, Instalações Portuárias | ZIP íntegro: 1.179 pontos EPSG:4674, sem geometria inválida; 60 fora do envelope exploratório; 63 pares tabulares divergem da geometria em >100 m | 59 dos 60 parecem nós de referência internacionais e um é inconclusivo. Há coordenadas com discrepâncias de até centenas de km; nenhuma geometria foi corrigida. Outorga não comprova operação/capacidade; licença específica pendente. |
| Nós logísticos | ANTAQ, ANTT e camadas auxiliares do ONTL/Infra S.A. | Portos, pátios e terminais identificados individualmente | Cobertura, proveniência e licença variam; capacidade, acesso intermodal e operação não foram validados. |

O catálogo canônico mantém fontes e camadas individualizadas em
[`site/data/catalog/sources.yaml`](../../site/data/catalog/sources.yaml).
Nenhuma fonte auditada nesta etapa foi declarada operacionalmente validada.
O detalhamento por feição, incluindo IDs/coordenadas dos 60 pontos fora do
envelope e discrepâncias tabulares, é gerado localmente em
`data/interim/lote4/antaq-audit-report.json` pelo script de auditoria; esse
relatório é ignorado pelo Git enquanto a licença específica dos arquivos não
for confirmada.
