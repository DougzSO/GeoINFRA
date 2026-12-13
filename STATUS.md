# GeoINFRA — Estado do projeto

**Atualização:** 13/12/2026. Registro central do estado. A sequência e a
metodologia estão no plano metodológico v2 (`GEOINFRA_PLANO_METODOLOGICO_ROADMAP_CCUS_v2_2026-12-11.md`,
mantido fora do repositório, na pasta acima dele).

## Lotes

| Lote | Estado | Evidência ou pendência |
|---|---|---|
| Fundação, 0B (auditorias e ingestão 6B), 0D | `[DONE]` | Commit `ee9cb4f`; 69 testes passavam antes do Lote 7A |
| 7A — fontes, IPR e matriz de dados | `[IN_PROGRESS]` | Ver abaixo |
| 7B — seleção do piloto | `[PENDING]` | Depende do 7A; exige decisão do usuário |
| 8A em diante | `[PENDING]` | Depende do piloto |

## Lote 7A

Concluído:

- Coletor reproduzível de metadados ArcGIS: `src/geoinfra/arcgis_audit.py` e
  `scripts/audit_ipr_services.py`, com testes.
- Metadados de 32 camadas IPR prioritárias; matriz de 184 camadas em
  `docs/data/ipr-layer-matrix.csv`.
- Catálogo: portal IPR, 20 camadas IPR e 9 portais (SGB, Ministério dos
  Transportes, MMA/CNUC, ICMBio, FUNAI, IBGE, ANA, MapBiomas, SEEG).
- Relatório: `docs/data/ipr-ccus-platform.md`.

Pendente:

- Unicidade de ID, extensão, valores ausentes e contagem por UF das camadas IPR:
  `[BLOCKED]` por HTTP 504 no `/query` (IPR-QUERY-001).
- Inspeção de conjuntos específicos nos 9 portais novos (só o acesso à página foi
  testado). IBGE e SEEG recusaram a requisição (HTTP 403); não contornar.
- Amostra de feições das camadas IPR: não obtida.

## Decisões em aberto

Nenhuma. Decidido em 13/12/2026: o uso dos dados IPR é pesquisa e
desenvolvimento não comercial, autorizado com citação (IPR-LIC-001), e o Lote
7A pode receber commit local, sem push.

## Próxima etapa

Reexecutar os agregados (`python scripts/audit_ipr_services.py --aggregates`) e
então preparar a comparação Espírito Santo × Paraná do Lote 7B. As camadas de
usinas de biocombustível não têm campo de UF e exigirão recorte espacial.

## Verificações (13/12/2026)

- `pytest`: 72 passaram. `ruff check .`: sem erros. Hugo 0.169.0: build concluído.
- `ruff format --check .`: 12 arquivos anteriores ao Lote 7A fora do padrão; o CI
  não executa essa verificação.
- Não reverificados nesta sessão: publicação no GitHub Pages, IndexedDB no
  navegador e os números das auditorias de 2026-12-04.
