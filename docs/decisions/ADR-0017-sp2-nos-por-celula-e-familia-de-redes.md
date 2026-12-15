# ADR-0017 — SP-2: nós por célula da grade e família de redes

Data: 15/12/2026. Situação: aceito para o escopo exploratório do SP-2. Não aprova
rota, capacidade, custo nem a viabilidade de qualquer corredor.

## Contexto

O SP-1b gravou localmente 29 redes (arrays de arestas sobre a grade de 500 m): 11
em `networks_three.npz`, 10 em `shared_networks.npz` e 8 em `networks_W1.npz`; 23
são conjuntos de arestas distintos. Todas as não históricas são árvores conexas com
raiz na REPLAN. O SP-2 precisa de um grafo para acumular a oferta, sem tratar essas
árvores como alternativas intercambiáveis.

## Decisões

1. **Nó = célula de 500 m.** A célula de cada instalação é obtida por `Model.cell`
   do SP-1b, sem segunda função de indexação. A identidade espacial no modelo é a
   célula, não a igualdade exata de coordenadas (a SP-2.1 achou um par por
   igualdade exata; a grade junta dois pares). Coordenadas originais não são
   deslocadas. O nó é uma unidade computacional e **não prova conexão física**.
2. **Arestas só das redes do SP-1b.** Nenhuma aresta nova; nenhuma conectividade
   por proximidade. Comprimento físico = passo da grade (0,5 km; 0,7071 km), validado
   contra o comprimento geodésico (desvio máximo 0,054 %). Km-equivalentes
   ponderados ficam só no registro, nunca no grafo.
3. **`shared_ibge_P` é a referência de trabalho**, não a única rede nem a comprovadamente
   superior. `shared_ana_P`, `shared_cpla_P` e `union_ibge_P` são variantes
   independentes, exportadas no mesmo esquema.
4. **Não unir as árvores.** Elas misturam hipóteses incompatíveis (três camadas de
   drenagem, dois pesos, teste de exclusão, método sem tronco compartilhado e
   alternativas históricas). Um grafo de corredores com ciclos só será construído
   entre redes do mesmo cenário, com um único `parameter_snapshot_id`.
5. **Duplicatas preservadas.** Redes idênticas ficam registradas com a proveniência
   de cada arquivo e não contam como alternativas.
6. **Parâmetros em snapshots separados** (`parameter_snapshots.json`, identificados
   por hash do conteúdo). O registro central de parâmetros não é alterado.
7. **Fluxo exigido ≠ capacidade.** A oferta acumulada a montante de cada trecho é
   registrada como requisito, nunca como fluxo operacional.
8. **Parcela sem coordenadas** (11 instalações) permanece fora dos nós e do mapa.

## Consequências

- Como todas as redes são árvores, o LP da SP-2.4 não escolhe rota; ele reproduz a
  acumulação e fornece a verificação e o requisito mínimo de capacidade por trecho.
- Alternativas de rota, grafo de corredores com ciclos e rede multimodal ficam como
  arquitetura documentada em
  [pilot-sp-sp2.md](../research/pilot-sp-sp2.md) (seções 6 e 7), sem implementação.
- Tabelas derivadas de camadas CPLA ficam locais até a resposta da CPLA.

## Alternativas descartadas

- Unir as 22/29 árvores num só grafo: criaria arestas sem cenário em que todas valham.
- Ligar instalações por proximidade a trechos próximos: viola a regra do projeto.
- Nó por instalação: ignoraria que duas células abrigam duas instalações cada.
