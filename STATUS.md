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
| 8A — ativos e topologia do piloto | `[DONE]` com limitações | Rede só de dutos |
| 8B — conectividade e corredores hipotéticos | `[DONE]` como triagem | Nenhuma conexão de CO₂ confirmada |
| 8C — restrições, classificação e aba Modelar | `[DONE]` como triagem | 36 alternativas, todas `RESTRICTED` |
| 9 — TTEA | `[NEXT]` | Parâmetros com fonte rastreável |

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

## Lote 8A

- `docs/research/pilot-es-network.md`, ADR-0005 e `data/networks/pilot_es/`.
- Inventário: 50 emissores, 60 campos candidatos, dutos, terminais e portos.
- Rede declarada: gás 53 nós e 46 arestas (12 componentes); óleo 20 nós e 15
  arestas (5 componentes). Rodovia, ferrovia e porto: sem topologia.
- **Nenhum emissor nem campo tem conexão documentada com um duto.**
- Catálogo, portal, pendências (IPR-TOPO, IPR-TEXT, IPR-EMIS-002) e roadmap
  atualizados.

## Lote 8B

- `docs/research/pilot-es-lote8b.md` e ADR-0006.
- Conectividade classificada (`CONFIRMED`, `CONTRADICTED`, `UNRESOLVED`);
  nenhuma conexão de CO₂ confirmada.
- Emissões: inconsistências classificadas, valores não substituídos; comparação
  ES × PR recebeu ressalva.
- Restrições: CNUC e camadas do IBGE incorporadas na triagem; vegetação nativa,
  fundiário, APP, mineração e mar sem avaliação.
- 24 corredores **hipotéticos** (3 origens, 2 destinos, 4 cenários), sem custo.
  Não são rotas validadas.

## Lote 8C

- `docs/research/pilot-es-lote8c.md` e ADR-0007 (grupos A–D e classificação).
- Novas camadas: IJSN, IEMA, INCRA, IPHAN, CECAV, ANM, SGB/CPRM, ANA e CAR (APP);
  lacunas: FUNAI, MapBiomas, geotecnia, fundiário e área marítima.
- 36 corredores **hipotéticos** (6 cenários), todos `RESTRICTED`; os 24 do 8B
  estão em `baseline_8B/`.
- Aba **Modelar** no portal; Explorar não mostra corredores.

## Etapa 1 — auditoria dos critérios (13/12/2026)

- Concluída e aprovada: [relatório](docs/research/pilot-es-etapa1-auditoria.md)
  e `data/networks/pilot_es_hypothetical/audit_etapa1/`.

## Lote 8D (Etapa 2)

- [Relatório](docs/research/pilot-es-lote8d.md) e ADR-0008. Revisado; commit e
  publicação autorizados em 13/12/2026.
- Mesmas 36 geometrias da 8C; todas “Requer avaliação específica”, com motivos
  separados. 8B e 8C preservados (hashes em `v8D/manifest.json`).
- Sítios e cavernas fora da camada pública a partir desta publicação. **O
  histórico do Git ainda contém as posições** (commit `329917c`).
- Próxima etapa: Lote 9 — TTEA.

## Decisões em aberto

- Pesos e exclusões dos cenários: hipóteses sem calibração; precisam de revisão
  por especialista antes de qualquer uso além de triagem.
- Acesso ao MapBiomas e à FUNAI (hoje respondem HTTP 403).
- Licenças das camadas do GeoBases-ES.
- Fonte de emissões com ano-base para substituir ou completar a camada atual.

Registrado em 13/12/2026: o uso dos dados IPR é pesquisa e desenvolvimento não
comercial, autorizado com citação (IPR-LIC-001).

## Próxima etapa

Lote 9 (parâmetros do TTEA com evidência rastreável) depois de revisar as
hipóteses do 8C. Camadas marinhas são pré-requisito para rotear até o mar.

## Verificações (13/12/2026)

- `pytest`, `ruff check .`, `validate-assets` e build do Hugo 0.169.0:
  concluídos (catálogo com 72 registros).
- `ruff format --check .`: há arquivos antigos fora do padrão; o CI não executa
  essa verificação.
- Não reverificados: IndexedDB no navegador e os números das auditorias de
  2026-12-04.
