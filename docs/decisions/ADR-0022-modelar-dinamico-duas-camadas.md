# ADR-0022 — Modelar dinâmico em duas camadas

Data: 15/12/2026. Situação: **ACCEPTED** (decisão do responsável do projeto, 15/12/2026).
Fonte: plano metodológico v3, seções 2.3 e 6.1; auditoria
[modelar-dinamico-audit](../research/modelar-dinamico-audit.md).

## Contexto

Recalcular corredores na grade de 2,25 milhões de células a cada clique não cabe no
navegador e não é necessário. A aba Modelar hoje só filtra resultados pré-calculados.

## Decisão

1. **Camada pesada**: Python local, em lote. Gera presets espaciais pré-calculados
   (superfície de resistência, corredores, árvores, grafo de corredores por cenário).
2. **Camada leve**: no navegador, via Pyodide em Web Worker, com o **mesmo pacote
   `src/geoinfra`**. Não há segunda implementação. Paridade Python × navegador é testada
   em casos de referência. O serviço local (FastAPI, ADR-0012) fica como contingência.
3. **Classes de parâmetro**: *instantâneo* (recalcula sozinho), *rápido* (botão
   Calcular), *pesado* (só em lote; na interface é preset pré-calculado, nunca campo livre).
4. **Regra de partição**: o que puder ser estático fica pré-calculado; o resto roda na hora.
5. **Política de camadas** (decisão do responsável, 15/12/2026): todas as camadas podem ser
   reproduzidas no portal de pesquisa. Para cada camada com possível restrição, o pipeline
   gera também a variante com a substituta liberada (backup), selecionável por preset.
   Ver METHODOLOGY E.1. **A decisão não é licença**; havendo manifestação contrária do
   titular, o portal passa à variante substituta.

## Consequências

- `milp` e `networkx` sob Pyodide ainda não foram demonstrados; isso é um teste da tarefa M4.
- O Data Release Gate da plataforma operacional futura permanece independente desta decisão.
- Nenhum recálculo de superfície de resistência no navegador.

## Referências

BRASIL. Decreto nº 8.777, de 11 de maio de 2016. Institui a Política de Dados Abertos do
Poder Executivo federal. *Diário Oficial da União*, Brasília, DF, 12 maio 2016.
PYODIDE. *Packages built in Pyodide*. Disponível em:
https://pyodide.org/en/stable/usage/packages-in-pyodide.html. Acesso em: 15 dez. 2026.
