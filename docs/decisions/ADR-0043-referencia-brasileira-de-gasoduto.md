# ADR-0043 — Linha de referência brasileira de gasoduto no M7

**Status:** ACCEPTED (02/01/2027), aceito pelo responsável.

## Contexto

O CAPEX do duto no motor de custos vem de McCollum e Ogden (2006), em USD de 2005, sem fator de localização
(`PIPE-FL = 1,0`, HIPÓTESE). Uma busca em 01/01/2027 não achou fator de localização aberto, atual e específico para
duto no Brasil. A Nota Técnica 015/2019-SIM da ANP, lida no original em 02/01/2027, traz custos brasileiros de
gasodutos, mas **não compara com os EUA** e não é fator de localização.

## Decisão proposta

- Acrescentar ao relatório do M7 uma **linha de comparação**, separada do tornado, com o custo por km de um gasoduto
  brasileiro: US$ 79,67 por metro-polegada (jul/2019, 11 gasodutos, desvio-padrão 28,16; Tabela 6 da NT, sem 3 valores
  atípicos), corrigido pelo CPI dos EUA para a base do relatório (USD de 2024).
- O diâmetro **não tem valor padrão** (sem fonte para CO₂ em fase densa): o relatório usa uma grade ilustrativa
  (6, 8, 12 e 16 polegadas) e o diâmetro equivalente ao modelo central.
- A linha **não altera nenhum resultado**: não entra em `cost-parameters.json` (o hash de parâmetros dos resultados
  não muda), no motor, no tornado nem no Modelar. Fica em `data/assumptions/brazil-pipeline-reference.json` e em
  `src/geoinfra/costs/brazil_reference.py`.
- Rótulos obrigatórios: custo declarado de gasoduto (gás natural), HIPÓTESE para CO₂, faixa de ±1 desvio-padrão da fonte
  (dispersão, não intervalo de confiança), valor em dólar dependente do câmbio fixo de R$ 4,00 usado pela NT.

## Limites

Dados declarados nos cronogramas físico-financeiros, com limitação de acurácia reconhecida pela NT; dispersão de 35% da
média; câmbio e atualização pelo IGP-M embutidos no valor. Não substitui cotação de projeto nem dimensionamento.

## Saída

`docs/results/m7/referencia-brasileira.csv`, a seção correspondente em `docs/results/m7/README.md` e a tabela na
página de método do portal. Testes: `tests/test_brazil_reference.py`.
