# Parametrização do GeoINFRA — especificação funcional e técnica

Versão 0.3, 14/12/2026. Estado: **P0 (§9) e P1 (§11) implementados; P2 a P7 não
implementados.** Decisão de arquitetura em
[ADR-0012](../decisions/ADR-0012-parametrizacao-e-mapa-reativo.md) (ACCEPTED).

## 1. Requisito

O usuário configura parâmetros de cenário e modelo pela interface, recalcula, e
vê mapa, rotas, indicadores e resultados correspondentes à nova configuração. Um
controle só conta como implementado quando o valor é consumido pelo cálculo.

## 2. Diagnóstico anterior ao P0

A §2.3 descreve o código antes do P0; a situação atual do motor está na §9.

### 2.1. Aba Modelar

- Página estática que lê resultados pré-calculados (66 traçados da 8E).
- Quatro filtros (origem, destino, cenário, condicionante), oito camadas e
  parâmetros de endereço (`view`, `corridor`, `layers`).
- **Nenhum controle altera um cálculo.** Trocar o cenário troca qual resultado
  pronto é exibido.

### 2.2. Página Cenários

O construtor de `/cenarios/` salva rascunhos (origem, destino, fase, vazão, ano,
modais, restrições) no IndexedDB do navegador. Não há execução nem ligação com a
aba Modelar ou com o motor em Python.

### 2.3. Motor em Python

| Alteração | Passa a valer hoje por | Observação |
|---|---|---|
| peso, bloqueio, fator de co-localização, cenário | editar `v8E/parameters.json` e rodar `vmbe_v8e.py` e `build_modelar_8e.py` | o passo `vmbe_v8e.py parameters` **regrava** o arquivo e apaga edição manual |
| origem, destino | mesmo arquivo | só ativos já cadastrados |
| resolução | constante `CELLS` no código | exige rasterizar de novo |
| largura de co-localização | código | `parameters.json` declara `colocation_distance_m`, mas **o código não lê o campo** (500 m fixo) |
| limites de declividade, ordens de travessia, deduplicação, unidades de planície, entorno de 5 km | código | exige rasterizar de novo |
| custos (TTEA) | `parameter-register.csv`, `cost-assumptions.csv` e `run_ttea.py` | sem ligação com os corredores nem com a interface |
| LP | código | só redes sintéticas |

Nenhuma dessas alterações é feita pela interface.

## 3. Classificação

Inventário completo, um parâmetro por linha, em
[`parameter-inventory.csv`](../../data/assumptions/parameter-inventory.csv): 96
itens, com unidade, padrão, faixa, fonte, local no código, validação,
dependências, efeito e custo.

| Categoria | Itens | Regra na interface |
|---|---:|---|
| Editável | 42 | campo básico, com aviso quando for hipótese |
| Avançado | 37 | seção recolhida; exige justificativa e marca a execução |
| Fixo ou protegido | 8 | visível, não editável |
| Dado externo | 4 | não se edita; trocar significa registrar nova versão da fonte |
| Derivado | 5 | somente leitura, sempre ligado a uma execução |

Onde não há faixa sustentada, o inventário diz **"não definida"**. A faixa
0,5×–2× foi testada; não é limite admissível.

Pendências sem valor padrão: vazão, horizonte e ano-base, capacidade por modal,
compatibilidade com o fluido, disponibilidade, oferta e demanda, função objetivo
e energia.

Parâmetros protegidos: grupo A, posições de sítios arqueológicos e cavernas
(não publicáveis), entorno legal de duto, sistema de referência e domínios de
validade das funções de custo.

## 4. Custo de recalcular (medido em 14/12/2026)

| Nível | O que muda | 500 m | 250 m |
|---|---|---:|---:|
| T0 | filtro, camada, custo sobre rota já calculada, limiar sobre rodadas salvas | < 1 s | < 1 s |
| T1 | peso, bloqueio, fator, origem, destino (6 pares) | 4,0 s | 15,5 s |
| T1 | um par | 1,0 s | 4,3 s |
| — | carga inicial do contexto | 2,4 s | 5,7 s |
| T2 | resolução, buffers, classes, fontes | não medido isoladamente; preparo da 8E levou 2 min e a exportação, 9 min | |
| T3 | sensibilidade completa | cerca de 84 min para 250 e 500 m | |

Pico de memória: 0,4 GB a 500 m e cerca de 1,0 GB a 250 m. A máquina de
desenvolvimento tinha 1,7 GB livres.

## 5. Arquitetura proposta

```text
navegador (Hugo estático)          serviço local Python (localhost)
 painel de parâmetros   --POST-->   valida contra o esquema
 mapa e tabela                      calcula hash dos parâmetros
 estado: rascunho,      <--GET--    fila: 1 cálculo por vez, cancelável
 desatualizado, rodando             cache por hash (classes, rotas)
                                    motor: geoinfra (least_cost, crossings, ttea)
                                    grava execução imutável
```

- **Uma só implementação do modelo:** a interface não recalcula em JavaScript.
- **Portal público continua estático** e mostra só execuções publicadas. Sem o
  serviço, os campos aparecem desativados, com a razão.
- Cálculo no navegador foi descartado nesta fase: exigiria enviar as máscaras de
  bloqueio, que incluem sítios arqueológicos e cavernas, e redistribuir camadas
  de licença não verificada.
- Implantação multiusuário (Etapa 7) só depois de definida a infraestrutura.

### 5.1. Ciclo do mapa reativo

1. O usuário altera um campo; a validação é imediata.
2. O sistema identifica o nível (T0 a T3) pelas dependências do inventário.
3. T0 atualiza na hora. T1 a T3 marcam o resultado como **desatualizado**: o mapa
   mostra os traçados anteriores esmaecidos, com rótulo, nunca como se fossem do
   rascunho.
4. Recalcular é um botão. A tela informa o custo esperado antes.
5. Estados: `not_executed`, `running`, `completed`, `failed`, `cancelled` (os
   de [`runs.py`](../../src/geoinfra/runs.py)).
6. Cada pedido leva um número de sequência; resposta mais antiga que a última é
   descartada. Um pedido novo cancela o anterior.
7. Falha mantém o último resultado válido, identificado como tal.
8. Sucesso troca mapa, tabela e indicadores **juntos**, pelo mesmo `run_id`.

### 5.2. Cenário, execução e versão

Reaproveitar `schemas/scenario.schema.json` e `schemas/run-result.schema.json`.

- **Cenário:** base mais diferenças (`extends`, como já faz `parameters.json`).
  Editar cria versão nova.
- **Execução (imutável):** parâmetros resolvidos completos e unidades, hashes das
  fontes e das grades, versão do código (commit e estado da árvore), resolução,
  sementes, data, identificador, resultados com hashes, avisos e limitações.
- **Armazenamento:** uma pasta por execução, fora do Git, com manifesto;
  o navegador guarda rascunhos (IndexedDB já existente).
- **Comparação:** diferença dos parâmetros resolvidos ao lado das diferenças de
  comprimento, sobreposição, condicionantes e classificação.

### 5.3. Interface

Painel por grupos (A a E), básico e avançado; resumo do que difere do padrão;
"restaurar padrão" por campo e geral; avisos de inconsistência; botões
Recalcular, Cancelar, Salvar, Duplicar e Comparar; selo de resultado
desatualizado; manter a identidade visual atual.

## 6. Sequência incremental e aceite

| Incremento | Entrega | Critério de aceite | Etapa do projeto |
|---|---|---|---|
| P0 | Esquema de parâmetros único, lido pelo motor; fim das constantes duplicadas | mudar cada parâmetro no arquivo muda o resultado ou gera erro; a 8E é reproduzida com os mesmos hashes | 4 |
| P1 | Execução imutável com manifesto e comando `run --scenario` | mesmo cenário gera os mesmos hashes; execução antiga não é sobrescrita | 4 |
| P2 | Serviço local e painel para pesos, origem e destino (T1) | alterar um peso atualiza mapa e tabela com o mesmo `run_id` | 4 (roteamento) e 7 (interface) |
| P3 | Salvar, duplicar e comparar | duas execuções comparadas listam os parâmetros que diferem | 6 |
| P4 | Parâmetros avançados e resolução (T2) | mudar resolução cria execução nova, com aviso prévio de custo | 4 |
| P5 | Custos sobre corredores (ADR-0009) | mudar um custo recalcula só custos, não rotas; fora do domínio não calcula | 5 |
| P6 | Simulação e sensibilidade sob demanda (T3) | execução longa cancelável, com progresso | 6 |
| P7 | Implantação | definida com a infraestrutura de destino | 7 |

As etapas são as do cronograma do projeto (4: análise logística; 5: custos;
6: simulação; 7: MVP). A estrutura delas não muda.

## 7. Testes exigidos

| Teste | Comprova |
|---|---|
| alterar parâmetro muda o resultado correspondente | ligação real |
| alterar parâmetro de custo não refaz rotas | dependências corretas |
| alterar resolução gera execução nova | versionamento |
| valor inválido, fora de faixa ou de unidade é rejeitado | validação |
| mapa, tabela e indicadores têm o mesmo `run_id` | coerência |
| execuções anteriores mantêm os hashes | preservação |
| salvar, reabrir e reexecutar reproduz | reprodutibilidade |
| comparação lista exatamente os parâmetros diferentes | comparação |
| falha simulada preserva o último resultado válido | robustez |
| resposta antiga que chega depois é descartada | concorrência |

## 8. Dependências e riscos

- **Dependências:** esquema único de parâmetros; serviço HTTP local (biblioteca
  padrão basta para o primeiro incremento; outra dependência só com
  justificativa); fontes e grades materializadas; fila de um cálculo por vez.
- **Memória:** dois cálculos a 250 m em paralelo podem não caber; serializar.
- **Falsa precisão:** editar pesos facilmente pode sugerir que há um valor certo.
  Mostrar sempre a condição de hipótese e a estabilidade, ou "não testada".
- **Escolha oportunista:** pesos ajustados até o traçado agradar. Registrar toda
  execução e o que difere do padrão.
- **Divulgação:** resultado por corredor pode revelar posição protegida ao
  variar bloqueios; o teste de publicação deve cobrir isso.
- **Licenças** das camadas do GeoBases-ES ainda não verificadas.

## 9. P0 — implementado em 14/12/2026

### 9.1. Fonte única

- [`parameter-registry.json`](../../data/assumptions/parameter-registry.json):
  os 96 parâmetros, com tipo, unidade, categoria, situação, vínculo, edição
  permitida, fonte, validação, dependências, componentes e limitações. Não traz
  faixa nem padrão que o inventário não sustentava.
- [`parameters.py`](../../src/geoinfra/parameters.py): validação, leitura pelo
  motor (`EngineSettings`) e alteração controlada (`set_parameter`).
- Cada valor vive em um só lugar, indicado em `binding`: o arquivo de
  configuração (`v8E/parameters.json`), o padrão do registro, ou o CSV do TTEA.
  Uma configuração nova sobrepõe padrões no bloco `engine`, com justificativa
  para parâmetros avançados.
- `parameter-inventory.csv` fica como inventário histórico; um teste garante que
  IDs, categorias, unidades e fontes coincidem.

### 9.2. Situação de implementação (independente da categoria)

| Situação | Itens | Quais |
|---|---:|---|
| Consumido pelo motor espacial ou pelos limites do TTEA | 56 | 25 pesos, 8 bloqueios, 2 fatores, penalidade do duto, origem, destino, resolução, CRS, 8 regras, 5 de sensibilidade, 3 domínios |
| Consumido pelo TTEA a partir dos CSVs | 19 | `ttea.*`; alterados no CSV, não pelo esquema |
| Reservado, não implementado | 11 | modal, vazão, horizonte, fluido, períodos, `tecnico.*`, `lp.*`, energia |
| Só no portal | 1 | seleção de cenário (filtro) |
| Dado externo | 4 | `fonte.*` |
| Derivado | 5 | `res.*` |

Editáveis por `set_parameter`: 48 (30 editáveis e 18 avançados). Os outros 48 são
recusados com erro. **Nenhum controle de interface foi criado.**

### 9.3. Largura de co-localização

`colocation_distance_m` era declarada e não lida; `build_classes` usava 500 fixo.
Ela define as máscaras de proximidade usadas só onde há fator menor que 1
(`S_coloc`). Foi ligada: com 500 m, as grades reconstruídas são idênticas; com
1.000 m, as duas máscaras mudam. A ausência de leitura não explicava
inconsistência em resultado anterior.

### 9.4. Reprodução da 8E

[`reproduce_8e.py`](../../scripts/reproduce_8e.py) grava em pasta temporária e
compara com o que foi registrado quando a 8E foi gerada.

| Verificação | Resultado |
|---|---|
| Grades e eventos reconstruídos dos dados brutos, 250 e 500 m | 92 arrays idênticos |
| `scenarios.csv` e `variants.csv` (6 pares, 11 cenários, 250 e 500 m) | SHA-256 idênticos |
| 66 corredores e arquivos do portal (250 m) | 7 hashes idênticos ao manifesto |
| Sensibilidade: 5 sorteios por resolução e um peso individual | 72 linhas, nenhuma diferença |
| 132 rotas (células e geometria), motor anterior contra o novo | idênticas |

A sensibilidade completa (cerca de 84 min) **não foi repetida**: os CSVs
históricos foram preservados, com hashes conferidos. `frequency.png` é
redesenhado a partir do uso por célula salvo na execução original. A 500 m não
há geometria histórica gravada; a comparação é pelas tabelas e pelas 132 rotas.

`parameters.json` histórico (SHA-256
`a86af20b24e13cfee8e12f57076e107df54704b718533964eba11f2e31a9893c`) e
`v8E/parameters.json` não foram alterados.

### 9.5. Preservação

- Parâmetro de rasterização diferente gera grade com nome próprio; as grades de
  referência não são reaproveitadas nem substituídas.
- Só a configuração da 8E grava nas pastas de referência; outra configuração
  exige `--output` próprio, e o `build_modelar_8e.py` recusa resultados
  calculados com configuração diferente.

### 9.6. Limitações e pendências

- `S_perm` troca o bloqueio de sítios arqueológicos e cavernas por penalidade 30.
  Decidido no [ADR-0013](../decisions/ADR-0013-s-perm-diagnostic-scenario.md):
  cenário permissivo de diagnóstico e sensibilidade, nunca operacional.
- O limite de declividade "46,6%" do inventário é exatamente 100·tan(25°).
  Alterar limites não renomeia as classes `declividade_*` nem seus rótulos.
- Alterar um peso muda `S_ref` e os cenários que o herdam; cenários com valor
  próprio para a classe o mantêm.
- Constantes fora do inventário continuam no código: passo de amostragem de 25 m,
  densificação de 60 m, simplificação de 60 m, limiar de 5% de uso desconhecido e
  as métricas `ate_5km` da auditoria.
- A regra de planície da grade base (8C) continua própria; o parâmetro vale para a
  camada 8E.
- A consulta à APP do CAR nos traçados 8E e a publicação do portal foram feitas
  depois do P0, em 14/12/2026, sem alterar os artefatos de referência.
- Execução imutável com manifesto e comando único é o P1 (§11).

## 10. Reconciliação dos 96 parâmetros

Categoria metodológica (o que o parâmetro é) e editabilidade efetiva (o que o
esquema aceita alterar hoje) são coisas diferentes. Os 48 editáveis **não** são os
42 da categoria "editável" mais 6: são **30 editáveis e 18 avançados**.

| Categoria | Situação | Aceita alteração | Lido por | Itens | Quais | Componente |
|---|---|---|---|---:|---|---|
| Editável | consumido | sim | motor espacial | 30 | 25 `peso.*`, 2 `fator.colocation_*`, `penalidade.entorno_duto`, `cenario.origem`, `cenario.destino` | rotas e métricas |
| Editável | reservado | não | ninguém | 11 | `cenario.modal`, `.vazao`, `.horizonte`, `.fluido`, `.periodos`, 3 `tecnico.*`, `lp.oferta_demanda`, `lp.objetivo`, `eco.energia` | nenhum |
| Editável | só no portal | não | filtro da Modelar | 1 | `cenario.selecao` | exibição |
| Avançado | consumido | sim, com justificativa | motor espacial | 18 | `bloqueio.` `terra_indigena`, `quilombola`, `uc_mona_rvs`, `mangue`, `rppn`; `malha.resolucao`; 7 `regra.*`; 5 `sens.*` | rotas, grades, sensibilidade |
| Avançado | consumido pelo TTEA | não pelo esquema (muda no CSV) | `run_ttea.py` | 19 | `ttea.*` | custos, sem ligação com os corredores |
| Fixo ou protegido | consumido | não | motor e limites do TTEA | 8 | `bloqueio.uc_exclusao`, `.sitio_arqueologico`, `.caverna`; `malha.crs`; `regra.entorno_duto`; 3 `dominio.*` | restrições e validade |
| Dado externo | externo | não (nova versão da fonte) | preparo das grades | 4 | `fonte.*` | fontes |
| Derivado | derivado | não | saída | 5 | `res.*` | resultados |

Aceitos: 30 + 18 = 48. Recusados: 11 + 1 + 19 + 8 + 4 + 5 = 48.

### 10.1. Quatro níveis, que não se confundem

1. **Aceito e validado pelo esquema:** os 48. A validação é estrutural.
2. **Consumido pelo motor:** 56 pelo motor espacial ou pelos limites do TTEA
   (inclui os 48 e os 8 protegidos) e 19 pelo TTEA a partir dos CSVs.
3. **Influência sobre um resultado já demonstrada** (com os valores testados, não
   em geral):

| Parâmetro | Evidência |
|---|---|
| 18 dos 25 `peso.*` | `sensitivity_oat.csv`: a 250 m, com 0,5× ou 2×, algum traçado muda |
| 2 `fator.colocation_*` (em conjunto) | `S_coloc` difere de `S_ref` |
| `penalidade.entorno_duto` | `S_duto` difere de `S_ref` |
| `malha.resolucao` | 250 e 500 m dão traçados diferentes |
| `sens.limiar` | muda o veredito de estabilidade (teste com dados sintéticos) |

   **Sem influência demonstrada:** os pesos de `assentamento`,
   `uc_uso_sustentavel`, `restinga_campo`, `escarpa`, `declividade_25_45g`,
   `declividade_45g` e `uso_desconhecido` não mudaram traçado entre 0,5× e 2×; os
   cinco bloqueios avançados (`S_rppn` e `S_perm` não mudaram traçado); origem e
   destino por edição; `regra.*` de rasterização (mudam as grades, o efeito na rota
   não foi medido); `travessia_ref`, `origem_bloqueada`, semente, rodadas, faixa e
   proximidade.
4. **Reservado ou não implementado:** 11 reservados e `cenario.selecao`.

Observação: `fonte.app_car` aponta para `layers_inventory.csv`, que descreve a
consulta da 8C; a proveniência da consulta da 8E está em
`v8E/app/app_source.json`.

## 11. P1 — implementado em 14/12/2026

### 11.1. Comando

```powershell
python scripts/geoinfra_run.py run --scenario S_ref
python scripts/geoinfra_run.py run --scenario S_perm --diagnostic
python scripts/geoinfra_run.py verify data/runs/local/<run_id>
python scripts/geoinfra_run.py compare data/runs/local/<run_id>   # contra a 8E
```

`--configuration` escolhe outra configuração, `--cell` uma resolução e `--store`
outra pasta. O núcleo é [`execution.py`](../../src/geoinfra/execution.py), sem
dependência geoespacial; o motor é o mesmo de `vmbe_v8e.py`.

### 11.2. Estrutura de uma execução

```text
data/runs/local/<AAAAMMDDThhmmssffffffZ-xxxxxx>/     (fora do Git)
  run.json        formato de run-result.schema.json: estado, datas, avisos,
                  política do cenário, erros, artefatos com hash
  inputs/configuration.json        cópia exata, a única que o motor lê
  inputs/parameter-registry.json   cópia do registro
  inputs/snapshot.json             96 parâmetros com valor e unidade, cenário
                  resolvido, resoluções, semente, fontes com hash e estado, commit,
                  árvore suja, hashes do código, versões das bibliotecas, impressão
  results/        routes_<célula>.geojson e metrics.csv
  seal.json       SHA-256 de todos os arquivos
  error.log       só em falha
```

- **Identificador** único por execução; a **impressão** (hash de cenário,
  resoluções, configuração, registro, fontes e código) é igual quando as entradas
  são iguais, e não inclui data nem commit.
- A pasta é criada uma vez; os arquivos ficam somente leitura depois do selo.
- Fonte necessária ausente faz a execução falhar. Fonte diferente do hash
  registrado gera aviso (`differs_from_record`). Fonte alterada durante o cálculo
  faz a execução falhar.
- Falha grava diagnóstico na própria pasta; "último resultado válido" é a execução
  concluída e íntegra mais recente, calculada na leitura, sem ponteiro a
  sobrescrever.
- A pasta de execuções não pode ficar em `data/networks`, `data/raw` ou `site`.

### 11.3. Limitações

- **Só roteamento:** não calcula classificação de triagem, APP do CAR,
  sensibilidade, custos nem os arquivos do portal. Isso continua em
  `build_modelar_8e.py` e `vmbe_sensitivity.py`.
- Somente leitura e selo detectam alteração acidental; não são assinatura. Quem
  apaga ou reescreve arquivos e selo não é impedido.
- Não há execução cancelável nem fila; interrupção pelo teclado grava `cancelled`.
- As grades são lidas prontas: o P1 não as reconstrói, e não prova que vieram das
  fontes brutas listadas. A reconstrução é verificada por `reproduce_8e.py grids`.

### 11.4. Aceite (14/12/2026)

- 11 cenários, 6 pares, 250 e 500 m pelo comando `run`: 132 linhas iguais às de
  `scenarios.csv` e 66 geometrias iguais às de `v8E/corridors.geojson`. Execuções
  em `data/runs/local/p1-acceptance/`.
- Testes em `tests/test_execution.py` (sem bibliotecas geoespaciais, rodam no CI) e
  um teste com o motor real em `tests/test_parameters_engine.py`.
