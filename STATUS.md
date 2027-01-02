# GeoINFRA — Estado do projeto

**Atualização:** 26/12/2026. Registro central do estado. A sequência e a
metodologia estão no plano metodológico v3 (`GEOINFRA_PLANO_METODOLOGICO_ROADMAP_v3_2026-12-15.md`,
mantido fora do repositório, na pasta acima dele). Metodologia consolidada:
[docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Lotes

| Lote | Estado | Evidência ou pendência |
|---|---|---|
| Fundação, 0B (auditorias e ingestão 6B), 0D | `[DONE]` | Commit `ee9cb4f`; 69 testes passavam antes do Lote 7A |
| 7A — fontes, IPR e matriz de dados | `[DONE]` | Commit `0fa494a` e o commit de snapshot e comparação |
| 7B — seleção do piloto | `[DONE]` | ADR-0004: Espírito Santo; Paraná como segundo caso |
| 8A — ativos e topologia do piloto | `[DONE]` com limitações | Rede só de dutos |
| 8B — conectividade e corredores hipotéticos | `[DONE]` como triagem | Nenhuma conexão de CO₂ confirmada |
| 8C — restrições, classificação e aba Modelar | `[DONE]` como triagem | 36 alternativas, todas `RESTRICTED` |
| 8E-1 — fundamentação dos critérios (VMBE) | `[DONE]`; aprovado em 14/12/2026 | ADR-0011 ACCEPTED |
| 8E-2 — aplicação da VMBE e corredores 8E | `[DONE]` como triagem; fechado em 14/12/2026 | Nenhum par estável; corredores exploratórios; publicados no portal em 14/12/2026 com a APP do CAR |
| P0 — esquema único de parâmetros | implementado e publicado | 8E reproduzida; sem interface nova |
| P1 — execução imutável | implementado e publicado (`93fd898`) | 8E reproduzida por execuções; P2–P7 não iniciados |
| 9 — TTEA | `[DONE]` no escopo do primeiro módulo | Sem barcaça, sem comparação entre bases monetárias, sem validação para o Brasil |
| 10A — núcleo LP | `[DONE]` | Validado só em redes sintéticas; não aplicado ao piloto |
| 10B-0 — evidências para o LP | `[DONE — EVIDÊNCIAS LEVANTADAS, COM LACUNAS]` | Sem emissão anual por instalação, taxa de injeção nem revisão dos pesos |
| 10B-1 — cenários candidatos | preparado; A1–A5 aprovadas | 72 combinações hipotéticas, uma origem; sem custo e sem LP |
| 10B-2 — busca de segunda fonte | concluída | Nenhuma fonte quantitativa adicional qualificada |
| 10B — LP do piloto ES | `[BLOCKED]` | Falta segunda fonte com oferta fundamentada e decisão de alocação relevante |
| Padronização da página ES (15/12/2026) | `[DONE]` no portal local | Área explicativa de sete seções acima do mapa, comum a SP e ES; sem alteração de dados, pesos ou resultados; aprovação cartográfica do usuário não concedida |
| M0 — decisões de base da trilha Modelar dinâmico (15/12/2026) | `[DONE]` | ADR-0022 a ADR-0025 ACCEPTED; METHODOLOGY E.1, F, G e seção "Dynamic modelling"; pesquisa de parâmetros encerrada (31 parâmetros). Sem código. |
| M0.1 a M6 — trilha Modelar dinâmico (15/12/2026) | `[DONE]`, ADR-0028 a ADR-0031 aceitos (0029 a 0031 em 27/12/2026), sem validação visual do responsável | Ver a seção "Trilha Modelar dinâmico M0.1 a M6". ADR-0026, 0027 e 0032 ACCEPTED |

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
  histórico do Git ainda contém as posições** (objetos antigos, anteriores à
  reescrita).

## Lote 8E-1 — VMBE (14/12/2026), aprovado

- [Relatório](docs/research/pilot-es-lote8e.md), preservado como histórico. Matriz
  aprovada com 35 itens (cópia em `data/assumptions/vmbe-v0.1/`).

## Lote 8E-2 — aplicação da VMBE (14/12/2026), fechado

- [Relatório](docs/research/pilot-es-lote8e2.md), [método 0.2](docs/modeling/vmbe.md),
  ADR-0011 (**ACCEPTED**), item 5 do ADR-0009 revisto.
- 36 itens na versão 8E (RPPN separada): 12 fundamentados, 17 parciais, 6
  hipóteses, 1 lacuna. Planície restrita a várzeas e flúvio-marinhas, peso 1,5
  mantido; travessias por evento; 5 km só no cenário de duto; cavernas corrigidas.
- 66 traçados `HYPOTHETICAL`. Indicador 90%/90%: **nenhum par estável** a 250 nem
  a 500 m. Nenhum custo calculado.
- 8B, 8C, 8D e `parameters.json` histórico preservados.
- APP do CAR consultada em 14/12/2026 para os 66 traçados (autodeclarada, licença não
  verificada): 0,80 a 23,59 km por traçado; no `S_ref`, 1,15 a 19,53 km. Nenhuma
  classificação mudou. A aba Modelar foi publicada com essa versão (`v8E/app/`).
- Nenhuma localização preferida, nenhum custo calculado, nenhum traçado de
  implantação.

## Parametrização — ADR-0012 aceito; P0 implementado (14/12/2026)

- [Especificação](docs/architecture/parametrizacao.md), inventário de 96
  parâmetros em `data/assumptions/parameter-inventory.csv` e ADR-0012
  (**ACCEPTED**; só o P0 autorizado).
- P0: registro único em `data/assumptions/parameter-registry.json`, lido pelo
  motor; 56 parâmetros consumidos pelo motor, 19 pelos CSVs do TTEA, 11
  reservados. 8E reproduzida com os mesmos hashes (`scripts/reproduce_8e.py`).
- `S_perm`: decidido como cenário permissivo de diagnóstico e sensibilidade
  ([ADR-0013](docs/decisions/ADR-0013-s-perm-diagnostic-scenario.md)). Rotulado na
  aba Modelar publicada em 14/12/2026.
- Hoje **nada é recalculado pela interface**; a aba Modelar só filtra resultados.

## P1 — execução imutável (14/12/2026)

- `python scripts/geoinfra_run.py run --scenario S_ref` grava uma execução selada em
  `data/runs/local/` (fora do Git); `verify` e `compare` conferem integridade e
  reprodução.
- 8E reproduzida nos 11 cenários (132 linhas e 66 geometrias). 336 testes e
  `ruff check` aprovados.
- Cobre só roteamento: classificação, APP, sensibilidade e portal ficam fora.
- P2 a P7 não iniciados nem autorizados.

## Lote 9 — TTEA `[DONE]`

- [Relatório](docs/research/pilot-es-lote9.md), ADR-0009 (ACCEPTED), `data/ttea/`.
- LCOT de duto em terra com CAPEX/O&M e aviso fora de 1.000–20.000 t/d e
  100–500 km; caminhão e ferrovia por tarifa linear; navio só em pontos
  publicados; **barcaça NÃO IMPLEMENTADA**.
- Cada resultado mantém moeda e ano originais; comparações entre moedas ou anos
  diferentes desabilitadas.
- Stolaroff e McCollum & Ogden conferidos nos PDFs originais (leitura assistida
  por IA, sem revisão especializada).
- Limitações: nenhum parâmetro brasileiro; `PIPE-FL` e `PIPE-FT` são hipóteses;
  sem compressão; volumes e distâncias hipotéticos; nenhum custo aplicado aos
  corredores.

## Lote 10A — núcleo do LP `[DONE]`

- [Método](docs/modeling/lp-transport.md), ADR-0010 (ACCEPTED),
  `src/geoinfra/lp.py`, `data/lp/synthetic/`.
- Uma commodity, um período, rede fixa e contínua; sem decisões inteiras, custos
  fixos ou aplicação multimodal real.
- Rede sintética: 1 caso ótimo e 4 inviáveis; busca exaustiva em redes
  aleatórias. Sem dado do Espírito Santo.

## Fechamento dos Lotes 9 e 10A (13/12/2026)

- TTEA: parâmetros não conferidos passam a ser bloqueados em comparações; pontos
  publicados exigem uma única base verificada; manifesto com hashes das saídas.
  Os três valores de Stolaroff passaram de `extracted` a `checked`, sem mudar.
- LP: corrigido laço infinito com custos unitários grandes (tolerância de custo
  absoluta); testes novos de custo nulo, ótimos múltiplos e limites.
- Commit e push autorizados em 13/12/2026; portal e catálogo não alterados.

## Lote 10B (13/12/2026)

- [Levantamento 10B-0](docs/research/pilot-es-lote10b-evidencias.md),
  `data/assumptions/lp-evidence-register.csv` e `route-weight-review.csv` (três
  revisões `pending`).
- [Cenários](docs/research/pilot-es-lote10b-cenarios.md): 72 combinações (6–16
  pol); 54 históricos em `v1-54/`, 72 aprovados em `v2-72/`. João Santos →
  Mucuri é só arco lógico.
- [Segunda fonte](docs/research/pilot-es-lote10b-segunda-fonte.md): encerrada sem
  resultado qualificado.
- 620,53 kt **não** é emissão anual confirmada; as ofertas são hipóteses
  (`data/assumptions/emitter-emission-classes.csv`).
- LP não executado, custos não calculados, portal não alterado.

## Decisões em aberto

- Índice de preços e câmbio para uma base monetária comum do TTEA.
- Volumes de CO₂ antes de custos.
- Pesos e exclusões dos cenários: hipóteses sem calibração. O ADR-0011 (aceito)
  substitui as três revisões externas pela VMBE na fase preliminar.
- Acesso ao MapBiomas e à FUNAI (hoje respondem HTTP 403).
- Licenças das camadas do GeoBases-ES.
- Fonte de emissões com ano-base para substituir ou completar a camada atual.

Registrado em 13/12/2026: o uso dos dados IPR é pesquisa e desenvolvimento não
comercial, autorizado com citação (IPR-LIC-001).

## Prioridade (14/12/2026)

SP definido como primeiro piloto aplicado; ES preservado como segundo piloto.
Depois: Modelar multipiloto e parametrização incremental, conforme a
necessidade.

## SP-0 e Modelar multipiloto — versão para revisão visual

- [Relatório SP-0](docs/research/pilot-sp-sp0.md), conjunto `sp-0.2`: 161
  unidades de biocombustíveis, REPLAN, OSBRA, GASBOL e ligações esquemáticas em
  reta; sem traçado, rede, custo ou capacidade.
- Limitações: emissões brutas sem ano-base; capturável e disponível não
  estimados; faltam em SP terras indígenas, quilombolas, APP, hidrografia,
  relevo, uso do solo e patrimônio.
- [ADR-0014](docs/decisions/ADR-0014-multi-pilot-architecture.md) (ACCEPTED):
  registro de pilotos, seletor na aba Modelar, `pilot_id` nas execuções P1.
- Validação: testes, `ruff check`, `node --check` e build do Hugo; conteúdo do
  ES igual ao anterior em teste sem navegador; `S_ref` idêntico à 8E.
- Publicado em 14/12/2026 (`bdbeeaf`): “Quality checks” e “Build and deploy”
  aprovados; 39 arquivos de dados e scripts do portal iguais aos do commit.
- Inspeção visual aprovada pelo responsável em 14/12/2026.
- Conteúdo não publicável fica fora do Git (`data/private/`).

## SP-1a — camadas, matriz e grade-base (14/12/2026), aguarda revisão

- 14 camadas em `data/raw/sp1a/` (2,7 GB, fora do Git), contagens iguais às dos
  serviços: [registro](data/networks/pilot_sp/sp1a/layer_register.csv),
  [validação](data/networks/pilot_sp/sp1a/validation.json) e
  [terras indígenas](data/networks/pilot_sp/sp1a/ti_reconciliation.csv).
- [Matriz SP](data/assumptions/pilot-sp/criteria-matrix.csv): 34 critérios,
  **proposta, sem pesos**.
- Grade de 500 m (992.426 células em SP), um array por camada, sem superfície
  ponderada nem rota ([manifesto](data/networks/pilot_sp/sp1a/grid_manifest.json)).
- Lacunas: uso do solo, mineração, assentamentos, arqueologia, zonas de
  amortecimento, APP e fundiário. A camada do DataGEO chamada “sítios
  arqueológicos” é de sítios geológicos e paleontológicos.
- Nomes das unidades de conservação do SP-0 corrigidos e publicados (`sp-0.3`,
  `37177c3`).
- O SP-1a segue sem commit, push ou publicação.

### Publicação (14/12/2026)

- Responsável autorizou publicar, com commit e push em `main`, e informou que os
  mapas de conferência foram inspecionados visualmente e estão bons.
- Matriz SP `PROPOSED`; [matriz ES](data/assumptions/pilot-es/README.md) no
  mesmo formato, sem alterar valores, grade ou rotas da 8E.
- Referências legais corrigidas no `meta.json` público do ES (só textos); hashes
  atualizados nos manifestos com registro de errata. As configurações
  congeladas 8B–8E mantêm os textos antigos, listados na errata.
- Licenças pesquisadas ([METHODOLOGY E.1](docs/METHODOLOGY.md#e1-data-licences)):
  DataGEO-SP e GeoBases-ES **sem licença localizada**; IBGE e ANA sem licença
  nomeada.
- Pendências: exposição histórica de dados sensíveis; revisão jurídica das
  matrizes; ADPF 935 sem consulta ao andamento oficial.

### Revisão pós-publicação (14/12/2026), aguarda decisão, só local

- Publicado: `cc75e1f`; 39 arquivos do portal iguais aos do commit; hashes de
  8B a 8E conferidos.
- Matrizes SP e ES revistas em [fontes primárias](docs/research/legal-review-2026-12-14.md);
  nenhum peso ou resultado alterado.
- [Critérios de aceite do SP-1b](docs/research/pilot-sp-sp1b-acceptance.md);
  SP-1b não autorizado.
- Exposição histórica de dados sensíveis inventariada; plano de remediação fora
  do repositório, sem execução.
- Divergência no portal: o texto de limitações do SP ainda lista como faltantes
  camadas já baixadas no SP-1a (não exibidas no mapa).

### Preparação autorizada (14/12/2026), só local

Registro do momento; o estado da remediação e do SP-1b está nas seções seguintes.

- Remediação do histórico **preparada e validada em clone isolado; não enviada**.
  Pedidos ao GitHub Support e ao jsDelivr redigidos, **não enviados**.
- Matrizes: pendência concreta por linha; situação da ADPF 935 e das ações sobre
  a Lei 15.190 atualizada.
- SP-1b em preparação exploratória:
  [diagnóstico por critério](docs/research/pilot-sp-sp1b-diagnostics.md) e
  [proposta de ponderação](docs/research/pilot-sp-sp1b-weighting-proposal.md),
  sem superfície combinada nem corredores.
- Licenças: tabela em METHODOLOGY E.1; atribuição do SRTM acrescentada ao portal
  localmente.

### Histórico: remediação encerrada (14/12/2026)

- Histórico sanitizado publicado em `main` (`c28400b`); o portal usa a versão
  sanitizada. Repositório local realinhado.
- Um commit anterior à reescrita **continua recuperável pelo identificador
  antigo** no GitHub. O responsável pelo projeto aceita conscientemente essa exposição
  residual neste framework de desenvolvimento.
- Sem novos pedidos de purge ou remediação nesta etapa. Os rascunhos ao GitHub
  Support e ao jsDelivr não serão enviados.
- A aceitação não confirma domínio público, licença de redistribuição ou
  autorização de uso dos dados.
- Futura plataforma operacional: ver
  [Data Release Gate](docs/METHODOLOGY.md#future-operational-platform--data-release-gate).

### SP-1b: primeiros experimentos exploratórios (14/12/2026), só local

Rodada histórica, com fator de paralelismo não validado.

- Autorizados ([ADR-0015](docs/decisions/ADR-0015-sp1b-exploratorio.md)); não
  aprovam pesos, corredor nem rota.
- Alternativas A, B, C e D para 152 unidades até a REPLAN, 5 cenários, 15
  variações de um fator e 200 sorteios
  ([relatório](docs/research/pilot-sp-sp1b-experiments.md)).
- Sem fator de paralelismo, A a D quase coincidem; a diferença entre A e B
  depende de um valor arbitrário. Restrições sem decisão ficam como exposição.
- Drenagem IBGE e ANA mantidas como variantes independentes.
- Parciais: critérios de aceite 2, 4 e 10 não atendidos.

### SP-1b: rede compartilhada e restrições (14/12/2026), só local

- Fator de paralelismo com OSBRA/GASBOL **retirado**; a primeira rodada fica
  como histórica, com fator não validado.
- Rede compartilhada (heurística de Steiner) com 152 fontes conectadas:
  ~3,9 mil km contra ~11,2 mil km da união de caminhos, mas com caminho mediano
  de cada fonte quase dobrado (531 contra 274 km).
  [Relatório](docs/research/pilot-sp-sp1b-network.md).
- Restrições classificadas em bloqueio, penalidade e alerta
  ([ADR-0016](docs/decisions/ADR-0016-rede-compartilhada-restricoes.md)); nenhum
  bloqueio adotado; pesos e estados aplicados não mudaram.
- Drenagem: IBGE principal para travessias, ANA como variante; sem fusão.
- Sete mapas locais inspecionados visualmente; não aprovados para publicação.
- [Lacunas de dados](docs/research/pilot-sp-data-gaps.md) priorizadas; nada
  baixado.
- O portal não mudou: o roteamento não está publicado nem implementado nele.

### SP-1b: aquisição de dados (14/12/2026), só local

- Dados brutos em raiz externa (`GEOINFRA_DATA_ROOT`), fora do Git: drenagem
  estadual (CPLA 2013), hidrografia ANA 2013, BC250, uso da terra IBGE 2020 e
  cavernas CANIE (área restrita).
- Ainda não usados nos experimentos. Faltam largura de rios para APP, zonas de
  amortecimento e IPHAN.
- [Relatório](docs/research/pilot-sp-sp1b-acquisition.md).

## SP-1b — fechamento de dados e diagnósticos (14/12/2026), publicado em 14/12/2026

[Relatório](docs/research/pilot-sp-sp1b-closure.md).

- Drenagem: IBGE, ANA e CPLA comparadas com a mesma configuração. Sem evidência
  para eleger uma; as três ficam como sensibilidade (IBGE é a referência de
  trabalho).
- Uso do solo IBGE 2020 (cerca de 1 km) e cavernas (só contagens) como
  diagnóstico, fora da função de custo.
- APP e zonas de amortecimento seguem como lacunas.
- Licenças: DataGEO-SP e CANIE sem licença de redistribuição; nada derivado é
  publicado.
- Cavernas e arqueologia: nenhuma posição no repositório.
- Estados dos dados separados: nada com conteúdo validado nem liberado para
  redistribuição. CANIE: página permite reuso com citação, Plano de Dados Abertos
  2021-2023 marca como sigiloso; confirmar com o CECAV. DataGEO: pedir
  confirmação escrita à CPLA.
- Lacunas: MapBiomas, FBDS, IPHAN, zonas de amortecimento, largura de rios para
  APP, vazões capturáveis, parâmetros de engenharia de dutos.
- Mapas inspecionados (locais, sem aprovação cartográfica): drenagens, rede por
  drenagem, extensão x percurso, uso do solo, cavernas por quadrícula de 25 km,
  áreas protegidas. Limites: CPLA e IBGE difíceis de distinguir; divergências
  pequenas e unidades pequenas quase não aparecem.

## SP-1b — fechado no escopo exploratório (14/12/2026)

Rede candidata exploratória, sem rota aprovada. Continuam dependentes de
evidência: licenças DataGEO e CANIE, zonas de amortecimento, APP e parâmetros de
duto. As tabelas derivadas das camadas DataGEO e CANIE ficam locais.

## SP-1c — qualificação preliminar da oferta, fechado (14/12/2026)

Relatório: [pilot-sp-sp1c](docs/research/pilot-sp-sp1c.md); dados em
`data/supply/sp1c/`.

- Produção de etanol observada em SP, 2021-2025: 11,9 a 13,7 milhões de m³/ano.
- CO₂ bruto teórico da fermentação (classe B): 8,8 a 10,1 Mt/ano.
- Oferta potencial: 7,4 / 8,9 / 10,1 Mt/ano (baixo, central, alto), sem
  disponibilidade nem perdas de condicionamento.
- Por unidade (classe C): total estadual repartido pela capacidade de hidratado
  em 143 instalações; 29 sem estimativa (classe D).
- Julho como cenário sazonal separado (cerca de 1,87 vez a média mensal anual; kt/mês = oferta mensal estimada, t/d = média diária equivalente; não é pico diário medido nem previsão por usina).
- Cogeração fora do caso-base. O valor de 21,3 Mt/ano saiu do portal.
- REPLAN: destino geográfico de referência, sem capacidade de recebimento.
- Consultas à CPLA e ao CECAV: minutas prontas, **não enviadas**.

## Publicação (14/12/2026)

SP-1b, SP-1c e a correção da página de São Paulo publicados (`0e7a95b`);
`Quality checks` e `Build and deploy` concluídos com sucesso e página pública
conferida. Ficaram locais as tabelas do SP-1b que dependem de camadas DataGEO ou
CANIE.

## SP-2 — oferta, balanço de massa e fluxos exploratórios (em andamento)

Plano aprovado em 15/12/2026; resultados em `data/supply/sp2/`. Registro completo
em [docs/research/pilot-sp-sp2.md](docs/research/pilot-sp-sp2.md).

| Etapa | Estado | Evidência |
|---|---|---|
| SP-2.1 auditoria das entradas | feita; 36 checagens, 0 falhas | `data/supply/sp2/input_checks.csv` |
| SP-2.2 balanço de massa e cenários | feita; 24 reconciliações, 0 falhas; julho em kt/mês e t/d médio | `data/supply/sp2/balance_*.csv` |
| SP-2.3 grafo de rede: nós por célula, arestas, trechos, família de redes | feita; 71 checagens (67 aprovadas, 4 informativas, 0 falhas) | `data/supply/sp2/network/`; [ADR-0017](docs/decisions/ADR-0017-sp2-nos-por-celula-e-familia-de-redes.md) |
| SP-2.4 fluxos exigidos, conferência SciPy, sensibilidade de capacidade hipotética | feita; execução `sp2-4-7a878aa371b2`: 4 árvores × 9 cenários de oferta, 109 conferências solver interno × SciPy, 72 casos de limite hipotético, 0 falhas; a árvore não escolhe rota | `data/supply/sp2/flows/<run_id>/`; [ADR-0018](docs/decisions/ADR-0018-sp2-lp-em-grafo-comprimido-e-scipy-como-conferencia.md); `scipy>=1.13,<2` só no extra `dev` |
| SP-2.5 registro de parâmetros faltantes | feita (15/12/2026); 31 parâmetros, 13 de prioridade P1 | `data/supply/sp2/missing_parameters.csv`; nenhum valor inventado; CAPEX/OPEX vazios; roteiro em 5 etapas no ADR-0019 |
| SP-2.5 matriz e arquitetura da etapa 2 | feita (15/12/2026) como projeto | matriz prioridade × impacto com fontes candidatas não verificadas (`docs/research/pilot-sp-sp2-5-matrix.md`); arquitetura em `docs/architecture/alternative-routes-stage.md` e ADR-0020; nada implementado; multimodal não iniciado |
| SP-2.5 P1 e P2: pesquisa (15/12/2026), plano de aquisição em andamento | pesquisa feita; nada gravado no repositório | P1: nenhuma capacidade de recebimento da REPLAN documentada (hub da Bacia do Paraná só em estudo; estudo de armazenamento não prova recebimento). P2: nenhuma composição medida do CO₂ de fermentação brasileiro; ISO 27913:2024 `OFFICIAL_SCOPE_AND_EDITION_VERIFIED` (`read_depth=excerpts`); Decreto 13.095/2026 não fixa composição. Material em `D:\Douglas\GeoINFRA_data\sp2_5_docs\` (fora do Git); será consolidado no plano de aquisição |
| SP-2.5 P3 localização dos 11 produtores sem coordenadas | feita (15/12/2026), só local | 0 classe A, 0 B, 1 C (Clementina, só diagnóstico, ~33 km das redes compartilhadas), 10 D; o ponto candidato de Dois Córregos coincide com a usina Cereale já localizada e não foi atribuído; oferta inalterada e reconciliada (435,404 kt/ano central); quatro redes intactas, nenhuma aresta criada; 487 testes, Ruff limpo. [Relatório](docs/research/pilot-sp-sp2-5-location.md); tabelas em `data/supply/sp2/locations/` (no `.gitignore`); [ADR-0021](docs/decisions/ADR-0021-sp2-5-classes-de-localizacao-e-governanca-de-parametros-editaveis.md) |
| SP-2.5 P4 evidência territorial, ambiental e legal | feita (15/12/2026), só local | Textos oficiais lidos (CONAMA 428, 473, 508; IN MMA 2/2017; PI 60/2015; CETESB 017/2026). A faixa de 3 km da CONAMA 428 expirou em dez/2020; os 2 km da 508/2025 são **ciência ao gestor** (sem EIA/RIMA), não proibição; a PI 60 vale só para licenciamento federal (IBAMA); a IN 2/2017 é método de relevância de cavernas. Redes cruzam 21 UCs, 1,4 km de TI e 0,1 km quilombola (W1), 2 células com cavernas. **Nenhuma proibição legal comprovada; nenhum bloqueio ou peso criado.** SIGEF/CAR, arqueologia e APP não avaliados. Registro central intacto. [Relatório](docs/research/pilot-sp-sp2-5-p4-territorial.md); documentos em `D:\Douglas\GeoINFRA_data\sp2_5_docs\p4_territorial\` |
| SP-2.5 P5 oferta e disponibilidade das instalações | feita (15/12/2026), só local | Oferta do SP-1c revisada, **não alterada**. Produção observada só por UF (ANP, sem produtor); capacidade autorizada por CNPJ não é produção. Nenhuma produção, utilização, disponibilidade, perdas ou captura operacional por usina encontrada; captura planejada só como centro de pesquisa (10/06/2026), sem local nem capacidade. 18 registros com "em recuperação judicial" no nome ANP (12 com oferta: 619,4 kt/ano, 7,0%); Raízen: 23 unidades, 1.371,4 kt/ano (15,5%), em recuperação extrajudicial, sem confirmação de mudança nas unidades de SP. Situação cadastral obtida para 8 de 24 CNPJs (limite do serviço) e não usada para inferir operação. Minuta de consulta `NOT_SENT`. [Relatório](docs/research/pilot-sp-sp2-5-p5-supply.md); documentos em `D:\Douglas\GeoINFRA_data\sp2_5_docs\p5_supply\` |
| SP-2.5 consolidação dos 31 parâmetros | feita (15/12/2026), só local | Registro de aquisição independente do central (inalterado): 3 resolvidos, 7 parciais, 4 dependem de resposta externa, 17 ausentes; nenhum `verified`. Geração exploratória não é bloqueada por lacunas que só impedem seleção ou otimização. 10 consultas `NOT_SENT`. Ver `docs/research/pilot-sp-sp2-5-acquisition-plan.md`. |
| SP-2 etapa 2: alternativas exploratórias de corredor (protótipo) | feita (15/12/2026), só local, sem commit | Motor genérico `src/geoinfra/alternatives.py` (grade implícita, sem NetworkX), script `scripts/run_sp2_alternatives.py`, 18 testes novos (513 no total, Ruff limpo). Um grafo por cenário (P/IBGE base, W1, W2, W3, P/ANA, P/CPLA); as quatro árvores SP-1b só lidas. Base nas 131 fontes: 131 referências + 399 alternativas distintas, sobreposição máxima média 0,26, razão de custo média 1,07, pico de 0,61 GB, 1181 s. As alternativas são geométricas e exploratórias: sem ranking nem rota preferida (SP2-P-008, 018, 019 ausentes). Ver `docs/research/pilot-sp-sp2.md` seção 15. |
| Cartões informativos do ES | `[DONE]` no portal local | 8 cartões vindos de `pilots.json`; nenhum dado do ES alterado |
| SP-2.5 gargalos e parâmetros do SP-3 | não iniciada | |

Dependem de evidência que não existe: capacidade de recebimento da REPLAN,
especificação do CO₂, capacidade dos trechos e coordenadas de 11 produtores (P3:
nenhuma posição utilizável; os 11 seguem no balanço agregado, fora da rede espacial).
Resultados do SP-2 são ilustrativos, sem viabilidade operacional. O SP-3 não
começa antes da SP-2.5.

Registro anterior, da transição para o SP-1c:

**Transição para o SP-1c** (tabela no
[fechamento](docs/research/pilot-sp-sp1b-closure.md)): finalidade do SP-1c a
definir pelo responsável; vazões e base das emissões; critério entre extensão
construída e caminho percorrido; leitura legal das linhas em alerta; largura de
APP; zonas de amortecimento; conferência da drenagem; arqueologia; licenças.
Depois, SP-2 (oferta e fluxos) e SP-3 (custos, só com parâmetros qualificados).

Commit e push do Lote 10B autorizados em 13/12/2026. O 10B fica
`[BLOCKED]` até surgir evidência nova; camadas marinhas continuam pré-requisito
para rotear até o mar.

### Etapa 2.1 do SP-2: validação do motor de rotas alternativas (15/12/2026, local, sem commit)

- Amostra determinística de 24 das 131 origens (semente 20260101), estratificada por setor, distância à REPLAN,
  oferta e posição na árvore de referência (8 por tercil; setores 11 N, 11 W, 2 S, 0 E: não há oferta a leste).
- Varredura de `radius` (2/4/6), `penalty` (2/3/5) e `max_overlap` (0,5/0,7/0,9) e do método `exclusion`:
  192 execuções, 1111 s, pico 0,59 GB; todas atingiram 4 alternativas, sem repetição, conectadas, custo recalculado igual.
- O raio do corredor é o único controle que altera resultado (diversidade 0,82/0,88/0,92; custo extra 5,2/6,5/9,7 %);
  penalidade acima de 3 não muda; `exclusion` não acrescentou corredor (72 de 72 repetem a penalização): fica só como
  diagnóstico. Valores continuam hipóteses; a escolha do raio é decisão do responsável.
- 131 origens, cenário-base: 3,05 alternativas distintas por origem, 1 origem sem adicional, diversidade média 0,865,
  custo extra médio 6,7 %. Cenários W1–W3, ANA e CPLA têm alternativas só para 5 origens (protótipo); caminhos de
  referência para 24. W2 muda mais o custo; W3 muda mais a geometria.
- Expansão proposta (não executada): ~10 min por cenário, só penalização, um cenário por vez (RAM livre 0,4–0,9 GB):
  W3 e W2, depois W1 e CPLA, depois ANA, após a escolha do raio.
- Mapas: 48 SVG verificados de forma estrutural (0 sinalizados); a revisão visual segue pendente (sem navegador local).
- 527 testes passam (14 novos); Ruff check limpo. Detalhes: `docs/research/pilot-sp-sp2.md`, seção 16.


## Trilha Modelar dinâmico M0.1 a M6 (15/12/2026)

Decisões de base: ADR-0022 (duas camadas), ADR-0023 (moeda e selo de origem), ADR-0024
(faixas OSBRA e GASBOL) e ADR-0025 (base de oferta). Detalhe em METHODOLOGY ("Pilot contract",
"Costs", "Netopt", "Dynamic modelling").

| Etapa | Commit | Entrega | Evidência |
|---|---|---|---|
| M0.1 | `473d267` | etapa 2 e 2.1 de alternativas; contrato de piloto | só código, testes e manifestos; dados CPLA fora |
| M1 | `149acd0`, `7aa9e86` | grafo compacto de corredores (SP: 5 grafos de 0,35 a 2,3 MB; ES 8E) | ADR-0026; `P-cpla` ausente por licença |
| M2 | `aefbbbb` | pacote `geoinfra.costs`; CPI-U (BLS) e PTAX (BCB) com SHA-256 | ADR-0027; base alvo 2024 |
| M3 | `d0c9199` | `netopt.py`, alternativas a a e por MILP | ADR-0028; 31 testes; base de 131 fontes: a em 0,17 s, b sem solução em 60 s, c não gerada |
| M4 | `f8bfbb0`, `e547119` | motor no navegador (Pyodide 314.0.8, wheel de 49 kB); ES como demonstração rotulada | ADR-0029 e ADR-0030; paridade 7/7 (erro máximo 5,4e-15); configuração a em 0,35 s; ≈ 23,0 MB na primeira visita (97 % Pyodide e SciPy); carga fria ≈ 10 s |
| M5 | `59ce447` | visão `dynamic` do SP: painel, Calcular, execuções salvas (IndexedDB), CSV e JSON | ADR-0031; correção do worker (module worker) |
| M6 | `eef535e` | presets de critérios e preset Petrobras; relatório `pilot-sp-benchmark-petrobras.md` | ADR-0032; preset seleciona 0 usinas na base SP-1c (central) |

**"Não incluído" (nunca zero):** compressão e condicionamento do CO₂, terminais, carga e
descarga em hub, descarga, recondicionamento e ramal no destino. O total de custo é parcial.
**"Fora do domínio":** vazão fora de 1.000 a 20.000 t/d da fonte (McCollum e Ogden) é calculada
e sinalizada, sem bloquear. A faixa de 100 a 500 km das figuras é só informação.

**Pendências:**
- ADR-0028 a ADR-0031 seguem `PROPOSED`; falta a validação visual do responsável no navegador.
- Configuração b (rede compartilhada) não cabe em 2 s; configuração c depende de `edge.reference` no grafo.
- Parâmetros de custo em HIPÓTESE (fator de localização 1,0, ano-base 2017 de Stolaroff e outros);
  nenhum custo brasileiro validado.
- Base da Petrobras segue não confirmada (consulta `NOT_SENT`); valores externos ficam em `data/private/`.
- CI "Quality checks" do commit `59ce447` falhou por hash de fim de linha do `cost-parameters.json`
  (CRLF no Windows, LF no repositório); corrigido em `build_modelar_engine.py` e no teste.
- 11 instalações sem coordenadas (4,9 % da oferta) seguem fora do mapa.

**Verificações:** pytest 719 passaram e 1 foi ignorado (sem `highspy`); testes JS 25 passam;
Ruff check limpo nos arquivos novos; build do Hugo concluído.

## De 16/12 a 20/12/2026 (publicado em `main`)

| Entrega | Commits | Decisão |
|---|---|---|
| Página Modelar revista (LCOT primeiro, barras rotuladas, SP e ES), metodologia e estudos de caso reescritos | `a26c99b`, `a7acd07`, `8083e77` | — |
| Configuração c como ramais, tronco na faixa e ligação | `67f2663`, `6f10d6f` | ADR-0034 e 0037 |
| Modal rodoviário em SP, com a REPLAN como destino de caminhão (hipótese) | `b21ff37` | ADR-0035 |
| ES na visão dinâmica, rotulado como hipótese | `c06aa7f` | ADR-0036 |
| Escopo de custo declarado por modal e liquefação opcional | `8091b46`, `15dec4e` | ADR-0038 |
| Comparação de várias alternativas; gap menor no MILP | `885bd55` | ADR-0028 |
| Origem e destino livres: grade nacional de 1 km, grafos rodoviário, ferroviário e aquaviário, terminais e distâncias marítimas | `a5d202f`, `c938ef1`, `afd4eaf` | ADR-0039 e 0040 |
| Camada de resultados derivados no Explorar | `d643e2b` | — |

- Os resultados de origem e destino livres são **triagem, não validados** (ADR-0040).
- ADR-0028, 0032 a 0035 e 0038 a 0040 aceitos. ADR-0029 a 0031, 0036 e 0037 seguem `PROPOSED`, em geral por falta
  de verificação visual em navegador.
- "Quality checks" falhou em `d643e2b` e passou em `3dd00c6` (26/12/2026).

## 26/12/2026 (local, sem push)

- **Dados brutos fora do repositório:** `data/raw` passou para a pasta de `GEOINFRA_DATA_ROOT` (541 arquivos,
  SHA-256 conferido; 8E reproduzida lendo de lá). Commit `6cd7873`, branch `chore/data-root`.
- **M7, curvas e sensibilidade:** `src/geoinfra/sensitivity.py`, `scripts/build_sensitivity.py` e
  [resultados](docs/results/m7/README.md). Custos de literatura, parciais; os modais não têm o mesmo escopo.
  Sem faixa com fonte, ficaram fora da sensibilidade: taxa de desconto, fator de localização, tarifas de
  transporte e uso de faixa existente. Não está no portal. Branch `feat/transit-time`.
- **Tempo de transporte e resumo no portal:** cálculo em `src/geoinfra/transit_time.py`; o "Resumo das rotas"
  (visão dinâmica e origem-destino) mostra custo, distância e tempo só de ida, com valores de literatura europeia
  (`data/assumptions/transport-time.json`, hipótese para o Brasil). Falta a verificação visual em navegador.
  [ADR-0041](docs/decisions/ADR-0041-tempo-de-transporte.md) `PROPOSED`. Branch `feat/transit-time`.
- **Próximos passos:** [backlog](docs/research/backlog-pos-ferias.md). No plano v3, falta a M8 (Relatório
  Técnico 1, 29/03/2027).

## 27/12/2026

- ADR-0029, 0030, 0031, 0036, 0037 e 0041 aceitos pelo responsável; a conferência visual será feita ao final.
  As menções a `PROPOSED` nas seções anteriores são o estado daquela data.
- Autorizada a simplificação do portal (branch `feat/portal-rotas`).

## 27 a 29/12/2026 (publicado em `main`, HEAD `05e74dd`)

| Entrega | Commit | Decisão |
|---|---|---|
| Menu de 3 páginas, rota de dois pontos como início, página de método curta; ADRs pendentes aceitos | `c404c4d` | — |
| Scripts avulsos de SP1b e SP2 arquivados | `e236cf0` | — |
| Duto contorna áreas restritas, reaproveitando corredores existentes | `87d0085` | ADR-0042 (aceito em 27/12) |
| Comparação lado a lado das rotas, vazão de equilíbrio do duto e faixa de custo | `a2a5c0a` | — |
| Curvas de custo e sensibilidade M7 na página de método | `01204ed` | — |
| Portal adaptado a celular, notebook e telas grandes | `9b682ec` | — |
| Tabelas de resultados de SP e ES regeneradas | `05e74dd` | — |

- O "Próximos passos" de 26/12 está parcialmente superado: o M7 já está no portal (`01204ed`) e o tempo de
  transporte já foi aceito (ADR-0041). Lista atual em [backlog](docs/research/backlog-pos-ferias.md).
- As 8 branches locais (`chore/cleanup`, `chore/data-root`, `feat/areas-restritas`, `feat/comparacao-modais`,
  `feat/m7-portal`, `feat/portal-rotas`, `feat/responsive`, `feat/transit-time`) já estão em `main`; `main` é igual
  a `origin/main`. Nenhuma foi apagada.
- **Verificações (01/01/2027):** `pytest`: 834 aprovados, 1 pulado (958 s); `ruff check src scripts tests`: sem
  erros; `hugo --minify` em `site/`: build concluído (7 páginas, 293 arquivos estáticos; saída fora do repositório);
  `ruff format --check`: 27 arquivos fora do padrão (eram 13 em 14/12), sem correção aplicada.
- **Conferência visual:** o autor aprovou o visual do portal em 29/12/2026 (informado em 01/01/2027; a
  aprovação consta do rascunho do RT1). Os testes `tests/smoke` estavam pulados; em 02/01/2027 rodaram com Playwright 1.63.0 e Chromium (já instalados): 15 aprovados.
- **Pendências:** envio das consultas
  `NOT_SENT` (Petrobras, CPLA, CECAV, produtores, ANP); M8 (Relatório Técnico 1, 29/03/2027). Segue sem rota
  aprovada, sem custo brasileiro validado e sem a capacidade da REPLAN e a especificação do CO₂.

## 01/01/2027 (publicado em `main`, HEAD `219411a`)

- **Reprodução dos resultados:** o teste `test_results_are_current_and_reproduce_in_two_runs` falhava fora do `.venv`.
  Com SciPy 1.17.0 o HiGHS devolve gap de MIP de 8,73e-08 onde o 1.17.1 (o do `.venv`) devolve exato. O `pyproject.toml`
  passou a exigir `scipy>=1.17.1,<2` (extras `dev` e `optimize`), e o `stable()` trata gap abaixo de 1e-12 como zero
  (ruído de ponto flutuante). Registro na seção 13 do [METHODOLOGY](docs/METHODOLOGY.md). Rodar os testes sempre com
  `.venv\Scripts\python.exe`.
- **Fator de localização Brasil:** sem valor aberto, atual e específico para duto de CO₂; segue 1,0 e fora da
  sensibilidade do M7. A NT 015/2019-SIM da ANP foi lida no original (02/01/2027): traz só o custo brasileiro (gasodutos, média de US$ 79,67 por
  metro-polegada, jul/2019, n = 11, desvio-padrão 28,16), sem comparação com os EUA; a razão de 1,13 é da GO Associados
  contra o teto de uma faixa, **não é fator de localização**. Fontes e limites no
  [backlog](docs/research/backlog-pos-ferias.md). Decisão do responsável: usar US$ 79,67 como comparação do CAPEX de
  duto no M7 (HIPÓTESE) ou manter tudo em 1,0.
- **Pendências fechadas no backlog:** M7 no portal, aceites de ADR, validação visual e merge das branches. No plano v3
  (fora do repositório; backup `.bak-01-01-2027-pre-fechamento`): M0 a M7 confirmados, M7 segue parcial e M8 em andamento.
- **Verificações:** `pytest` 835 aprovados e 1 pulado (922 s); `ruff check src scripts tests` sem erros; `hugo --minify`
  concluído; CI "Quality checks" aprovado. Portal não alterado, sem novo deploy.
- **Pendências:** as mesmas de 29/12/2026 (consultas `NOT_SENT`, M8, capacidade da REPLAN e especificação do CO₂).

## 02/01/2027

- **NT 015/2019-SIM da ANP lida no original** (19/09/2019): gasodutos, média de US$ 79,42 por metro-polegada (n = 14) e
  US$ 79,67 sem 3 valores atípicos (n = 11); custos declarados, atualizados pelo IGP-M a jul/2019 e convertidos a
  R$ 4,00/US$. Não é fator de localização (ver a seção de 01/01/2027 e o
  [backlog](docs/research/backlog-pos-ferias.md)).
- **`tests/smoke`:** 15 aprovados (278 s) com Playwright 1.63.0 e Chromium, que já estavam no `.venv`; nenhuma dependência
  foi instalada.
- **`GEOINFRA_DATA_ROOT`:** documentada na seção 2 do [METHODOLOGY](docs/METHODOLOGY.md) (README já tinha).
- **`ruff format`:** 27 arquivos de `src`, `scripts` e `tests` reformatados (só estilo); `ruff format --check` passa em
  197 arquivos e `ruff check` sem erros.
- **Referência brasileira de gasoduto no M7** ([ADR-0043](docs/decisions/ADR-0043-referencia-brasileira-de-gasoduto.md),
  `ACCEPTED`): linha de comparação com US$ 79,67 por metro-polegada (NT 015/2019-SIM, gás natural), corrigida para USD de
  2024 e aplicada a uma grade **ilustrativa** de diâmetros (sem diâmetro padrão). Fora do motor, do tornado e do
  `cost-parameters.json`: nenhum resultado existente mudou. Em 1 Mt/ano e 100 km o modelo central equivale a um gasoduto
  brasileiro de cerca de 5,7 polegadas. Saída em `docs/results/m7/referencia-brasileira.csv`, README do M7 e página de
  método.
- **Pontos reais no mapa da rota** ([ADR-0044](docs/decisions/ADR-0044-pontos-reais-no-mapa-da-rota.md), `ACCEPTED`):
  após o Calcular, aparecem a até 10 km da origem e do destino e a até 2 km do traçado (HIPÓTESES editáveis) as
  unidades emissoras do IPR (camadas 2 a 6, cópia local de 13/12/2026, sem novo download) e os terminais que o motor já
  usa. 3.076 pontos em 300 KB (`site/static/data/od/context.json`). Emissão bruta não é oferta capturável, nenhum valor
  de emissão é publicado e proximidade não é conexão. Testes: JS, Python e smoke.
- **HEAD de 01/01/2027:** a seção de 01/01 cita `219411a`; o commit posterior `8fb3451` só acrescentou esta documentação.

## Verificações (14/12/2026)

- `pytest`: 376 aprovados; `ruff check src scripts tests`: sem erros; build do
  Hugo concluído (saída fora do repositório).
- `ruff format --check`: 13 arquivos antigos, fora das pendências, seguem fora
  do padrão.
- Links relativos dos documentos pendentes conferidos.

## Verificações (13/12/2026)

- Fechamento do 10B: `pytest` (164 testes) e `ruff check .` aprovados; manifestos
  conferidos; build do Hugo concluído (saída fora do repositório).
- `ruff format --check .`: há arquivos antigos fora do padrão; o CI não executa
  essa verificação.
- Não reverificados: IndexedDB no navegador e os números das auditorias de
  2026-12-04.
