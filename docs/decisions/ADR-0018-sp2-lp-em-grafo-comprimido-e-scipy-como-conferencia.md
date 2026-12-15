# ADR-0018 — SP-2.4: LP no grafo comprimido em trechos, SciPy como conferência e limites hipotéticos

Data: 15/12/2026. Situação: aceito para o escopo exploratório do SP-2. Não aprova
dimensionamento, capacidade real, custo nem escolha de rota.

## Contexto

As quatro árvores exportadas na SP-2.3 (`shared_ibge_P`, `shared_ana_P`,
`shared_cpla_P`, `union_ibge_P`) têm de 6.491 a 19.094 arestas. O solver do projeto
(`src/geoinfra/lp.py`, fluxo de custo mínimo por caminhos mínimos sucessivos, Bellman-Ford
a cada aumento) levou 123 s para um único problema no nível de aresta da árvore de
referência. O responsável autorizou reutilizar o `lp.py` e declarar o SciPy como
dependência de desenvolvimento.

## Decisões

1. **O `lp.py` não foi alterado nem duplicado.** Ele resolve o LP no grafo
   comprimido em trechos (nós = extremos dos trechos; arcos = trechos; custo = soma
   exata dos comprimentos das arestas). A redução é exata porque um trecho não tem
   oferta nem junção interna. O fluxo do trecho é copiado para suas arestas.
2. **A redução é verificada, não presumida.** Um caso (referência, anual central) foi
   resolvido pelo `lp.py` no nível de aresta e confere com o comprimido; o SciPy
   resolve todos os casos no nível de aresta.
3. **Formulação do fluxo exigido.** Oferta = valor do nó no cenário (131 nós); destino =
   REPLAN; objetivo = fluxo × km (trabalho de transporte, não custo monetário). O limite
   finito do sorvedouro e a capacidade padrão dos arcos são iguais à oferta total:
   limites técnicos que não restringem, não uma capacidade de recebimento nem de duto.
   A parcela de 11 usinas sem coordenadas fica fora, e é declarada.
4. **SciPy** entra apenas no extra `dev` (`scipy>=1.13,<2`), com a finalidade de
   conferência independente. O módulo `scripts/sp2_flows_scipy.py` não importa
   `geoinfra`: reconstrói matriz de conservação, limites e objetivo a partir da lista de
   arestas. O caminho de execução comum não depende dele.
5. **Limites hipotéticos de capacidade.** Limite uniforme por trecho, derivado dos
   quantis ponderados por km e de frações do maior fluxo exigido da rede de referência;
   mesmo conjunto de valores para as quatro redes. Limite em kt/ano converte-se em t/d por
   `× 1000 / 365`, de modo que julho é testado contra a mesma taxa. É teste de
   sensibilidade; toda tabela traz o aviso.
6. **Sem prioridade entre usinas.** O custo é zero no problema de entrega máxima. Como
   o ótimo em geral não é único (66 de 72 casos), a tabela registra a condição e o
   mínimo e o máximo que cada fonte entrega entre todos os ótimos; a solução do LP é
   apenas uma delas. Os trechos que limitam o total vêm do corte mínimo do solver, com
   verificação por fluxo máximo = corte mínimo.
7. **Rastreabilidade.** Cada execução tem `run_id` derivado do hash das entradas, do
   código e das opções; nada é sobrescrito; `network_id`, hash do conjunto de arestas,
   `source_id`, `scenario_id` e `parameter_snapshot_id` acompanham as linhas. O registro
   central de parâmetros não foi alterado.

## Consequências

- O fluxo exigido de uma variante é propriedade da topologia dela; diferenças entre
  árvores não são diferenças de capacidade nem ranking de rotas.
- Sob limite uniforme, a árvore com mais entradas em REPLAN entrega mais (união: 4
  entradas). Isso reflete a construção da variante, não vantagem.
- Para escolher entre rotas, ciclos ou multimodalidade será preciso outra etapa, com
  grafo com ciclos e evidência de conexões e terminais.
- O SP-3 não começa antes da lista de parâmetros da SP-2.5.

## Alternativas descartadas

- Resolver o `lp.py` no nível de aresta: inviável em tempo para a árvore de união.
- Reescrever o motor de LP ou trocar o `lp.py` pelo SciPy: duplicaria ou substituiria o
  motor do projeto.
- Limites por trecho com valores de diâmetro ou pressão: não há fonte.
- Atribuir prioridade entre usinas por distância (custo em km): imporia ordem arbitrária.
