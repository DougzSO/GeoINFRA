# Piloto Espírito Santo (Lote 8A)

Tabelas derivadas, geradas por `scripts/build_pilot_network.py`. Fonte: PUCRS.
Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto
Alegre: IPR, 2024. Uso de pesquisa não comercial, com essa citação.

| Arquivo | Conteúdo |
|---|---|
| `assets.csv` | Inventário com ID provisório, camada e `FID` de origem |
| `nodes.csv`, `edges.csv` | Rede declarada (dutos) e nós isolados de origem e destino |
| `candidate_links.csv` | Relações **não confirmadas**; nunca usar como conexão |
| `transport_summary.csv` | Rodovia e ferrovia por status declarado, sem topologia |

Método e limites: [relatório](../../../docs/research/pilot-es-network.md) e
[ADR-0005](../../../docs/decisions/ADR-0005-connectivity-rules.md). Não são
rotas, capacidades operacionais nem indicação de aptidão para CO₂.

## Lote 8B

| Arquivo | Conteúdo |
|---|---|
| `connectivity_evidence.csv` | Afirmações `CONFIRMED`, `CONTRADICTED` ou `UNRESOLVED`, com fonte |
| `emissions_issues.csv` | Inconsistências de emissões; valores da fonte não são substituídos |
| `documents_manifest.csv` | Documentos consultados, URL, tamanho e SHA-256 |

Traçados hipotéticos ficam em [`../pilot_es_hypothetical/`](../pilot_es_hypothetical/),
nunca nestas tabelas. Ver o [relatório do 8B](../../../docs/research/pilot-es-lote8b.md).
