# GeoINFRA — Estado do projeto

**Atualização:** 13/12/2026. Registro central do estado. A sequência e a
metodologia estão no plano metodológico v2 (`GEOINFRA_PLANO_METODOLOGICO_ROADMAP_CCUS_v2_2026-12-11.md`,
mantido fora do repositório, na pasta acima dele).

## Lotes

| Lote | Estado | Evidência ou pendência |
|---|---|---|
| Fundação, 0B (auditorias e ingestão 6B), 0D | `[DONE]` | Commit `ee9cb4f`; 69 testes passavam antes do Lote 7A |
| 7A — fontes, IPR e matriz de dados | `[DONE]` | Commit `0fa494a` e o commit de snapshot e comparação |
| 7B — seleção do piloto | `[DONE]` | ADR-0004: Espírito Santo; Paraná como segundo caso |
| 8A — ativos e topologia do piloto | `[PENDING]` | Próxima etapa; não iniciada |
| 8B em diante | `[PENDING]` | Depende do 8A |

## Lote 7A

- Metadados de 32 camadas IPR; matriz de 184 camadas em `docs/data/ipr-layer-matrix.csv`.
- Leitura de 33 camadas (19.508 registros) para `data/raw/ipr_ccus/2026-12-13/`,
  com SHA-256; `FID` único e sem nulos. Relatório: `docs/data/ipr-ccus-platform.md`.
- Catálogo: portal IPR, 22 camadas IPR e 9 portais adicionais.
- Divergência do plano: contagens e estatísticas do servidor deram HTTP 504; o
  perfil foi calculado localmente sobre os registros.
- Fica registrado, sem bloquear: os 9 portais novos só tiveram o acesso testado;
  IBGE e SEEG responderam HTTP 403.

## Lote 7B

- `docs/research/pilot-region-comparison.md` e `pilot-region-indicators.csv`.
- Decisão de 13/12/2026: Espírito Santo como piloto principal; Paraná como
  segundo caso para comparação e validação posterior
  (`docs/decisions/ADR-0004-pilot-region.md`).

## Decisões em aberto

Nenhuma. Registrado em 13/12/2026: o uso dos dados IPR é pesquisa e
desenvolvimento não comercial, autorizado com citação (IPR-LIC-001).

## Próxima etapa

Lote 8A no Espírito Santo: ativos do piloto, nós e arestas com conectividade
documentada. Antes, avaliar as lacunas listadas na comparação.

## Verificações (13/12/2026)

- `pytest`: 76 passaram. `ruff check .`: sem erros. Hugo 0.169.0: build concluído.
- `ruff format --check .`: 12 arquivos anteriores ao Lote 7A fora do padrão; o CI
  não executa essa verificação.
- Não reverificados nesta sessão: publicação no GitHub Pages, IndexedDB no
  navegador e os números das auditorias de 2026-12-04.
